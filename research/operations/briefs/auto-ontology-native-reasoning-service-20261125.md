# Durable native selected-result reasoning
Read only ownpacket,writeownJSON; no sourceedits/otherreviews/secrets/gold/paidcalls. Native reviewers per RUNBOOK, fullgoal incomplete. User now explicitly approved applying reviewed nativequestionengine/UI to currentpublicservice and reportingnewtemporaryURL; existingbudget/expiry unchanged. THIS review covers new durable optional selected-result review and publication guard added sinceearliergates BEFOREpublicrestart. No UIchanges inthisphase. Corequestionengine/nativeUI reviewed separately, liveactivation notyetdone.
New service action schema exact{id,revision,request_key,question_operation_id,execution_index,projection_spec,ontology_base64,profile} delegatesonly registered DBworkspace, no runtime dependency or executable fromHTTP. profile rdfs/owl-rl, inputontology stillRDFS-only bounded renderer (no OWL-specificinputclaim). Existing pure nativeprojection and _prepare binding helper reviewed separately: _prepare restoresregisteredsource, checks latestworkspace andsource/semantic/accessbinding; build loadscompleted sameworkspace native question, selectedreturnedconnectortrace/counts/schema, explicittypedmapping, scopedRDFsubjecthash(question,index),noapproval. NO SQL/LLM launches inreview, originalquestionnotedited.
New storefinish expected_workspace tuple optionallychecks operation's exactworkspace/revision/currentdigest/notarchived under SAME SQLite BEGINIMMEDIATE; othercalls defaultunchanged. Latecancel changes native_review eligiblefalse/phasecancelled atomically; nativekind addedrequest_cancel. Rawreceipt savedbeforevalidation andcurrentbindingrechecked afterrun, binding drift->failed eligiblefalse. Stored oldanswers/read-onlyreplay continue disabled. Binary hash checkedpre/post. Localreasonerexistingrunner60s/2GiB bounds; ownchild cancellation. Receiptcapacity12MiB checkpointbeforelaunch, rawpayloadbounded. SamepolicyPythonSHACL notassessed because arbitrarySQLnotoldbusinesscheckerinput. No rules/zerorows ->not_assessed nochild. Canonicalbinder reads source snapshot metadata forversionverification, notnewbusinesslookup. New onlyone optional action; no approval doublegate forsimplequestion.
Existing _receipt_statements originallyhardcodedrdfs; now keywordexpected_profile='rdfs' (validatedrdfs/owl-rl) comparesreceiptprofile, alloldcallersdefault rdfs. It checks fullinput/binary/closureSHA/retainedartifactscope/rawderivationhashes/assertedsubset, extractsderivedrowclassificationsusingnativeprojectionobservationidprefix. No independentcertificatecheck ortruth/interpretationclaim. Helperbody omittedindependentlyunverified; existingregressions included. No silent answerchange/veto. Newtests authored fakebackend/receipts; realreasoner testedseparatelylastphase, notcurrentservice yet. NoactualmodelQA orproductionactivationbeforegates. No source changes afterpacket.
## Exact new service
```python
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
        'original_answer_modified': False, 'new_source_or_model_calls': 0,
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
```
## Exact changed finish method
```python
    def finish(self, oid, state, result=None, error=None, *, expected_workspace=None):
        if state not in ('completed','failed','cancelled'):
            raise ValueError('Invalid terminal operation state')
        if error is not None and (not isinstance(error,str) or len(error)>1000):
            raise ValueError('Invalid operation error')
        content=encode(result) if result is not None else None
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            previous=db.execute("SELECT result,kind FROM operations WHERE id=? AND state='running'",(oid,)).fetchone()
            if previous is None:raise ValueError('Operation missing or already terminal')
            if expected_workspace is not None:
                if (not isinstance(expected_workspace, tuple) or len(expected_workspace) != 3
                        or not isinstance(expected_workspace[0], str)
                        or type(expected_workspace[1]) is not int
                        or not isinstance(expected_workspace[2], str)):
                    raise ValueError('Exact workspace/version/digest publication binding required')
                current = db.execute('''SELECT w.id,w.revision,r.digest FROM workspaces w
                    JOIN revisions r ON r.workspace=w.id AND r.number=w.revision
                    JOIN operations o ON o.workspace=w.id AND o.revision=w.revision
                    WHERE o.id=? AND w.archived=0''', (oid,)).fetchone()
                if current is None or tuple(current) != expected_workspace:
                    raise ValueError('Workspace version changed before publication')
            if state=='completed' and db.execute('SELECT 1 FROM operation_cancellations WHERE operation=?',(oid,)).fetchone():
                state='cancelled'
                error='Cancellation requested; in-flight evidence retained, no automatic retry.'
                if previous['kind'] == 'native_question_reasoning' and result is not None:
                    content = encode({**result, 'eligible': False, 'phase': 'cancelled'})
                if previous['kind'] in ('question','model_suggestions','native_meaning_application'):
                    error += ' Charges may apply.'
            if content is not None:require_capacity(db,max(0,len(content.encode())-len((previous['result'] or '').encode())))
            changed = db.execute('UPDATE operations SET state=?,result=?,error=?,updated=? WHERE id=? AND state=?',
                                 (state,content,error,now(),oid,'running'))
            if not changed.rowcount:
                raise ValueError('Operation missing or already terminal')

```
## Exact new service tests
```python
"""Durable review boundaries using authored backend and reasoner fixtures."""
import base64
from copy import deepcopy

import pytest

from apps.factory_lab.workspace_reasoning import LocalReasoner
from tests.test_workspace_native_question_service import setup
from tests.test_workspace_query_reasoning_service import fake_receipt
from tests.test_native_question_projection import inputs


@pytest.fixture
def prepared(setup, tmp_path):
    service, row, ask, backend, registry, path = setup
    original = backend.run
    def run(**kwargs):
        receipt = original(**kwargs)
        receipt['result']['sql_executions'] = [{
            'status': 'returned', 'sql': 'SELECT id AS code FROM stock', 'parameters': None,
            'row_count': 1, 'columns': ['code'], 'result_columns': ['code'],
            'records_json': '[{"code":"authored"}]'}]
        receipt['result']['status'] = 'executed_rows'
        return receipt
    backend.run = run
    question = service.handle(ask)['operation']
    binary = tmp_path/'reasoner'; binary.write_bytes(b'authored fixture, not executed'); binary.chmod(0o700)
    calls = []
    def reason(binary, raw, **kwargs):
        calls.append(True)
        receipt = fake_receipt(binary, raw, **kwargs)
        receipt['profile'] = kwargs['profile']
        return receipt
    service.local_reasoner = LocalReasoner(binary, runner=reason)
    _, projection = inputs()
    spec = projection['projection_spec']; spec['columns'] = spec['columns'][:1]
    request = {'action': 'native_question_reasoning', 'id': row['id'], 'revision': row['revision'],
        'request_key': 'native-review', 'question_operation_id': question['id'],
        'execution_index': 0, 'projection_spec': spec,
        'ontology_base64': base64.b64encode(projection['ontology_bytes']).decode(), 'profile': 'rdfs'}
    return service, row, question, request, backend, calls


@pytest.mark.parametrize('profile', ['rdfs', 'owl-rl'])
def test_review_is_separate_durable_advice_and_replays_without_backend(prepared, profile):
    service, row, question, request, backend, calls = prepared
    request['profile'] = profile
    reviewed = service.handle(request)['operation']
    assert reviewed['state'] == 'completed', reviewed
    assert reviewed['result']['phase'] == 'reviewed'
    assert reviewed['result']['eligible'] is True
    assert len(reviewed['result']['derived_statements']) == 1
    assert reviewed['result']['policy'] == 'advisory'
    assert reviewed['result']['original_answer_modified'] is False
    assert service.store.operation(row['id'], question['id']) == question
    service.local_reasoner = service.native_questions = None
    replay = service.handle(request)
    assert replay['reused'] and replay['operation'] == reviewed
    assert len(calls) == 1 and len(backend.calls) == 1


@pytest.mark.parametrize('fault', ['missing_derivation', 'wrong_input', 'partial', 'limit', 'profile'])
def test_failed_receipt_retained_and_no_retry(prepared, fault):
    service, row, question, request, backend, calls = prepared
    original = service.local_reasoner.runner
    def broken(*args, **kwargs):
        receipt = original(*args, **kwargs)
        if fault == 'missing_derivation': receipt['output_files'].pop('certificate/derivations.tsv')
        if fault == 'wrong_input': receipt['input_sha256'] = 'bad'
        if fault == 'partial': receipt['reasoning_complete'] = False
        if fault == 'limit': receipt['output_limit_reached'] = True
        if fault == 'profile': receipt['profile'] = 'other'
        return receipt
    service.local_reasoner.runner = broken
    failed = service.handle(request)['operation']
    assert failed['state'] == 'failed' and failed['result']['eligible'] is False
    assert failed['result']['receipt'] is not None
    assert service.handle(request)['operation'] == failed and len(calls) == 1
    assert service.store.operation(row['id'], question['id']) == question


@pytest.mark.parametrize('fault', ['semantic', 'revision', 'cancel', 'late_cancel', 'late_revision'])
def test_inflight_drift_or_cancellation_never_activates_advice(prepared, fault):
    service, row, question, request, backend, calls = prepared
    original = service.local_reasoner.runner
    def change_revision():
        draft = deepcopy(row['draft']); draft['metadata']['fixture_change'] = 'changed'
        service.store.save(row['id'], draft, row['revision'])
    def changed(*args, **kwargs):
        receipt = original(*args, **kwargs)
        if fault == 'semantic': backend.semantic = 'c' * 64
        if fault == 'revision': change_revision()
        if fault == 'cancel': service.store.request_cancel(row['id'], request['request_key'])
        return receipt
    service.local_reasoner.runner = changed
    finish = service.store.finish
    def late(*args, **kwargs):
        if kwargs.get('expected_workspace'):
            if fault == 'late_cancel': service.store.request_cancel(row['id'], request['request_key'])
            if fault == 'late_revision': change_revision()
        return finish(*args, **kwargs)
    service.store.finish = late
    result = service.handle(request)['operation']
    assert result['state'] == ('cancelled' if 'cancel' in fault else 'failed'), result
    assert result['result']['eligible'] is False and result['result']['receipt'] is not None
    assert len(calls) == 1
    assert service.store.operation(row['id'], question['id']) == question


def test_invalid_input_reserved_failure_before_launch(prepared):
    service, row, question, request, backend, calls = prepared
    request['ontology_base64'] = 'invalid'
    failed = service.handle(request)['operation']
    assert failed['state'] == 'failed' and not calls
    assert service.handle(request)['operation'] == failed


def test_capacity_reservation_prevents_launch(prepared, monkeypatch):
    service, row, question, request, backend, calls = prepared
    import apps.factory_lab.workspace_store as module
    monkeypatch.setattr(module, 'MAX_DOCUMENT_BYTES', 1024 * 1024)
    failed = service.handle(request)['operation']
    assert failed['state'] == 'failed' and not calls


def test_empty_rows_not_assessed_without_reasoner_launch(prepared):
    service, row, question, request, backend, calls = prepared
    # Create a separate authored completed empty operation; original never edited.
    op, _ = service.store.begin(row['id'], row['revision'], 'empty-authored', 'question', {'question': 'Fixture'})
    trace = deepcopy(question['result']); trace['sql_executions'][0].update(row_count=0, records_json='[]')
    trace['native_status'] = 'executed_empty'
    service.store.finish(op['id'], 'completed', result=trace)
    request['question_operation_id'] = op['id']
    result = service.handle(request)['operation']
    assert result['state'] == 'completed' and result['result']['phase'] == 'not_assessed'
    assert result['result']['eligible'] is False and not calls


def test_no_declared_rules_does_not_claim_a_review(prepared):
    service, row, question, request, backend, calls = prepared
    request['ontology_base64'] = ''
    result = service.handle(request)['operation']
    assert result['state'] == 'completed'
    assert result['result']['assessment'] == 'no_declared_ontology_axioms'
    assert result['result']['eligible'] is False and not calls
```
