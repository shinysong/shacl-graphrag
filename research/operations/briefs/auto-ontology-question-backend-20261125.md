# Native question backend to supervised worker
Independent methods/implementation review of NEW backend module and tests supplied below. Do not inspect another reviewer output or write source. No paid calls. Full goal remains incomplete. Prior turn durable dispatcher was progress; this backend now calls actual existing supervised native worker API instead of requiring a custom caller, but is not yet wired to shared server/UI. No actual native semantic retrieval/model QA performed.

Trusted server constructs NativeQuestionBackend(registry,resolve,reference_root,output_root,upstream_root,python_executable,operator_config,limits). Resolver is server-owned, no HTTP/browser paths/grants. It returns exact workspace/revision/draft/source/semantic/native-reference/access grant schema. prepare is read-only and no network; grants only complete_registered_snapshot; partial grants rejected. Source/hash/reviewrevision rebound each prepare. Native certification cannot grant access. File containment/symlink checks. Existing data registry _record/_data verifies immutable whole snapshot. Existing _file rejects file symlinks and oversize. Existing limitsvalidated1..ceilings.

Existing supervised process (separate prior independent review) invoke_question validates pin + clean env, operator loopbackPG + meteredloopbackgateway, exact6fieldbinding, explicitgrant/accessSHA, native successfulsemantic generation receipt stages/catalogidentity/exporthash, sourceSHA; copies complete readonlysource undernativeDBname, launches python -I existing worker with timeout/cancel/versionpolling, retainsfailureartifacts, noretry/fallback. Actual worker reuses official upstream pipeline.create_steps/run_steps, readonly SQLite authorizer, scopednativeexportbeforeafter, rawretrieval/SQL traces/privateevents. Native receipts contain only invocation_id/status/returncode/outputs(name,bytes,sha256)/cost_status plus result: format/pin/binding/status/answer/sql_executions/rawprivatecontext. Costs remain unreconciled; request_id labels alone not actual peroperation gateway attribution. Existing worker full native path not yet executed. This phase does not alter supervisor/worker/service routing.

Durable service (prior reviewed) calls prepare(row), validates exact6field bindingworkspace/rev/draft/source; stores public binding/meaning_application/limitations; calls backend.run(context,question,operation_id,current_binding,cancel); current_binding re-runs prepare on currentworkspace requiring sameversion/digest; rejects postrun bindingdrift/cancel. It persists returned receipt metadata, native outcome/rawanswer/SQL but not private context/messages or backend config. Backend is trusted operator dependency. Replays never rerun. Default None; legacy fixed path preserved. New backend exclusively creates opid output folder, saves reviewed field snapshot (explicit native_catalog_only, NOT applied to retrieval), then invokes existing native process with operation labels; direct duplicate operation run fails rather than retries. Local field reviews are preserved but NOT applied into nativecatalog, explicit limitation. Semantic overlay and per-operation gateway reconciliation remain mandatory future work. Nothing enables public route or certification-as-execution-approval.

Source access policy differs from fixed approved-column path: no matched evaluation claim until aligned access. No comparison numbers, quality/performance or sourceabsence claims. Tests supply fake native reference and fake child and stub _verify_upstream; they run actual service/backend/supervisor/Popen, but NO native model/search or actual SQL execution in that fakechild. Existing optional nativeSQLprobe remains actual upstream SQL API only (no model/retrieval). Other checks source-query-tests and research-ops-tests. auto-ontology-question-tests appends new test file to previously registered command. Native scoped-reference prepare with an existing real user example may be read-only inspected after review; no paidcalls/catalogmutations are included in this phase.

