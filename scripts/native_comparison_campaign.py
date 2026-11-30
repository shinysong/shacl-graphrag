"""Private SAME3 setup borrowing one existing owner; never grants paid authority.

Preparation is offline. Reviewed import/indexing is explicit and separate from
questions. Failures retain artifacts and the original 36-slot denominator.
Injected importers are operator/test seams, not evidence of real upstream work.
"""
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
    """Reject symlinks in every existing component, including supplied roots."""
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
        if not child.is_file() and not child.is_dir():
            raise ValueError('Special files unsupported')
    return path


def read(path):
    return json.loads(checked(path).read_bytes())


class ReadOnlySources(SQLiteSources):
    def register(self, *args, **kwargs):
        raise ValueError('Source registration disabled for comparison')


def current(service, expected, context):
    row = service.store.get(expected['workspace_id'])
    if (row['archived'] or row['revision'] != expected['revision'] or
            row['digest'] != expected['draft_digest'] or digest(row['draft']) != row['digest'] or
            row['draft']['database']['source_id'] != expected['source']['source_id'] or
            row['draft']['database']['snapshot_sha256'] != expected['source']['snapshot_sha256']):
        raise ValueError('Workspace/source binding changed')
    service._database().restore(row['draft'])
    normalize(context, source_sha256=expected['source']['snapshot_sha256'])
    return row


def context_check(registry, documents, expected, context):
    source = expected['source']
    record = registry._record(source['source_id'])
    data = registry._data(record)
    context_source = checked(context['source_file'])
    if (not context_source.is_file() or context_source.stat().st_size > registry.max_bytes or
            paired.sha(context_source.read_bytes()) != source['snapshot_sha256'] or
            paired.sha(data) != source['snapshot_sha256'] or
            context['source_sha256'] != source['snapshot_sha256']):
        raise ValueError('Shared context/source binding differs')
    observations = []
    quote = lambda s: '"' + s.replace('"', '""') + '"'
    with registry._connection(data) as con:
        con.row_factory = sqlite3.Row
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for table in tables:
            columns = [dict(r) for r in con.execute('PRAGMA table_info(' + quote(table) + ')')]
            primary = sorted((r for r in columns if r['pk']), key=lambda r:r['pk'])
            order = ' ORDER BY ' + ','.join(quote(r['name']) for r in primary) if primary else ''
            observations.append({'table':table,
                'rows':con.execute('SELECT COUNT(*) FROM '+quote(table)).fetchone()[0],
                'columns':columns,
                'foreign_keys':[dict(r) for r in con.execute('PRAGMA foreign_key_list('+quote(table)+')')],
                'samples':[dict(r) for r in con.execute('SELECT * FROM '+quote(table)+order+' LIMIT 3')],
                'sample_scope':'at most 3 rows; primary-key order where available, otherwise SQLite scan order'})
    if observations != context['tables']:
        raise ValueError('Shared context table observations differ')
    registered = []
    for path in documents.root.glob('*.json'):
        manifest, _ = documents._bound_document(path.stem, source['source_id'], source['snapshot_sha256'])
        registered.append((Path(manifest['source_path']).name, manifest['document_sha256'],
                           (documents.root/(path.stem+'.txt')).read_text()))
    supplied = []
    for doc in context['documents']:
        name = doc['name']
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,149}', name):
            raise ValueError('Invalid contextual document name')
        path = checked(context_source.parent/name)
        if not path.is_file() or path.stat().st_size > documents.max_bytes:
            raise ValueError('Contextual document unavailable or oversized')
        raw = path.read_bytes()
        if paired.sha(raw) != doc['sha256'] or raw.decode('utf-8') != doc['text']:
            raise ValueError('Contextual document differs from frozen bytes')
        supplied.append((name, doc['sha256'], doc['text']))
    if len({d[0] for d in supplied}) != len(supplied) or any(d not in supplied for d in registered):
        raise ValueError('Registered documents include unshared facts')


