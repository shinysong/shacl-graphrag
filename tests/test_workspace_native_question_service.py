"""Durable service machinery with an explicit fake backend, no model execution."""
from copy import deepcopy
import json
import sqlite3

import pytest

from apps.factory_lab.auto_ontology_bridge import UPSTREAM_COMMIT
from apps.factory_lab.workspace_database import SQLiteSources
from apps.factory_lab.workspace_service import WorkspaceService


class Backend:
    def __init__(self):
        self.calls = []
        self.status = 'executed_empty'
        self.before_return = None
        self.semantic = 'a' * 64

    def prepare(self, row):
        return {'binding': {'workspace_id': row['id'], 'revision': row['revision'],
            'draft_digest': row['digest'], 'source_sha256': row['draft']['database']['snapshot_sha256'],
            'semantic_sha256': self.semantic, 'access_scope_sha256': 'b' * 64},
            'meaning_application': 'native_catalog_only',
            'limitations': ['Reviewed edits are not yet applied to the native catalog.'],
            'private_operator_token': 'do-not-publish'}

    def run(self, **kwargs):
        self.calls.append(kwargs)
        if self.before_return:
            self.before_return(kwargs)
        result = {'invocation_id': 'test-attempt', 'status': 'returned', 'returncode': 0,
                'outputs': [{'name': 'native-question.json', 'sha256': 'c'*64, 'bytes': 250}],
                'result': {'format': 'auto-ontology-native-question-1',
                    'binding': kwargs['context']['binding'], 'upstream_commit': UPSTREAM_COMMIT,
                    'status': self.status, 'answer': {'response': 'Unchanged native explanation'},
                    'sql_executions': [{'sql': 'SELECT * FROM stock', 'status': 'returned', 'records_json': '[]'}],
                    'messages': [{'content': 'private raw context'}]}}
        if kwargs.get('shared_context') is not None:
            from apps.factory_lab.question_source_context import fingerprint
            result['result']['shared_source_context_sha256'] = fingerprint(kwargs['shared_context'])
        return result


@pytest.fixture
def setup(tmp_path):
    db = tmp_path/'source.sqlite'
    with sqlite3.connect(db) as conn:
        conn.executescript('CREATE TABLE stock (id INTEGER, quantity INTEGER); INSERT INTO stock VALUES(1,5);')
    registry = SQLiteSources(tmp_path/'registry')
    source = registry.register(db)
    backend = Backend()
    path = tmp_path/'workspaces.sqlite'
    service = WorkspaceService(path, database_registry=registry, native_questions=backend)
    row = service.handle({'action': 'create_database', 'title': 'Test',
        'source_id': source['source_id'], 'metadata': {}, 'domain': 'generic'})
    request = {'action': 'ask', 'id': row['id'], 'revision': row['revision'],
               'request_key': 'native-1', 'question': 'Describe stock', 'engine': 'auto-ontology'}
    return service, row, request, backend, registry, path


def test_native_durable_binding_replay_and_no_raw_context_exposure(setup):
    service, row, request, backend, registry, path = setup
    out = service.handle(request)['operation']
    assert out['state'] == 'completed'
    assert out['request'] == {'question': request['question'], 'engine': 'auto-ontology'}
    result = out['result']
    assert result['native_status'] == 'executed_empty'
    assert result['answer'] == {'response': 'Unchanged native explanation'}
    assert result['review']['status'] == 'not_run'
    assert result['meaning_application'] == 'native_catalog_only'
    assert result['cost_status'] == 'unreconciled_gateway_ledger_required'
    assert 'do-not-publish' not in json.dumps(out)
    assert 'private raw context' not in json.dumps(out)
    # Existing saved result works without an installed native backend after restart.
    restarted = WorkspaceService(path, database_registry=registry)
    again = restarted.handle(request)
    assert again['reused'] and again['operation'] == out
    assert len(backend.calls) == 1


def test_native_operator_context_bound_saved_and_replayed_without_provider(setup):
    from apps.factory_lab.question_source_context import fingerprint
    service, row, request, backend, registry, path = setup
    context = {'domain': 'test', 'source_sha256': row['draft']['database']['snapshot_sha256'],
        'source_file': 'source.sqlite', 'origin': 'authored source', 'tables': [],
        'documents': [{'text': 'Owner review required.'}], 'scope': 'source observations only'}
    calls = []
    def provider(saved):
        calls.append(saved)
        assert saved['id'] == row['id'] and saved['digest'] == row['digest']
        return deepcopy(context)
    service.question_source_context = provider
    with pytest.raises(ValueError):
        service.handle({**request, 'shared_source_context': context})
    assert backend.calls == []
    out = service.handle(request)['operation']
    assert out['state'] == 'completed'
    assert out['result']['shared_source_context_sha256'] == fingerprint(context)
    assert backend.calls[0]['shared_context'] == context
    assert 'Owner review required' not in json.dumps(out)
    assert len(calls) >= 2
    restarted = WorkspaceService(path, database_registry=registry)
    assert restarted.handle(request)['operation'] == out
    assert len(backend.calls) == 1


