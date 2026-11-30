"""Actual service→backend→supervisor→fake child; no native model calls."""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import sys

import pytest
import yaml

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


def reviewed_reference(bound):
    """Authored receipt fixture only; does not perform native import/embedding."""
    service, row, request, backend, spec, reference = bound
    receipt = json.loads((reference/'receipt.json').read_text())
    review = {k: spec[k] for k in ('workspace_id', 'revision', 'draft_digest', 'source_sha256')}
    model, base = b'authored reviewed input', b'authored original input'
    canonical = {'data_layer': {'databases': [{'id': receipt['stages'][-1]['result']['catalog_ids'][0],
        'schemas': [{'database_name': 'b'*32, 'tables': [{'name': 'inventory', 'columns': [
            {'id': 'column-live', 'name': 'quantity', 'description': 'Available quantity'}]}]}]}]},
        'semantic_layer': {'terms': [{'columns_attributes': [{'id': 'attribute-live',
            'column_id': 'column-live', 'description': 'Available quantity'}]}]}}
    raw = yaml.safe_dump(canonical).encode()
    (reference/'native-export.yaml').write_bytes(raw)
    spec['semantic_sha256'] = digest(raw)
    receipt['stages'][-1]['result'].update(sha256=digest(raw), bytes=len(raw))
    plan = {'format': 'native-reviewed-model-plan-1', 'status': 'built_not_imported_or_embedded',
        **review, 'database_name': 'b'*32, 'model_sha256': digest(model),
        'base_semantic_sha256': digest(base),
        'projected_field_descriptions': [{'entry_id': 'field-1', 'table': 'inventory',
            'column': 'quantity', 'interpretation': 'Available quantity'}]}
    report = {'scope': 'targeted_attribute_id_visibility_not_natural_question_recall',
        'status': 'verified', 'canonical_export_sha256': spec['semantic_sha256'],
        'checks': [{'entry_id': 'field-1', 'status': 'verified', 'attribute_id': 'attribute-live',
            'hits': [{'metadata': {'id': 'attribute-live', 'database_name': 'b'*32},
                      'text': 'quantity: Available quantity'}]}]}
    report_bytes = json.dumps(report).encode()
    for name, raw in [('reviewed-model.yaml', model), ('base-native-export.yaml', base),
                      ('reviewed-plan.json', json.dumps(plan).encode()),
                      ('reviewed-visibility.json', report_bytes)]:
        (reference/name).write_bytes(raw)
    receipt.update(format='auto-ontology-reviewed-invocation-1', mode='reviewed',
        review_binding=review, model_sha256=digest(model),
        semantic_status='imported_embedding_flush_reported')
    export = receipt['stages'][-1]
    receipt['stages'] = [
        {'stage': 'official_reviewed_model_import', 'status': 'returned', 'result': {
            'database_ids': export['result']['catalog_ids'],
            'pending_embed': {'data_rows': 3, 'semantic_rows': 1},
            'embeddings': {'skipped': False, 'data_rows': 3, 'semantic_rows': 1}}}, export,
        {'stage': 'official_reviewed_attribute_visibility', 'status': 'returned', 'result': {
            'scope': report['scope'], 'status': 'verified', 'checked_fields': 1,
            'sha256': digest(report_bytes), 'canonical_export_sha256': spec['semantic_sha256']}}]
    (reference/'receipt.json').write_text(json.dumps(receipt))
    return receipt


def test_reviewed_reference_reaches_question_worker_and_retains_meaning_scope(bound):
    reviewed_reference(bound)
    service, row, request, backend, spec, reference = bound
    assert backend.prepare(row)['meaning_application'] == 'reviewed_overlay'
    operation = service.handle(request)['operation']
    assert operation['state'] == 'completed', operation
    snapshot = json.loads((backend.output_root/operation['id']/'review-snapshot.json').read_text())
    assert snapshot['meaning_application'] == 'reviewed_overlay'
    assert 'unmeasured' in snapshot['limitations'][0]


