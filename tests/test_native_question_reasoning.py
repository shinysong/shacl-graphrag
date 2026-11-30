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
    assert reviewed['result']['new_model_calls'] == 0
    assert reviewed['result']['new_business_evidence_queries'] == 0
    assert 'schema and samples' in reviewed['result']['source_integrity_checks']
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


def test_unstarted_review_can_be_withdrawn_without_rule_execution(prepared):
    service, row, question, request, backend, calls = prepared
    payload={k:v for k,v in request.items() if k not in ('action','id','revision','request_key')}
    withdrawn=service.handle({'action':'withdraw_pending','id':row['id'],'revision':row['revision'],
        'request_key':request['request_key'],'kind':'native_question_reasoning','request':payload})
    assert withdrawn['operation']['state']=='cancelled'
    replay=service.handle(request)
    assert replay['reused'] and replay['operation']==withdrawn['operation']
    assert not calls
    assert service.store.operation(row['id'],question['id'])==question