## apps/factory_lab/auto_ontology_question_backend.py SHA256 dded73010e0d4305a52350f850503cfd03c523b55557f8619b16c611ffbe4e17
```python
"""Operator-bound workspace adapter to the supervised native question process.

Bindings are injected by the server, never learned from browser fields or an
upstream certification flag. This first backend reads an existing native catalog;
it does not silently pretend that local review edits changed that catalog.
"""
from copy import deepcopy
from pathlib import Path
import re

from .auto_ontology_question_process import (
    QuestionLimits, access_digest, digest, invoke_question, _file)
from .auto_ontology_bridge import _save


class NativeQuestionBackend:
    def __init__(self, registry, *, resolve, reference_root, output_root,
                 upstream_root, python_executable, operator_config, limits=None):
        if not callable(resolve):
            raise ValueError('Trusted native binding resolver required')
        self.registry = registry
        self.resolve = resolve
        self.reference_root = Path(reference_root).resolve()
        self.output_root = Path(output_root).resolve()
        self.upstream_root = Path(upstream_root).resolve()
        self.python_executable = Path(python_executable).absolute()
        self.operator_config = deepcopy(operator_config)
        self.limits = limits or QuestionLimits()
        self.limits.validate()

    def prepare(self, row):
        """No network or mutation. Re-read the trusted current binding each time.

        Resolver schema explicitly binds the reviewed revision to an existing
        catalog export AND separately grants whole-source read access. It cannot
        enable partial access using a prompt, or grant it from field approvals.
        """
        spec = deepcopy(self.resolve(deepcopy(row)))
        required = {'workspace_id', 'revision', 'draft_digest', 'source_id',
                    'source_sha256', 'semantic_sha256', 'reference', 'access_grant'}
        if not isinstance(spec, dict) or set(spec) != required:
            raise ValueError('Exact operator native binding required')
        draft = row['draft']
        database = draft['database']
        if (draft.get('adapter') != 'registered-database-1' or
                spec['workspace_id'] != row['id'] or type(spec['revision']) is not int or
                spec['revision'] != row['revision'] or spec['draft_digest'] != row['digest'] or
                spec['source_id'] != database['source_id'] or
                spec['source_sha256'] != database['snapshot_sha256']):
            raise ValueError('Operator binding does not match the reviewed workspace version')
        grant = spec['access_grant']
        if grant != {'scope': 'complete_registered_snapshot', 'source_id': spec['source_id'],
                     'source_sha256': spec['source_sha256']}:
            raise ValueError('Native access requires an explicit complete source grant')
        relative = spec['reference']
        if (not isinstance(relative, str) or not relative or Path(relative).is_absolute() or
                any(part in ('..', '.') for part in Path(relative).parts)):
            raise ValueError('Native reference must be an owned relative path')
        reference = self.reference_root / relative
        # Refuse indirect paths even when a symlink resolves back inside root.
        cursor = self.reference_root
        for part in Path(relative).parts:
            cursor = cursor / part
            if cursor.is_symlink():
                raise ValueError('Indirect native references are unsupported')
        if not reference.resolve().is_relative_to(self.reference_root):
            raise ValueError('Native reference escaped its owned root')
        semantic = _file(reference / 'native-export.yaml', 8 * 1024 * 1024)
        if digest(semantic) != spec['semantic_sha256']:
            raise ValueError('Native semantic export changed')
        data = self.registry._data(self.registry._record(spec['source_id']))
        if len(data) > self.limits.max_source_bytes or digest(data) != spec['source_sha256']:
            raise ValueError('Native source is oversized or changed')
        return {'binding': {'workspace_id': row['id'], 'revision': row['revision'],
                    'draft_digest': row['digest'], 'source_sha256': spec['source_sha256'],
                    'semantic_sha256': spec['semantic_sha256'],
                    'access_scope_sha256': access_digest(grant)},
                'source_id': spec['source_id'], 'access_grant': grant,
                'reference_invocation': str(reference),
                'meaning_application': 'native_catalog_only',
                'reviewed_meanings': [{'entry_id': e['id'], 'status': e['status'],
                    'source': deepcopy(e['source']), 'interpretation': e['interpretation']}
                    for e in draft['entries']],
                'limitations': [
                    'Uses the pinned native catalog export. Local reviewed meaning edits are retained but not yet applied to native retrieval.',
                    'Whole registered source grant is separate from field/query approvals; partial grants are unsupported.',
                    'No additional Python/SHACL/OWL review is executed by this backend.']}

    def run(self, *, context, question, operation_id, current_binding, cancel):
        if not isinstance(operation_id, str) or not re.fullmatch(r'[a-f0-9]{32}', operation_id):
            raise ValueError('Durable operation identifier required')
        # A new operation ID scopes artifacts and labels the operator request;
        # gateway usage reconciliation remains explicit, not assumed from labels.
        config = deepcopy(self.operator_config)
        config.update(request_id=operation_id, reservation_id=operation_id)
        self.output_root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.output_root.chmod(0o700)
        output = self.output_root / operation_id
        output.mkdir(mode=0o700, exist_ok=False)
        _save(output / 'review-snapshot.json', {'binding': context['binding'],
            'meaning_application': context['meaning_application'],
            'reviewed_meanings': context['reviewed_meanings'],
            'limitations': context['limitations']})
        return invoke_question(self.registry, context['source_id'],
            reference_invocation=context['reference_invocation'], question=question,
            binding=context['binding'], access_grant=context['access_grant'],
            current_binding=current_binding, output_root=output,
            upstream_root=self.upstream_root, python_executable=self.python_executable,
            operator_config=config, limits=self.limits, cancel=cancel)

```

