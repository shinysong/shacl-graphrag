# Durable native question service review
Review the new durable registered-DB native-QA dispatch boundary, NOT native model efficacy. Main implements; native methods and implementation reviewers independently inspect this packet only, write own result, do not modify code or read one another outputs/secrets/held-out gold. Existing source/semantic/access validation supervisor was reviewed separately; this phase adds injected trusted backend prepare(row)/run(context,question,operation_id,current_binding,cancel). No backend is wired to shared_server yet and no public UI is enabled. No paid calls, service restart, push/deploy.

Contract: legacy ask without engine, or engine fixed, uses unchanged fixed service with durable request {question}; engine auto-ontology uses new module, durable request {question,engine}. Only registered DB supported. Exact HTTP fields remain strict; backend dependency operator-only, default None. Existing DB adapter restore checks immutable registered source and review records. Preparation binding is checked using prior exact six-field _binding validator (workspace_id/revision/draft_digest/source_sha256/semantic_sha256/access_scope_sha256). The backend is responsible for real source access grant enforcement and actual semantic catalog application; this module demands explicit meaning_application native_catalog_only or reviewed_overlay and limitations, does not independently prove an overlay. All production backend wiring/application remains future incomplete work, not claimed complete. Old source/meaning/access worker checks remain intact.

Store semantics: begin rejects same request key with different revision/kind/request; replays terminal or running operation unchanged; current active revision required for new requests. checkpoint/finish enforce JSON16MiB and total256MiB logical storage. request_cancel records durable cooperative stop; callback polls <=50ms, terminal direct cancellation read added. finish also atomically sees late cancellation. fail_preserving_checkpoint terminates running operation retaining previous checkpoint on result capacity failure. recover_interrupted is existing exclusive-server-start operation. No automatic retry/fallback.

Target checks: auto-ontology-question-tests (old31 + new fakebackend service checks), source-query-tests (existing52), research-ops-tests (24). No efficacy/performance/actual native retrieval or model claim. New tests use explicit fake backend only, while old optional native SQL probe remains real SQL API without model/retrieval. Review should identify real blockers rather than require full goal implementation for this bounded step. Full goal remains active/incomplete.

WorkspaceService edits: constructor optional native_questions=None; strict ask schema optionally allows engine only fixed/auto-ontology; registered DB native route calls new handle; native on nonDB rejected. Withdraw_pending on DB question optionally supports exact {question,engine:auto-ontology}, preserving old question-only requests. No other behavior changed. Registered auto-ontology-question-tests command appends tests/test_workspace_native_question_service.py; tests/research_ops exact names unchanged.

## apps/factory_lab/workspace_native_question_service.py SHA256 f196725720ca53120335d48a84c189232b4b1d89cd894ef6ce8e1e0423d44e60
```python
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

        def current_binding():
            return _prepare(service, row)['binding']

        trace.update(phase='native_pipeline', binding=frozen,
                     meaning_application=context['meaning_application'],
                     limitations=deepcopy(context['limitations']))
        checkpoint()
        # Private paths, credentials, raw native messages and retrieval contexts
        # remain in the supervised worker's artifacts; never persist them here.
        receipt = service.native_questions.run(context=deepcopy(context), question=question,
            operation_id=operation['id'], current_binding=current_binding, cancel=cancel)
        trace['native_attempt'] = {key: deepcopy(receipt.get(key)) for key in (
            'invocation_id', 'status', 'returncode', 'outputs', 'cost_status')}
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

```

## tests/test_workspace_native_question_service.py SHA256 500eb1a6e13b09c1ac37e4d211c34bdcdb9bdbd20cdfa898722cec4d9ef49b7e
```python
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
        return {'invocation_id': 'test-attempt', 'status': 'returned', 'returncode': 0,
                'outputs': [{'name': 'native-question.json', 'sha256': 'c'*64, 'bytes': 250}],
                'result': {'format': 'auto-ontology-native-question-1',
                    'binding': kwargs['context']['binding'], 'upstream_commit': UPSTREAM_COMMIT,
                    'status': self.status, 'answer': {'response': 'Unchanged native explanation'},
                    'sql_executions': [{'sql': 'SELECT * FROM stock', 'status': 'returned', 'records_json': '[]'}],
                    'messages': [{'content': 'private raw context'}]}}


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

```
