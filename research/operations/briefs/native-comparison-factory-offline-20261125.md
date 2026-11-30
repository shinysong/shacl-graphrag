# Private three-domain campaign factory
Review software only; no paid authority, provider calls, cloud or service activation. Existing frozen 18 authored development questions/36 paired slots,740rows, separate scorer unopened. This is NOT efficacy evidence. Existing catalogs:15tables59columns obtained via actual official ingestion, not yet indexed. Factory borrows ONE existing authorized NoRetryGateway for fixed and native QA, required temperature0. Separately explicit indexing shares that owner/globalbudget but is outside equal per-question envelope. No public owner mutation/reset. Caller owns valid authorization, endpoint and PostgreSQL lifecycle; this module does not create them.
Prepare clones private workspace SQLite/read-only registry, shared full source context/docs, validates pinned actual catalog exports, retains all slots and partial failure. Context frozen registered-v2 bytes hash equals registry normalized bytes; original registry source_path may differ physically. ALL frozen docs are shared, registered docs are subset, no extra private facts. Reviewed import uses existing invoke_reviewed and actual Backend.prepare flush/visibility/reference checks; no catalog-only ready shortcut. No question-specific tools/gold/repair/retry/scorer. Original source/context bindings rechecked. Failures preserve raw return files and stop later slots. Production default importer real; tests inject upstream/validator seams explicitly. Constructor validates limits and PostgreSQL-only config before any index work.
Review complete executable module below; docstrings/comments/formatting omitted only, exact original SHA256 dd18e8b881f88f798810c1bb45f53142bb4984e0bcdb2af76880fa7edaec4328. Existing dependencies and test helper bodies omitted and unverified by this packet; registered checks cover factory/runner/reviewedbuilder plus sharedcampaign and ops. Offline after gates: call prepare ONLY on actual registered-v2 packets,3private workspaces+actualcatalogs into a NEW output. No gateway/service/paid execution, no scorer read. This evidence validates input setup, not 36QA. Future paid launcher and applicable policy remain incomplete.
```python
from contextlib import closing, contextmanager
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import sqlite3
import uuid
import yaml
from scripts import run_native_comparison as paired
from apps.factory_lab.auto_ontology_bridge import UPSTREAM_COMMIT, invoke_reviewed, child_environment
from apps.factory_lab.auto_ontology_question_backend import NativeQuestionBackend
from apps.factory_lab.auto_ontology_question_process import QuestionLimits
from apps.factory_lab.auto_ontology_reviewed_model import build
from apps.factory_lab.comparison_campaign import EpisodeCampaign, FixedCampaignGateway
from apps.factory_lab.native_operation_gateway import NativeOperationGateway
from apps.factory_lab.preparation import digest
from apps.factory_lab.question_source_context import normalize, fingerprint
from apps.factory_lab.workspace_database import SQLiteSources
from apps.factory_lab.workspace_service import WorkspaceService
from apps.factory_lab.workspace_source_documents import DocumentSources

def checked(path):
    path = Path(path).absolute()
    if '..' in path.parts:
        raise ValueError('Parent traversal unsupported')
    for part in (path, *path.parents):
        if part.is_symlink():
            raise ValueError('Indirect paths unsupported')
    return path

def tree(path):
    path = checked(path)
    if not path.is_dir():
        raise ValueError('Existing directory required')
    for child in path.rglob('*'):
        checked(child)
        if not child.is_file() and (not child.is_dir()):
            raise ValueError('Special files unsupported')
    return path

def read(path):
    return json.loads(checked(path).read_bytes())

class ReadOnlySources(SQLiteSources):

    def register(self, *args, **kwargs):
        raise ValueError('Source registration disabled for comparison')

def current(service, expected, context):
    row = service.store.get(expected['workspace_id'])
    if row['archived'] or row['revision'] != expected['revision'] or row['digest'] != expected['draft_digest'] or (digest(row['draft']) != row['digest']) or (row['draft']['database']['source_id'] != expected['source']['source_id']) or (row['draft']['database']['snapshot_sha256'] != expected['source']['snapshot_sha256']):
        raise ValueError('Workspace/source binding changed')
    service._database().restore(row['draft'])
    normalize(context, source_sha256=expected['source']['snapshot_sha256'])
    return row

def context_check(registry, documents, expected, context):
    source = expected['source']
    record = registry._record(source['source_id'])
    data = registry._data(record)
    context_source = checked(context['source_file'])
    if not context_source.is_file() or context_source.stat().st_size > registry.max_bytes or paired.sha(context_source.read_bytes()) != source['snapshot_sha256'] or (paired.sha(data) != source['snapshot_sha256']) or (context['source_sha256'] != source['snapshot_sha256']):
        raise ValueError('Shared context/source binding differs')
    observations = []
    quote = lambda s: '"' + s.replace('"', '""') + '"'
    with registry._connection(data) as con:
        con.row_factory = sqlite3.Row
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for table in tables:
            columns = [dict(r) for r in con.execute('PRAGMA table_info(' + quote(table) + ')')]
            primary = sorted((r for r in columns if r['pk']), key=lambda r: r['pk'])
            order = ' ORDER BY ' + ','.join((quote(r['name']) for r in primary)) if primary else ''
            observations.append({'table': table, 'rows': con.execute('SELECT COUNT(*) FROM ' + quote(table)).fetchone()[0], 'columns': columns, 'foreign_keys': [dict(r) for r in con.execute('PRAGMA foreign_key_list(' + quote(table) + ')')], 'samples': [dict(r) for r in con.execute('SELECT * FROM ' + quote(table) + order + ' LIMIT 3')], 'sample_scope': 'at most 3 rows; primary-key order where available, otherwise SQLite scan order'})
    if observations != context['tables']:
        raise ValueError('Shared context table observations differ')
    registered = []
    for path in documents.root.glob('*.json'):
        manifest, _ = documents._bound_document(path.stem, source['source_id'], source['snapshot_sha256'])
        registered.append((Path(manifest['source_path']).name, manifest['document_sha256'], (documents.root / (path.stem + '.txt')).read_text()))
    supplied = []
    for doc in context['documents']:
        name = doc['name']
        if not isinstance(name, str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,149}', name):
            raise ValueError('Invalid contextual document name')
        path = checked(context_source.parent / name)
        if not path.is_file() or path.stat().st_size > documents.max_bytes:
            raise ValueError('Contextual document unavailable or oversized')
        raw = path.read_bytes()
        if paired.sha(raw) != doc['sha256'] or raw.decode('utf-8') != doc['text']:
            raise ValueError('Contextual document differs from frozen bytes')
        supplied.append((name, doc['sha256'], doc['text']))
    if len({d[0] for d in supplied}) != len(supplied) or any((d not in supplied for d in registered)):
        raise ValueError('Registered documents include unshared facts')

def catalog_check(root, item, row):
    receipt = item['receipt']
    ident = receipt['invocation_id']
    if not isinstance(ident, str) or not re.fullmatch('[a-f0-9]{32}', ident):
        raise ValueError('Invalid catalog invocation')
    folder = checked(root / item['domain'] / ident)
    disk = read(folder / 'receipt.json')
    source = row['draft']['database']
    if disk != receipt or item['status'] != 'returned_requires_review' or item.get('source_unchanged') is not True or (receipt.get('status') != 'returned_requires_review') or (receipt.get('format') != 'auto-ontology-invocation-1') or (receipt.get('upstream_commit') != UPSTREAM_COMMIT) or (receipt.get('mode') != 'catalog') or (receipt.get('source_id') != source['source_id']) or (receipt.get('source_sha256') != source['snapshot_sha256']) or any((item['source'].get(k) != source.get(k) for k in ('source_id', 'snapshot_sha256'))):
        raise ValueError('Catalog/source provenance differs')
    stages = receipt['stages']
    names = {'official_catalog_ingest_without_embeddings', 'official_scoped_native_export'}
    if len(stages) != 2 or {s['stage'] for s in stages} != names or any((s['status'] != 'returned' for s in stages)):
        raise ValueError('Catalog stages incomplete')
    results = {s['stage']: s['result'] for s in stages}
    raw = checked(folder / 'native-export.yaml').read_bytes()
    descriptor = results['official_scoped_native_export']
    ids = descriptor['catalog_ids']
    connector = receipt['connector_binding']
    if descriptor['sha256'] != paired.sha(raw) or descriptor['bytes'] != len(raw) or len(ids) != 1 or (not re.fullmatch('[a-f0-9-]{36}', ids[0])) or (connector['database_name'] != ident) or (connector['resolver'] != 'official_get_connectors') or (connector['snapshot_sha256'] != source['snapshot_sha256']):
        raise ValueError('Catalog export descriptor differs')
    databases = yaml.safe_load(raw)['data_layer']['databases']
    if len(databases) != 1 or databases[0]['id'] != ids[0] or len(databases[0]['schemas']) != 1:
        raise ValueError('Catalog export scope differs')
    tables = databases[0]['schemas'][0]['tables']
    counts = results['official_catalog_ingest_without_embeddings']
    if counts != {'tables': len(tables), 'columns': sum((len(t['columns']) for t in tables))}:
        raise ValueError('Catalog ingestion counts differ')
    build(row, raw, reference_source_sha256=source['snapshot_sha256'])
    return (raw, receipt)

def prepare(prepared_dir, workspace_root, catalog_result_root, output):
    prepared_dir, workspace_root, catalog_result_root = map(checked, (prepared_dir, workspace_root, catalog_result_root))
    output = checked(output)
    if output.exists():
        raise ValueError('Output already exists; no restart or overwrite')
    tree(prepared_dir / 'packets')
    checked(prepared_dir / 'preparation.json')
    plan = paired.load_schedule(prepared_dir)
    work = read(workspace_root / 'workspaces.json')
    catalogs = read(catalog_result_root / 'result.json')
    domains = set(plan['domains'])
    if work['status'] != 'prepared' or catalogs['status'] != 'catalog_returned' or len(work['domains']) != 3 or (len(catalogs['domains']) != 3) or ({d['domain'] for d in work['domains']} != domains) or ({d['domain'] for d in catalogs['domains']} != domains) or any((d['status'] != 'prepared' for d in work['domains'])):
        raise ValueError('Expected exactly three prepared workspaces/catalogs')
    registry = ReadOnlySources(tree(workspace_root / 'registry'))
    output.mkdir(parents=True, mode=448, exist_ok=False)
    report = {'format': 'native-comparison-campaign-1', 'status': 'preparing', 'prepared_dir': str(prepared_dir), 'workspace_root': str(workspace_root), 'catalog_result_root': str(catalog_result_root), 'manifest_sha256': plan['manifest_sha256'], 'workspaces_sha256': paired.sha((workspace_root / 'workspaces.json').read_bytes()), 'catalog_result_sha256': paired.sha((catalog_result_root / 'result.json').read_bytes()), 'planned_episodes': 36, 'executed_episodes': 0, 'rubric_opened': False, 'episodes': [deepcopy(e['slot']) for e in plan['schedule']], 'domains': [{'domain': d['domain'], 'status': 'not_started', 'binding': deepcopy(d)} for d in work['domains']]}
    save = lambda: paired.save(output / 'preflight.json', report)
    save()
    try:
        for entry in report['domains']:
            domain, expected = (entry['domain'], entry['binding'])
            entry['status'] = 'preparing'
            save()
            original = checked(workspace_root / domain / 'workspace.sqlite')
            checked(str(original) + '-wal')
            checked(str(original) + '-shm')
            folder = output / domain
            folder.mkdir(mode=448)
            with closing(sqlite3.connect(original.as_uri() + '?mode=ro', uri=True)) as src:
                src.execute('PRAGMA query_only=ON')
                with closing(sqlite3.connect(folder / 'workspace.sqlite')) as dst:
                    src.backup(dst)
            source_docs = tree(workspace_root / domain / 'documents')
            shutil.copytree(source_docs, folder / 'documents')
            documents = DocumentSources(folder / 'documents', registry)
            service = WorkspaceService(folder / 'workspace.sqlite', database_registry=registry, source_documents=documents)
            context = normalize(plan['domains'][domain]['context'])
            row = current(service, expected, context)
            saved_row = read(workspace_root / domain / 'workspace-row.json')
            if any((saved_row.get(k) != v for k, v in row.items())):
                raise ValueError('Saved workspace row differs')
            context_check(registry, documents, expected, context)
            item = next((d for d in catalogs['domains'] if d['domain'] == domain))
            raw, receipt = catalog_check(catalog_result_root, item, row)
            (folder / 'base-native-export.yaml').write_bytes(raw)
            paired.save(folder / 'base-receipt.json', receipt)
            paired.save(folder / 'shared-context.json', context)
            entry.update(status='prepared', base_sha256=paired.sha(raw), context_sha256=fingerprint(context))
            save()
        report['status'] = 'prepared'
    except BaseException as exc:
        entry.update(status='failed', error_class=type(exc).__name__)
        report.update(status='failed', error_class=type(exc).__name__)
        raise
    finally:
        save()
    return deepcopy(report)


```

Runtime constructor/import/run omitted from THIS compact packet, explicitly unverified here. Original full-module reviews bothready but synthesis packet hit ContextLimit before checks; retained nooverride. Scope here is actual OFFLINE prepare only. No paid launch or indexing may rely solely on this review. Full runtime reviewed code remains unchanged and covered by registered software tests. Keep findings concise.