def test_native_context_source_mismatch_and_context_drift_fail_without_answer(setup):
    service, row, request, backend, _, _ = setup
    context = {'domain': 'test', 'source_sha256': 'f'*64, 'source_file': 'source.sqlite',
        'origin': 'authored source', 'tables': [], 'documents': [], 'scope': 'source observations only'}
    service.question_source_context = lambda saved: deepcopy(context)
    mismatch = service.handle(request)['operation']
    assert mismatch['state'] == 'failed' and backend.calls == []
    context['source_sha256'] = row['draft']['database']['snapshot_sha256']
    backend.before_return = lambda kwargs: context.update(scope='Changed policy scope')
    stale = service.handle({**request, 'request_key': 'changed-context'})['operation']
    assert stale['state'] == 'failed' and stale['result']['answer'] is None
    assert len(backend.calls) == 1
    assert stale['result']['native_attempt']['invocation_id'] == 'test-attempt'


@pytest.mark.parametrize('status', ['accepted_not_run', 'executed_empty', 'catalog_answer',
                                    'execution_unverified', 'unfinished'])
def test_distinct_native_outcomes_never_become_successful_query_claims(setup, status):
    service, _, request, backend, _, _ = setup
    backend.status = status
    result = service.handle(request)['operation']['result']
    assert result['native_status'] == status
    assert result['evidence'] == []
    assert result['retry'] == result['fallback'] == 'none'


def test_missing_backend_and_binding_mismatch_fail_without_fixed_fallback(setup):
    service, _, request, backend, _, _ = setup
    service.native_questions = None
    failed = service.handle(request)['operation']
    assert failed['state'] == 'failed' and backend.calls == []
    service.native_questions = backend
    request = {**request, 'request_key': 'mismatch'}
    original = backend.prepare
    def wrong(row):
        context = original(row); context['binding']['draft_digest'] = 'f'*64
        return context
    backend.prepare = wrong
    assert service.handle(request)['operation']['state'] == 'failed'
    assert backend.calls == []


def test_revision_change_semantic_drift_cancel_and_private_errors_preserved_as_failures(setup):
    service, row, request, backend, _, _ = setup
    backend.before_return = lambda kw: setattr(backend, 'semantic', 'd'*64)
    failed = service.handle(request)['operation']
    assert failed['state'] == 'failed' and failed['result']['answer'] is None
    assert failed['result']['native_attempt']['invocation_id'] == 'test-attempt'
    request['request_key'] = 'cancel'
    backend.before_return = lambda kw: service.store.request_cancel(row['id'], request['request_key'])
    cancelled = service.handle(request)['operation']
    assert cancelled['state'] == 'cancelled'
    assert cancelled['result']['answer'] is None
    request['request_key'] = 'error'
    def fail(kw):
        raise RuntimeError('do-not-publish credential')
    backend.before_return = fail
    failed = service.handle(request)['operation']
    assert failed['state'] == 'failed'
    assert 'do-not-publish' not in json.dumps(failed)
    request['request_key'] = 'revision'
    def change_version(kw):
        draft = deepcopy(row['draft']); draft['metadata']['changed'] = True
        service.store.save(row['id'], draft, row['revision'])
    backend.before_return = change_version
    assert service.handle(request)['operation']['state'] == 'failed'


def test_engine_is_bound_to_request_and_unknown_engine_rejected(setup):
    service, _, request, backend, _, _ = setup
    service.handle(request)
    with pytest.raises(ValueError, match='Request key|request key|different'):
        service.handle({**request, 'engine': 'fixed'})
    with pytest.raises(ValueError, match='Unknown question engine'):
        service.handle({**request, 'engine': 'guess'})
    assert len(backend.calls) == 1


def test_withdraw_before_native_dispatch_never_calls_backend(setup):
    service, row, request, backend, _, _ = setup
    withdrawn = service.handle({'action': 'withdraw_pending', 'id': row['id'],
        'revision': row['revision'], 'request_key': request['request_key'], 'kind': 'question',
        'request': {'question': request['question'], 'engine': 'auto-ontology'}})
    assert withdrawn['operation']['state'] == 'cancelled'
    assert service.handle(request)['reused']
    assert backend.calls == []