@pytest.mark.parametrize('mutation', ['revision', 'model', 'base', 'plan', 'pending',
    'skipped', 'catalog', 'visibility', 'count', 'export', 'failed_stage', 'duplicate_stage',
    'negative', 'attribute', 'empty_hits', 'wrong_hit', 'wrong_text', 'physical_text'])
def test_incomplete_reviewed_reference_never_launches(bound, mutation):
    receipt = reviewed_reference(bound)
    service, row, request, backend, spec, reference = bound
    if mutation == 'revision': receipt['review_binding']['revision'] += 1
    elif mutation in ('model', 'base'):
        (reference/('reviewed-model.yaml' if mutation == 'model' else 'base-native-export.yaml')).write_text('changed')
    elif mutation == 'plan':
        plan = json.loads((reference/'reviewed-plan.json').read_text())
        plan['database_name'] = 'c'*32
        (reference/'reviewed-plan.json').write_text(json.dumps(plan))
    elif mutation == 'pending': receipt['stages'][0]['result']['pending_embed']['data_rows'] = 4
    elif mutation == 'skipped': receipt['stages'][0]['result']['embeddings']['skipped'] = True
    elif mutation == 'catalog': receipt['stages'][0]['result']['database_ids'] = ['other']
    elif mutation == 'visibility': (reference/'reviewed-visibility.json').write_text('{}')
    elif mutation == 'count': receipt['stages'][-1]['result']['checked_fields'] = 0
    elif mutation == 'export': receipt['stages'][-1]['result']['canonical_export_sha256'] = 'f'*64
    elif mutation == 'failed_stage': receipt['stages'].append({'stage': 'partial', 'status': 'failed'})
    elif mutation == 'duplicate_stage': receipt['stages'].append(deepcopy(receipt['stages'][-1]))
    elif mutation == 'negative':
        receipt['stages'][0]['result']['pending_embed']['semantic_rows'] = -1
        receipt['stages'][0]['result']['embeddings']['semantic_rows'] = -1
    elif mutation in ('attribute', 'empty_hits', 'wrong_hit', 'wrong_text'):
        report = json.loads((reference/'reviewed-visibility.json').read_text())
        check = report['checks'][0]
        if mutation == 'attribute': check['attribute_id'] = 'unrelated'
        elif mutation == 'empty_hits': check['hits'] = []
        elif mutation == 'wrong_hit': check['hits'][0]['metadata']['id'] = 'unrelated'
        elif mutation == 'wrong_text': check['hits'][0]['text'] = 'Unrelated meaning'
        raw = json.dumps(report).encode()
        (reference/'reviewed-visibility.json').write_bytes(raw)
        receipt['stages'][-1]['result']['sha256'] = digest(raw)
    elif mutation == 'physical_text':
        document = yaml.safe_load((reference/'native-export.yaml').read_bytes())
        document['data_layer']['databases'][0]['schemas'][0]['tables'][0]['columns'][0]['description'] = 'Other meaning'
        raw = yaml.safe_dump(document).encode()
        (reference/'native-export.yaml').write_bytes(raw)
        spec['semantic_sha256'] = digest(raw)
        receipt['stages'][1]['result'].update(sha256=digest(raw), bytes=len(raw))
        report = json.loads((reference/'reviewed-visibility.json').read_text())
        report['canonical_export_sha256'] = digest(raw)
        report_raw = json.dumps(report).encode()
        (reference/'reviewed-visibility.json').write_bytes(report_raw)
        receipt['stages'][-1]['result'].update(canonical_export_sha256=digest(raw), sha256=digest(report_raw))
    (reference/'receipt.json').write_text(json.dumps(receipt))
    operation = service.handle(request)['operation']
    assert operation['state'] == 'failed'
    assert not backend.output_root.exists()


def test_process_revalidates_reviewed_artifacts_after_backend_preparation(bound):
    reviewed_reference(bound)
    service, row, request, backend, spec, reference = bound
    context = backend.prepare(row)
    (reference/'reviewed-model.yaml').write_text('changed after preparation')
    receipt = backend.run(context=context, question='List inventory', operation_id='c'*32,
        current_binding=lambda: context['binding'], cancel=lambda: False)
    assert receipt['status'] == 'failed'
    assert receipt['returncode'] is None
    assert not list(backend.output_root.glob('**/request.json'))