def catalog_check(root, item, row):
    receipt = item['receipt']
    ident = receipt['invocation_id']
    if not isinstance(ident, str) or not re.fullmatch('[a-f0-9]{32}', ident):
        raise ValueError('Invalid catalog invocation')
    folder = checked(root/item['domain']/ident)
    disk = read(folder/'receipt.json')
    source = row['draft']['database']
    if (disk != receipt or item['status'] != 'returned_requires_review' or
            item.get('source_unchanged') is not True or
            receipt.get('status') != 'returned_requires_review' or
            receipt.get('format') != 'auto-ontology-invocation-1' or
            receipt.get('upstream_commit') != UPSTREAM_COMMIT or receipt.get('mode') != 'catalog' or
            receipt.get('source_id') != source['source_id'] or
            receipt.get('source_sha256') != source['snapshot_sha256'] or
            any(item['source'].get(k) != source.get(k) for k in ('source_id','snapshot_sha256'))):
        raise ValueError('Catalog/source provenance differs')
    stages = receipt['stages']
    names = {'official_catalog_ingest_without_embeddings','official_scoped_native_export'}
    if (len(stages) != 2 or {s['stage'] for s in stages} != names or
            any(s['status'] != 'returned' for s in stages)):
        raise ValueError('Catalog stages incomplete')
    results = {s['stage']:s['result'] for s in stages}
    raw = checked(folder/'native-export.yaml').read_bytes()
    descriptor = results['official_scoped_native_export']
    ids = descriptor['catalog_ids']
    connector = receipt['connector_binding']
    if (descriptor['sha256'] != paired.sha(raw) or descriptor['bytes'] != len(raw) or
            len(ids) != 1 or not re.fullmatch('[a-f0-9-]{36}', ids[0]) or
            connector['database_name'] != ident or
            connector['resolver'] != 'official_get_connectors' or
            connector['snapshot_sha256'] != source['snapshot_sha256']):
        raise ValueError('Catalog export descriptor differs')
    databases = yaml.safe_load(raw)['data_layer']['databases']
    if len(databases) != 1 or databases[0]['id'] != ids[0] or len(databases[0]['schemas']) != 1:
        raise ValueError('Catalog export scope differs')
    tables = databases[0]['schemas'][0]['tables']
    counts = results['official_catalog_ingest_without_embeddings']
    if counts != {'tables':len(tables),'columns':sum(len(t['columns']) for t in tables)}:
        raise ValueError('Catalog ingestion counts differ')
    # Existing reviewed builder independently checks exact table/column coverage.
    build(row, raw, reference_source_sha256=source['snapshot_sha256'])
    return raw, receipt


def prepare(prepared_dir, workspace_root, catalog_result_root, output):
    prepared_dir, workspace_root, catalog_result_root = map(checked,
        (prepared_dir, workspace_root, catalog_result_root))
    output = checked(output)
    if output.exists():
        raise ValueError('Output already exists; no restart or overwrite')
    tree(prepared_dir/'packets'); checked(prepared_dir/'preparation.json')
    plan = paired.load_schedule(prepared_dir)
    work = read(workspace_root/'workspaces.json')
    catalogs = read(catalog_result_root/'result.json')
    domains = set(plan['domains'])
    if (work['status'] != 'prepared' or catalogs['status'] != 'catalog_returned' or
            len(work['domains']) != 3 or len(catalogs['domains']) != 3 or
            {d['domain'] for d in work['domains']} != domains or
            {d['domain'] for d in catalogs['domains']} != domains or
            any(d['status'] != 'prepared' for d in work['domains'])):
        raise ValueError('Expected exactly three prepared workspaces/catalogs')
    registry = ReadOnlySources(tree(workspace_root/'registry'))
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    report = {'format':'native-comparison-campaign-1','status':'preparing',
        'prepared_dir':str(prepared_dir),'workspace_root':str(workspace_root),
        'catalog_result_root':str(catalog_result_root),
        'manifest_sha256':plan['manifest_sha256'],
        'workspaces_sha256':paired.sha((workspace_root/'workspaces.json').read_bytes()),
        'catalog_result_sha256':paired.sha((catalog_result_root/'result.json').read_bytes()),
        'planned_episodes':36,'executed_episodes':0,'rubric_opened':False,
        'episodes':[deepcopy(e['slot']) for e in plan['schedule']],
        'domains':[{'domain':d['domain'],'status':'not_started','binding':deepcopy(d)} for d in work['domains']]}
    save = lambda:paired.save(output/'preflight.json', report)
    save()
    try:
        for entry in report['domains']:
            domain, expected = entry['domain'], entry['binding']
            entry['status'] = 'preparing'; save()
            original = checked(workspace_root/domain/'workspace.sqlite')
            checked(str(original)+'-wal'); checked(str(original)+'-shm')
            folder = output/domain; folder.mkdir(mode=0o700)
            with closing(sqlite3.connect(original.as_uri()+'?mode=ro', uri=True)) as src:
                src.execute('PRAGMA query_only=ON')
                with closing(sqlite3.connect(folder/'workspace.sqlite')) as dst:
                    src.backup(dst)
            source_docs = tree(workspace_root/domain/'documents')
            shutil.copytree(source_docs, folder/'documents')
            documents = DocumentSources(folder/'documents', registry)
            service = WorkspaceService(folder/'workspace.sqlite', database_registry=registry, source_documents=documents)
            context = normalize(plan['domains'][domain]['context'])
            row = current(service, expected, context)
            saved_row = read(workspace_root/domain/'workspace-row.json')
            if any(saved_row.get(k) != v for k, v in row.items()):
                raise ValueError('Saved workspace row differs')
            context_check(registry, documents, expected, context)
            item = next(d for d in catalogs['domains'] if d['domain'] == domain)
            raw, receipt = catalog_check(catalog_result_root, item, row)
            (folder/'base-native-export.yaml').write_bytes(raw)
            paired.save(folder/'base-receipt.json', receipt)
            paired.save(folder/'shared-context.json', context)
            entry.update(status='prepared', base_sha256=paired.sha(raw),
                         context_sha256=fingerprint(context))
            save()
        report['status'] = 'prepared'
    except BaseException as exc:
        entry.update(status='failed', error_class=type(exc).__name__)
        report.update(status='failed', error_class=type(exc).__name__)
        raise
    finally:
        save()
    return deepcopy(report)