## tests/test_auto_ontology_question_backend.py SHA256 fc8b459495c567ae3b1c99f95dded3444e86ada69165adcbd6093d37b4ce7c5c
```python
"""Actual service→backend→supervisor→fake child; no native model calls."""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import sys

import pytest

from apps.factory_lab.auto_ontology_bridge import UPSTREAM_COMMIT
from apps.factory_lab.auto_ontology_question_backend import NativeQuestionBackend
from apps.factory_lab.auto_ontology_question_process import digest
from apps.factory_lab import auto_ontology_question_process as process
from apps.factory_lab.workspace_database import SQLiteSources
from apps.factory_lab.workspace_service import WorkspaceService


@pytest.fixture
def bound(tmp_path, monkeypatch):
    source = tmp_path/'source.sqlite'
    with sqlite3.connect(source) as db:
        db.executescript('CREATE TABLE inventory(id INTEGER, quantity INTEGER); INSERT INTO inventory VALUES(1,2);')
    registry = SQLiteSources(tmp_path/'registry')
    registered = registry.register(source)
    root = tmp_path/'references'; reference = root/'generation'/'native'
    reference.mkdir(parents=True)
    raw = b'data_layer: supplied-test-model\n'
    (reference/'native-export.yaml').write_bytes(raw)
    receipt = {'status': 'returned_requires_review', 'mode': 'semantic',
        'upstream_commit': UPSTREAM_COMMIT, 'source_id': registered['source_id'],
        'source_sha256': registered['snapshot_sha256'],
        'connector_binding': {'database_name': 'b'*32},
        'stages': [{'stage': 'official_catalog_and_embedding_ingest', 'status': 'returned'},
                   {'stage': 'official_semantic_compile', 'status': 'returned'},
                   {'stage': 'official_scoped_native_export', 'status': 'returned',
                    'result': {'sha256': digest(raw), 'bytes': len(raw),
                               'catalog_ids': ['12345678-1234-1234-1234-123456789abc']}}]}
    (reference/'receipt.json').write_text(json.dumps(receipt))
    spec = {}
    backend = NativeQuestionBackend(registry, resolve=lambda row: deepcopy(spec),
        reference_root=root, output_root=tmp_path/'runs', upstream_root=tmp_path,
        python_executable=sys.executable,
        operator_config={'postgres': {'host': '127.0.0.1', 'port': 5432,
            'user': 'test', 'password': 'do-not-publish', 'database': 'test'},
            'gateway': {'endpoint': 'http://127.0.0.1:12345/v1', 'token': 'do-not-publish',
                        'chat_model': 'test', 'embedding_model': 'test'}})
    service = WorkspaceService(tmp_path/'workspace.sqlite', database_registry=registry,
                               native_questions=backend)
    row = service.handle({'action': 'create_database', 'source_id': registered['source_id'],
                          'title': 'Inventory', 'domain': 'generic', 'metadata': {}})
    spec.update(workspace_id=row['id'], revision=row['revision'], draft_digest=row['digest'],
        source_id=registered['source_id'], source_sha256=registered['snapshot_sha256'],
        semantic_sha256=digest(raw), reference='generation/native',
        access_grant={'scope': 'complete_registered_snapshot', 'source_id': registered['source_id'],
                      'source_sha256': registered['snapshot_sha256']})
    child = tmp_path/'fake.py'
    child.write_text('''import json
from pathlib import Path
r=json.loads(Path('request.json').read_text())
result={'format':'auto-ontology-native-question-1','binding':r['binding'],
 'upstream_commit': %r,'status':'executed_rows', 'answer':{'response':'Fake child answer'},
 'sql_executions':[{'sql':'SELECT quantity FROM inventory','status':'returned','records_json':'[{"quantity":2}]'}]}
Path('native-question.json').write_text(json.dumps(result))
''' % UPSTREAM_COMMIT)
    monkeypatch.setattr(process, 'WORKER', child)
    monkeypatch.setattr(process, '_verify_upstream', lambda root: None)
    request = {'action': 'ask', 'id': row['id'], 'revision': row['revision'],
               'request_key': 'native', 'question': 'Show inventory', 'engine': 'auto-ontology'}
    return service, row, request, backend, spec, reference


def test_real_backend_dispatch_to_supervisor_and_private_review_snapshot(bound):
    service, row, request, backend, spec, reference = bound
    operation = service.handle(request)['operation']
    assert operation['state'] == 'completed', operation
    assert operation['result']['native_status'] == 'executed_rows'
    folder = backend.output_root/operation['id']
    snapshot = json.loads((folder/'review-snapshot.json').read_text())
    assert snapshot['reviewed_meanings'][0]['status'] == 'pending'
    assert snapshot['meaning_application'] == 'native_catalog_only'
    assert len(list(folder.glob('*/request.json'))) == 1
    assert 'do-not-publish' not in json.dumps(operation)
    assert str(reference) not in json.dumps(operation)
    assert service.handle(request)['reused']
    assert len(list(folder.glob('*/request.json'))) == 1
    context = backend.prepare(row)
    with pytest.raises(FileExistsError):
        backend.run(context=context, question='duplicate', operation_id=operation['id'],
                    current_binding=lambda: context['binding'], cancel=lambda: False)


@pytest.mark.parametrize('mutation', ['grant', 'reference', 'export', 'revision', 'certification'])
def test_untrusted_or_changed_bindings_do_not_launch(bound, mutation):
    service, row, request, backend, spec, reference = bound
    if mutation == 'grant': spec['access_grant']['scope'] = 'approved_columns_only'
    elif mutation == 'reference': spec['reference'] = '../escape'
    elif mutation == 'export': (reference/'native-export.yaml').write_text('changed')
    elif mutation == 'revision': spec['revision'] += 1
    else: spec['certified'] = True
    operation = service.handle(request)['operation']
    assert operation['state'] == 'failed'
    assert not backend.output_root.exists()


def test_reference_symlink_is_rejected(bound):
    service, row, request, backend, spec, reference = bound
    (backend.reference_root/'alias').symlink_to(reference, target_is_directory=True)
    spec['reference'] = 'alias'
    assert service.handle(request)['operation']['state'] == 'failed'
    assert not backend.output_root.exists()

```