def test_backend_borrows_campaign_scope_and_preserves_zero_attempt_snapshot(bound, tmp_path):
    from test_shared_native_gateway import _scope_gateway
    from apps.factory_lab.native_operation_gateway import NativeOperationGateway
    service, row, request, backend, spec, reference = bound
    gateway = _scope_gateway(tmp_path, lambda *a: pytest.fail('Fake question worker must not call provider'))
    scopes = NativeOperationGateway(gateway, tmp_path/'scopes')
    backend.operation_gateway = scopes
    try:
        operation = service.handle(request)['operation']
        assert operation['state'] == 'completed', operation
        trace = operation['result']
        assert trace['cost_status'] == 'attributed_gateway_snapshot'
        assert trace['native_attempt']['gateway_cost']['attempts'] == 0
        saved = json.loads((backend.output_root/operation['id']/'question-accounting.json').read_text())
        assert saved['status'] == 'closed' and saved['usage']['attempts'] == 0
        assert saved['operation_id'] == operation['id']
        assert 'offline-secret' not in json.dumps(operation)
        assert str(tmp_path) not in json.dumps(operation)
    finally:
        gateway.close()


@pytest.fixture
def runtime(bound, tmp_path):
    from test_shared_native_gateway import _scope_gateway
    from apps.factory_lab.native_operation_gateway import NativeOperationGateway
    from apps.factory_lab.native_question_runtime import NativeQuestionRuntime
    service, row, request, backend, spec, reference = bound
    gateway = _scope_gateway(tmp_path, lambda *a: pytest.fail('Authored native import must not call provider'))
    scopes = NativeOperationGateway(gateway, tmp_path/'runtime-scopes')
    calls = []
    def importer(registry, reviewed_row, base, **kwargs):
        calls.append(True)
        kwargs['current_review']()
        target = kwargs['output_root']/('d'*32)
        target.mkdir(parents=True)
        for name in ('receipt.json','native-export.yaml'):
            (target/name).write_bytes((reference/name).read_bytes())
        local_spec = deepcopy(spec)
        local_spec.update(workspace_id=reviewed_row['id'], revision=reviewed_row['revision'],
                          draft_digest=reviewed_row['digest'])
        fake = (*bound[:4], local_spec, target)
        receipt = reviewed_reference(fake)
        receipt['invocation_id'] = target.name
        (target/'receipt.json').write_text(json.dumps(receipt))
        return receipt
    configured = {'source_grants': {spec['source_id']:spec['source_sha256']},
                  'base_references': {spec['source_id']:spec['reference']}}
    actual = NativeQuestionRuntime(service, backend.registry, configuration=configured,
        reference_root=backend.reference_root, output_root=tmp_path/'runtime',
        upstream_root=tmp_path, python_executable=sys.executable,
        operator_config=backend.operator_config, operation_gateway=scopes, importer=importer)
    service.native_questions = actual
    try:
        yield actual, calls
    finally:
        gateway.close()


def test_runtime_preserves_base_then_applies_reviewed_version_and_queries(bound, runtime):
    actual, calls = runtime
    service, row, question, backend, spec, reference = bound
    capability = service.view(row['id'])['native_questions']
    assert capability['enabled'] and capability['meaning_application'] == 'native_catalog_only'
    assert capability['apply_enabled']
    request = {'action':'native_apply','id':row['id'],'revision':row['revision'],'request_key':'apply'}
    applied = service.handle(request)
    assert applied['operation']['state'] == 'completed', applied
    assert applied['operation']['result']['phase'] == 'applied'
    assert calls == [True]
    assert service.handle(request)['reused'] and calls == [True]
    capability = service.view(row['id'])['native_questions']
    assert capability['meaning_application'] == 'reviewed_overlay' and not capability['apply_enabled']
    result = service.handle(question)['operation']
    assert result['state'] == 'completed', result
    assert result['result']['meaning_application'] == 'reviewed_overlay'
    assert result['result']['native_attempt']['gateway_cost']['attempts'] == 0
    assert 'offline-secret' not in json.dumps(service.view(row['id']))
    assert str(actual.reference_root) not in json.dumps(service.view(row['id']))


