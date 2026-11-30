"""Durable native-QA boundary, with a trusted injected backend and no fallback.

The backend prepares source/semantic/access bindings and runs the supervised
native worker. It is an operator dependency, never supplied by the HTTP body.
This module does not equate a workspace field review with a native catalog edit.
"""
from copy import deepcopy

from .auto_ontology_bridge import UPSTREAM_COMMIT
from .auto_ontology_question_result import _binding
from .workspace_store import cancellation_callback, check_cancel, ExecutionCancelled


ENGINE = 'auto-ontology'
STATES = {'unfinished', 'catalog_answer', 'accepted_not_run', 'executed_rows',
          'executed_empty', 'execution_unverified'}


def _current(service, row):
    current = service.store.get(row['id'])
    if (current.get('archived') or current['revision'] != row['revision'] or
            current['digest'] != row['digest']):
        raise ValueError('Native question requires the current workspace version')
    return current


def _prepare(service, row):
    _current(service, row)
    if service.native_questions is None:
        raise ValueError('Native question backend is not configured')
    draft = service._database().restore(row['draft'])
    context = service.native_questions.prepare(deepcopy(row))
    binding = _binding(context['binding'])
    database = draft['database']
    if (binding['workspace_id'] != row['id'] or binding['revision'] != row['revision'] or
            binding['draft_digest'] != row['digest'] or
            binding['source_sha256'] != database['snapshot_sha256']):
        raise ValueError('Native question source or review binding changed')
    # The operator backend must explicitly report how reviewed meaning reached
    # the native catalog. A hash alone is not proof of semantic application.
    if context.get('meaning_application') not in {'native_catalog_only', 'reviewed_overlay'}:
        raise ValueError('Native semantic application scope must be explicit')
    if not isinstance(context.get('limitations'), list) or any(
            not isinstance(v, str) for v in context['limitations']):
        raise ValueError('Native limitations must be explicit')
    return context


def handle(service, body, row):
    from .question_source_context import for_workspace, unchanged, fingerprint
    question = body['question']
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 6000:
        raise ValueError('Question must contain 1..6000 characters')
    store = service.store
    operation, created = store.begin(row['id'], row['revision'], body['request_key'],
        'question', {'question': question, 'engine': ENGINE})
    if not created:
        return {'operation': store.operation(row['id'], operation['id']), 'reused': True}
    trace = {'mode': 'native_database_question', 'engine': ENGINE, 'question': question,
             'phase': 'preflight', 'workspace': {'id': row['id'], 'revision': row['revision'],
             'draft_digest': row['digest']}, 'answer': None, 'evidence': [],
             'retry': 'none', 'fallback': 'none', 'cost_status': 'unreconciled_gateway_ledger_required'}
    cancel = cancellation_callback(store, operation['id'])

    def checkpoint():
        store.checkpoint(operation['id'], deepcopy(trace))

    try:
        checkpoint()
        check_cancel(cancel)
        context = _prepare(service, row)
        frozen = deepcopy(context['binding'])
        shared_context = for_workspace(service, row)
        if shared_context is not None:
            trace['shared_source_context_sha256'] = fingerprint(shared_context)

        def current_binding():
            unchanged(service, row, shared_context)
            return _prepare(service, row)['binding']

        trace.update(phase='native_pipeline', binding=frozen,
                     meaning_application=context['meaning_application'],
                     limitations=deepcopy(context['limitations']))
        checkpoint()
        # Private paths, credentials, raw native messages and retrieval contexts
        # remain in the supervised worker's artifacts; never persist them here.
        options = {'shared_context': deepcopy(shared_context)} if shared_context is not None else {}
        receipt = service.native_questions.run(context=deepcopy(context), question=question,
            operation_id=operation['id'], current_binding=current_binding, cancel=cancel, **options)
        trace['native_attempt'] = {key: deepcopy(receipt.get(key)) for key in (
            'invocation_id', 'status', 'returncode', 'outputs', 'cost_status', 'gateway_cost')}
        trace['cost_status'] = receipt.get('cost_status', 'unreconciled_gateway_ledger_required')
        if store.cancel_requested(operation['id']):
            raise ExecutionCancelled('Native question cancelled')
        check_cancel(cancel)
        if current_binding() != frozen:
            raise ValueError('Native question binding changed during execution')
        result = receipt.get('result')
        if receipt.get('status') != 'returned':
            raise ValueError('Native worker did not return; inspect saved attempt before retry')
        if (not isinstance(result, dict) or result.get('binding') != frozen or
                result.get('upstream_commit') != UPSTREAM_COMMIT or
                result.get('format') != 'auto-ontology-native-question-1' or
                result.get('status') not in STATES):
            raise ValueError('Native result binding or format mismatch')
        if shared_context is not None and result.get('shared_source_context_sha256') != fingerprint(shared_context):
            raise ValueError('Native result source context mismatch')
        # Keep the upstream answer unchanged, including wrong/unfinished answers.
        # SQL validation/conformance does not certify interpretation or truth.
        trace.update(phase='returned', native_status=result['status'],
                     answer=deepcopy(result.get('answer')),
                     upstream_commit=UPSTREAM_COMMIT,
                     sql_executions=deepcopy(result.get('sql_executions', [])),
                     review={'status': 'not_run', 'notice': 'No additional Python/SHACL/OWL review executed.'})
        store.finish(operation['id'], 'completed', result=trace)
    except ExecutionCancelled:
        trace.update(phase='cancelled', answer=None)
        try:
            store.finish(operation['id'], 'cancelled', result=trace,
                         error='Native question cancelled; no automatic retry')
        except ValueError:
            store.fail_preserving_checkpoint(operation['id'], 'Native cancellation result exceeded storage capacity; private artifacts retained')
    except Exception:
        # Backend exceptions may contain secrets. Preserve private artifacts and
        # the public phase/bindings, without reflecting arbitrary error strings.
        trace.update(failed_phase=trace['phase'], phase='failed', answer=None)
        try:
            store.finish(operation['id'], 'failed', result=trace,
                         error='Native question failed; private artifacts retained. No automatic fallback or retry.')
        except ValueError:
            store.fail_preserving_checkpoint(operation['id'], 'Native result exceeded storage capacity; private artifacts retained')
    return {'operation': store.operation(row['id'], operation['id']), 'reused': False}