class ComparisonFactory:
    """Borrow an existing owner; caller separately authorizes explicit indexing."""
    def __init__(self, prepared_output, owner, *, operator_config, upstream_root,
                 python_executable, episode_policy, chat_max_tokens, question_limits,
                 importer=invoke_reviewed):
        self.root = tree(prepared_output)
        self.report = read(self.root/'preflight.json')
        if self.report['status'] != 'prepared' or (self.root/'setup.json').exists():
            raise ValueError('Fresh prepared output required; no restart')
        if not isinstance(question_limits, QuestionLimits):
            raise ValueError('Explicit QuestionLimits required')
        question_limits.validate()
        self.owner, self.importer = owner, importer
        self.config = deepcopy(operator_config)
        if any(k in self.config for k in ('gateway','request_id','reservation_id')):
            raise ValueError('Operation gateway and identifiers are factory-owned')
        child_environment(self.config, 'catalog')  # Pure validation; never connect.
        self.upstream, self.python, self.limits = upstream_root, python_executable, question_limits
        self.campaign = EpisodeCampaign(owner, self.root/'episodes', episode_policy, chat_max_tokens)
        self.fixed = FixedCampaignGateway(self.campaign)
        self.questions = NativeOperationGateway(owner, self.root/'question-gateway', request_handler=self.campaign.handle)
        self.indexing = NativeOperationGateway(owner, self.root/'indexing-gateway')
        self.registry = ReadOnlySources(tree(Path(self.report['workspace_root'])/'registry'))
        self.services, self.bindings, self.references = {}, {}, {}
        for entry in self.report['domains']:
            domain, expected = entry['domain'], entry['binding']
            folder = self.root/domain
            documents = DocumentSources(tree(folder/'documents'), self.registry)
            service = WorkspaceService(folder/'workspace.sqlite', question_gateway=self.fixed,
                database_registry=self.registry, source_documents=documents)
            context = read(folder/'shared-context.json')
            if fingerprint(context) != entry['context_sha256']:
                raise ValueError('Saved context drift')
            def provider(row, service=service, expected=expected, context=context):
                saved = current(service, expected, context)
                if row != saved:
                    raise ValueError('Context workspace version differs')
                context_check(self.registry, service.source_documents, expected, context)
                return deepcopy(context)
            service.question_source_context = provider
            provider(current(service, expected, context))
            self.services[domain], self.bindings[domain] = service, expected
        self.setup = {'status':'not_started','planned_episodes':36,'executed_episodes':0,
                      'domains':[{'domain':d,'status':'not_started'} for d in self.services]}

    def import_reviewed(self):
        if self.setup['status'] != 'not_started' or (self.root/'setup.json').exists():
            raise ValueError('Indexing already attempted; no restart')
        self.setup['status'] = 'running'
        try:
            for item in self.setup['domains']:
                domain = item['domain']; service = self.services[domain]
                item.update(status='started', operation_id=uuid.uuid4().hex)
                paired.save(self.root/'setup.json', self.setup)
                oid = item['operation_id']; folder = self.root/domain
                context = service.question_source_context(service.store.get(self.bindings[domain]['workspace_id']))
                row = current(service, self.bindings[domain], context)
                raw = checked(folder/'base-native-export.yaml').read_bytes()
                entry = next(e for e in self.report['domains'] if e['domain'] == domain)
                if paired.sha(raw) != entry['base_sha256']:
                    raise ValueError('Base catalog changed')
                def review():
                    now = current(service, self.bindings[domain], context)
                    if service.question_source_context(now) != context:
                        raise ValueError('Context drift during indexing')
                    return {'workspace_id':now['id'],'revision':now['revision'],
                        'draft_digest':now['digest'],'source_sha256':context['source_sha256']}
                with self.indexing.open(oid) as gateway:
                    receipt = self.importer(self.registry, deepcopy(row), raw,
                        output_root=folder/'reviewed', upstream_root=self.upstream,
                        python_executable=self.python, operator_config={**self.config,
                            'gateway':gateway,'request_id':oid,'reservation_id':oid}, current_review=review)
                    paired.save(folder/'import-return.json', receipt)
                paired.save(folder/'indexing-accounting.json', self.indexing.receipt(oid))
                review()
                ident = receipt.get('invocation_id')
                if not isinstance(ident,str) or not re.fullmatch('[a-f0-9]{32}',ident):
                    raise ValueError('Invalid reviewed invocation')
                reference = checked(folder/'reviewed'/ident)
                semantic = checked(reference/'native-export.yaml').read_bytes()
                binding = {**review(),'source_id':row['draft']['database']['source_id'],
                    'semantic_sha256':paired.sha(semantic),'reference':str(reference.relative_to(self.root))}
                binding['access_grant'] = {'scope':'complete_registered_snapshot',
                    'source_id':binding['source_id'],'source_sha256':binding['source_sha256']}
                def resolve(requested, binding=deepcopy(binding), service=service):
                    service.question_source_context(requested)
                    return deepcopy(binding)
                backend = NativeQuestionBackend(self.registry, resolve=resolve,
                    reference_root=self.root, output_root=folder/'questions', upstream_root=self.upstream,
                    python_executable=self.python, operator_config=self.config,
                    limits=self.limits, operation_gateway=self.questions)
                validated = backend.prepare(row)  # Real receipt/flush/visibility validation is mandatory.
                if validated['meaning_application'] != 'reviewed_overlay':
                    raise ValueError('Catalog-only reference is not reviewed ready QA')
                paired.save(folder/'question-binding.json', binding)
                service.native_questions = backend
                self.references[domain] = binding
                item.update(status='validated', reference=binding['reference'])
                paired.save(self.root/'setup.json', self.setup)
            self.setup['status'] = 'ready'
        except BaseException as exc:
            item.update(status='failed', error_class=type(exc).__name__)
            self.setup.update(status='failed', error_class=type(exc).__name__)
            raise
        finally:
            paired.save(self.root/'setup.json', self.setup)
        return deepcopy(self.setup)

    index = import_reviewed

    @contextmanager
    def episode_scope(self, key, engine):
        if not self.owner.readiness()['ready']:
            raise paired.AdmissionDenied('Existing campaign declines admission')
        with self.campaign.scope(key, engine) as usage:
            yield usage

    def run(self, *, stop=None):
        if self.setup['status'] != 'ready' or len(self.references) != 3:
            raise ValueError('All three reviewed references must validate before questions')
        plan = paired.load_schedule(checked(self.report['prepared_dir']))
        if plan['manifest_sha256'] != self.report['manifest_sha256']:
            raise ValueError('Frozen schedule drift')
        for domain, service in self.services.items():
            row = service.store.get(self.bindings[domain]['workspace_id'])
            service.question_source_context(row)
            service.native_questions.prepare(row)
        return paired.run(self.report['prepared_dir'], self.bindings, self.services,
            self.root/'paired-run', episode_scope=self.episode_scope, stop=stop)
