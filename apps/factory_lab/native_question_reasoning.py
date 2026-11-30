"""Optional durable advice over one saved native result; never answer repair."""
import base64
from copy import deepcopy

from .native_question_projection import build
from .workspace_native_question_service import _prepare
from .workspace_query_projection import MAX_ONTOLOGY_BYTES
from .workspace_query_reasoning_service import _binary, _receipt_statements
from .workspace_reasoning import RECEIPT_RESERVATION
from .workspace_store import (
    encode, cancellation_callback, check_cancel, ExecutionCancelled,
)


ACTION = 'native_question_reasoning'
FIELDS = {'id', 'revision', 'request_key', 'question_operation_id', 'execution_index',
          'projection_spec', 'ontology_base64', 'profile'}


def handle(service, body, row):
    store = service.store
    request = {k: deepcopy(v) for k, v in body.items() if k not in ('action', 'id', 'revision', 'request_key')}
    operation, created = store.begin(row['id'], row['revision'], body['request_key'], ACTION, request)
    if not created:
        return {'operation': store.operation(row['id'], operation['id']), 'reused': True}
    oid = operation['id']
    result = {'format': 'native-question-reasoning-1', 'phase': 'preflight',
        'policy': 'advisory', 'approval': 'not_granted', 'eligible': False,
        'question_operation_id': request['question_operation_id'],
        'execution_index': request['execution_index'], 'receipt': None,
        'original_answer_modified': False, 'new_model_calls': 0,
        'new_business_evidence_queries': 0,
        'source_integrity_checks': 'registry restore may read schema and samples; not added to rule evidence',
        'python_shacl': 'not_assessed_no_applicable_generic_business_policy',
        'input_ontology_subset': 'bounded_rdfs_axioms_only_even_under_owl_rl_profile'}
    cancel = cancellation_callback(store, oid)

    def current_projection():
        context = _prepare(service, row)  # restores source and current native version
        saved = store.operation(row['id'], request['question_operation_id'])
        return build(saved, current_binding=context['binding'],
            execution_index=request['execution_index'], projection_spec=request['projection_spec'],
            ontology_bytes=raw)

    try:
        # Reserve retained-result capacity before validation or a child process.
        store.checkpoint(oid, {**result, 'storage_reservation': ' ' * RECEIPT_RESERVATION})
        check_cancel(cancel)
        if request['profile'] not in ('rdfs', 'owl-rl') or not isinstance(request['profile'], str):
            raise ValueError('Unsupported reasoning profile')
        encoded = request['ontology_base64']
        if not isinstance(encoded, str) or len(encoded) > 4 * ((MAX_ONTOLOGY_BYTES + 2) // 3):
            raise ValueError('Ontology exceeds bounded input')
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > MAX_ONTOLOGY_BYTES:
            raise ValueError('Ontology exceeds bounded input')
        projection = current_projection()
        binary_sha = _binary(service)
        plan = {'projection': projection, 'binary_sha256': binary_sha, 'profile': request['profile']}
        result.update(phase='reasoning', projection=projection, profile=request['profile'],
                      binary_sha256=binary_sha, projection_fingerprint=projection['fingerprint'])
        # Keep the full reservation until the returned receipt has been bounded.
        store.checkpoint(oid, {**result, 'storage_reservation': ' ' * RECEIPT_RESERVATION})
        check_cancel(cancel)
        if projection['manifest']['returned_count'] == 0 or projection['ontology']['normalized']['triple_count'] == 0:
            result.update(phase='not_assessed', assessment=('no_selected_result_rows'
                if projection['manifest']['returned_count'] == 0 else 'no_declared_ontology_axioms'))
        else:
            receipt = service.local_reasoner.run(projection['combined_input']['text'].encode(),
                request['profile'], cancel_requested=cancel)
            result['receipt'] = receipt
            if len(encode(result).encode()) > RECEIPT_RESERVATION:
                result['receipt'] = None
                raise ValueError('Trusted runner exceeded receipt bound')
            store.checkpoint(oid, result)  # retain failed/cancelled/raw receipts too
            if receipt.get('status') == 'cancelled':
                raise ExecutionCancelled('Reasoning cancelled')
            check_cancel(cancel)
            statements = _receipt_statements(receipt, plan, oid, row['id'],
                projection['manifest']['observation_execution_id'], expected_profile=request['profile'])
            result.update(phase='reviewed', assessment='selected_result_rules_checked',
                eligible=True, derived_statements=statements,
                certificate_verification=receipt.get('certificate_verification', 'not_run'))
        check_cancel(cancel)
        if (current_projection() != projection or _binary(service) != binary_sha):
            raise ValueError('Review source, mapping, semantic version or binary changed')
        store.finish(oid, 'completed', result=result,
                     expected_workspace=(row['id'], row['revision'], row['digest']))
    except Exception as exc:
        cancelled = isinstance(exc, ExecutionCancelled) or store.cancel_requested(oid)
        result.update(phase='cancelled' if cancelled else 'failed', eligible=False)
        try:
            store.finish(oid, 'cancelled' if cancelled else 'failed',
                result=result, error='Native result review did not complete (' + type(exc).__name__ + '); saved evidence retained, no automatic retry')
        except Exception:
            store.fail_preserving_checkpoint(oid, 'Native result review could not store final receipt; saved checkpoint retained')
    return {'operation': store.operation(row['id'], oid), 'reused': False}