def test_runtime_denies_ungranted_snapshot_without_fallback(bound, runtime):
    actual, calls = runtime
    service, row, question, backend, spec, reference = bound
    actual.configuration['source_grants'][spec['source_id']] = 'f'*64
    assert not service.view(row['id'])['native_questions']['enabled']
    assert service.handle(question)['operation']['state'] == 'failed'
    assert calls == []


def test_runtime_failed_or_changed_publication_never_reverts_to_base(bound, runtime):
    actual, calls = runtime
    service, row, question, backend, spec, reference = bound
    path = actual._binding_path(row)
    path.parent.mkdir(parents=True)
    path.write_text('{"operation_id":"missing","binding":{}}')
    assert not service.view(row['id'])['native_questions']['enabled']
    assert service.handle(question)['operation']['state'] == 'failed'
    assert calls == []


def test_runtime_version_change_during_import_retains_failure_without_publication(bound, runtime):
    actual, calls = runtime
    service, row, question, backend, spec, reference = bound
    original = actual.importer
    def drift(*args, **kwargs):
        receipt = original(*args, **kwargs)
        changed = deepcopy(row['draft'])
        changed['metadata']['snapshot_id'] = 'changed'
        service.store.save(row['id'], changed, row['revision'])
        return receipt
    actual.importer = drift
    result = service.handle({'action':'native_apply','id':row['id'],'revision':row['revision'],
                             'request_key':'drift'})['operation']
    assert result['state'] == 'failed'
    assert result['result']['gateway_usage']['attempts'] == 0
    assert not actual._binding_path(row).exists()
    assert list(actual.reference_root.glob('reviewed-versions/*/accounting.json'))


def test_runtime_cancel_after_import_does_not_publish_or_retry(bound, runtime):
    actual, calls = runtime
    service, row, question, backend, spec, reference = bound
    original = actual.importer
    def cancelling(*args, **kwargs):
        receipt = original(*args, **kwargs)
        service.store.request_cancel(row['id'], 'cancel-apply')
        return receipt
    actual.importer = cancelling
    request = {'action':'native_apply','id':row['id'],'revision':row['revision'],'request_key':'cancel-apply'}
    result = service.handle(request)['operation']
    assert result['state'] == 'cancelled', result
    assert not actual._binding_path(row).exists()
    assert service.handle(request)['reused'] and calls == [True]


def test_runtime_prelaunch_withdrawal_and_expansion_rejected(bound, runtime):
    actual, calls = runtime
    service, row, question, backend, spec, reference = bound
    service.handle({'action':'withdraw_pending','id':row['id'],'revision':row['revision'],
        'request_key':'withdraw-apply','kind':'native_meaning_application',
        'request':{'draft_digest':row['digest']}})
    result = service.handle({'action':'native_apply','id':row['id'],'revision':row['revision'],
                             'request_key':'withdraw-apply'})
    assert result['reused'] and result['operation']['state'] == 'cancelled'
    assert calls == []
    with pytest.raises(ValueError):
        service.handle({'action':'native_apply','id':row['id'],'revision':row['revision'],
                        'request_key':'inject','reference':'/private/path'})


def test_runtime_cancelled_after_pointer_write_keeps_pointer_inactive(bound, runtime, monkeypatch):
    from apps.factory_lab import native_question_runtime as module
    actual, calls = runtime
    service, row, question, backend, spec, reference = bound
    original = module._save
    def cancel_after_pointer(path, value):
        original(path, value)
        if path == actual._binding_path(row):
            service.store.request_cancel(row['id'], 'cancel-published')
    monkeypatch.setattr(module, '_save', cancel_after_pointer)
    request = {'action':'native_apply','id':row['id'],'revision':row['revision'],'request_key':'cancel-published'}
    result = service.handle(request)['operation']
    assert result['state'] == 'cancelled', result
    assert actual._binding_path(row).exists()  # retained artifact is not active publication
    assert not service.view(row['id'])['native_questions']['enabled']
    assert service.handle(request)['reused'] and calls == [True]
    assert service.handle(question)['operation']['state'] == 'failed'
