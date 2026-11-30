# Private comparator workspaces from existing authored packs
Independent review only ownpacket/output, no edits/source/otherreviews/secrets/gold/calls. Currentgoal actualnative QA on11rowshop done but frozen3domain36comparison remainsunexecuted. This step creates PRIVATE offlineserviceworkspaces for3frozenauthoredsources, no publicgrants/config/services/catalog/modelcalls. Uses existing trackedcanonical bind_config.py/query-config.json/runtime-questions.json fromexamples domainpacks, not frozen6newquestions orrubric. Existing4supportedqueries/domain arepreparedthroughactualWorkspaceService relation/querypropose/approve lifecycle andsanityexecutedwithOLDpackdefaults; expectedmissingdiagnostics NOTturnedintoquerycatalog. Newfrozenquestions muststillmodelselecttools, no perquestionqueriesadded. Missingcapability/withholding/wronginterpretation remainsfutureoutcome.
Allfields markedsource_only withliteral 'Recorded source column: table.column', explicitSCRIPTED DEVELOPMENT approval/note, NOTindependenthumansemanticvalidation. ExistingAPIhuman_confirmed=True is explicit scripted operator confirmation for authoredfixtures, not externalhumanvalidation; no realuserdatapermission inferred. Existingselectedpolicyparagraphonlyreviewedviaordinarysource-document binding, notfullpolicytruth. Bothenginesmustreceivefullsamepreparedsource/policy/meanings/catalognextstage; nativecatalognotcreatedhere.
Important discoveredissue: SQLiteSources.register usesSQLitebackup/journalnormalization; capturedbytehashmaydifferfromfrozenfile. DoNOTbypassregistryorfakeSHA. Recordbothbytehashes and fullcontentlogicaldigest(tableSQL andallrows preservingNULL/types/duplicates); requireequalcontents andoriginalSHAunchanged. Bothfuturearms mustuse SAMEregisteredbytes; v1contextcurrentlyboundoriginalfile so cannotpassitunchanged. Neednewderivedcontextfreeze retaininglineage (notimplementedinthisstep). Currentlogicaldigest only ordinaryauthoredtables/JSONcompatiblevalues, notarbitraryDB/index/view/trigger equality or hugeperformance guarantee. Sharedmanifesttrusted authored input, notauthenticatedsource. Only3knownscope domains. Nooverwrite; errorsretainall3domainrecords/failurepartialsdurabletrace, noretry.
Full script/test code below. Existingservice/binder internals notincluded, markunverified exceptproposedactualchecks. Registered data-preparation-tests,source-query-tests,research-ops-tests. Actualpostgateoncepreparewillverifycurrentfrozen740rows; noQAaccuracyclaimfrom12sanityexecutions. OutputcontainsprivateSQLiteworkspaces and sourceIDs, notpublished.

## scripts/prepare_native_comparison_workspaces.py
```python
"""Build private fixed-comparator workspaces using existing authored query packs.

No model, upstream catalog, public grant or question-specific new query is made.
Scripted development approvals are not independent human semantic validation.
"""
import argparse
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from apps.factory_lab.workspace_database import SQLiteSources
from apps.factory_lab.workspace_source_documents import DocumentSources
from apps.factory_lab.workspace_service import WorkspaceService
from apps.factory_lab.workspace_database_question_service import build_catalog


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))


def logical_digest(path):
    """Full authored DB contents, not samples; omit physical SQLite file headers."""
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro&immutable=1', uri=True) as con:
        tables = list(con.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"))
        value = []
        for name, sql in tables:
            quoted = '"' + name.replace('"', '""') + '"'
            rows = list(con.execute('SELECT * FROM ' + quoted))
            # Serialize each complete row before sorting; preserves NULL/type/value.
            serialized = sorted(json.dumps(row, ensure_ascii=False, allow_nan=False) for row in rows)
            value.append({'name': name, 'sql': sql, 'rows': serialized})
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True).encode())


def prepare(freeze, output, packs=ROOT / 'examples/factory_lab/extensions/domain-packs'):
    freeze, output, packs = Path(freeze), Path(output), Path(packs)
    if output.exists():
        raise ValueError('Output already exists; preserve prior attempts')
    frozen = json.loads((freeze / 'sources/manifest.json').read_text())['datasets']
    if {s['domain'] for s in frozen} != {'commerce-small', 'manufacturing-small', 'organization-small'} or len(frozen) != 3:
        raise ValueError('Expected the frozen three-domain development scope')
    spec = importlib.util.spec_from_file_location('authored_query_config_binder', packs / 'bind_config.py')
    binder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(binder)
    output.mkdir(parents=True, mode=0o700)
    registry = SQLiteSources(output / 'registry')
    report = {'format': 'native-comparison-workspaces-1', 'status': 'preparing',
        'domains': [{'domain': s['domain'], 'status': 'not_started'} for s in frozen],
        'model_calls': 0, 'comparison_episodes_executed': 0,
        'approval_scope': 'Scripted authored-development setup, not independently validated human approvals.',
        'limitations': ['Existing four query configurations per domain; unsupported capabilities are retained in future comparison.',
            'No native semantic catalog or embedding index is created here.',
            'Captured registry bytes may differ from frozen bytes; full logical contents must match.',
            'Prepared v1 context hashes refer to original files; paired runner must use registered snapshot hash and retain lineage.']}
    save(output / 'workspaces.json', report)
    try:
        for item, frozen_source in zip(report['domains'], frozen):
            domain = frozen_source['domain']
            original = freeze / 'sources' / domain / 'source.sqlite'
            before = sha(original.read_bytes())
            if before != frozen_source['source_sha256']:
                raise ValueError('Frozen source hash mismatch')
            source = registry.register(original, label='Private comparison: ' + domain)
            captured = registry.root / (source['source_id'] + '.sqlite')
            logical_before = logical_digest(original)
            if logical_before != logical_digest(captured):
                raise ValueError('Registered snapshot changed logical source contents')
            folder = output / domain
            folder.mkdir(mode=0o700)
            documents = DocumentSources(folder / 'documents', registry)
            service = WorkspaceService(folder / 'workspace.sqlite', database_registry=registry, source_documents=documents)
            config_path = packs / domain / 'query-config.json'
            question_path = packs / domain / 'runtime-questions.json'
            config = json.loads(config_path.read_text())
            # Existing pack questions label existing tools, never the new frozen evaluation questions.
            authored_questions = json.loads(question_path.read_text())
            row = service.handle({'action': 'create_database', 'title': domain,
                'source_id': source['source_id'], 'metadata': {}, 'domain': 'generic'})
            row = service.handle({'action': 'change', 'id': row['id'], 'revision': row['revision'],
                'decisions': [{'entry_id': e['id'], 'status': 'approved', 'target': 'source_only',
                    'note': 'Scripted authored-development approval; semantic correctness unverified.',
                    'interpretation': 'Recorded source column: ' + e['source']['file'] + '.' + e['source']['column']}
                    for e in row['draft']['entries']]})
            trace = []
            def call(action, **body):
                request = {'action': action, 'id': row['id'], 'revision': row['revision'],
                    'request_key': 'prepare-' + str(len(trace)), **body}
                attempt = {'request': request, 'state': 'started'}
                trace.append(attempt); save(folder / 'setup-trace.json', trace)
                try:
                    answer = service.handle(request)
                    operation = answer['operation']
                    attempt.update(state='returned', operation=operation)
                    if operation['state'] != 'completed':
                        raise ValueError('Setup operation failed: ' + str(operation.get('error')))
                    return operation
                except Exception as exc:
                    attempt.update(state='failed', error_class=type(exc).__name__)
                    raise
                finally:
                    save(folder / 'setup-trace.json', trace)
            policy = next(d for d in frozen_source['documents'] if d['name'] == config['policy_document'])
            data = (freeze / 'sources' / domain / policy['name']).read_bytes()
            if sha(data) != policy['sha256'] or len(data) != policy['bytes']:
                raise ValueError('Frozen policy hash mismatch')
            binding = {'source_id': source['source_id'], 'snapshot_sha256': source['snapshot_sha256']}
            doc = documents.register(freeze / 'sources' / domain / policy['name'], **binding,
                label='Authored development policy; interpretation unverified')
            paragraphs = documents.inspect(doc['document_id'], **binding)['paragraphs']
            matched = [p for p in paragraphs if documents.read_paragraph(doc['document_id'], p['paragraph_id'],
                **binding, document_sha256=doc['document_sha256'])['text'].startswith(config['policy_paragraph_prefix'])]
            if len(matched) != 1:
                raise ValueError('Existing configured policy paragraph must match once')
            review = call('database_document_review', document_id=doc['document_id'],
                paragraph_id=matched[0]['paragraph_id'], document_sha256=doc['document_sha256'],
                interpretation='Scripted authored source paragraph binding; policy truth unverified.')
            plans = binder.bind(config, authored_questions, row['draft'], policy_review_operation_id=review['id'])
            sanity = []
            for plan in plans:
                if plan['status'] != 'supported':
                    # Do not turn missing-evidence diagnostic answers into runtime descriptors.
                    continue
                relations = []
                for relation in plan['relation_specs'].values():
                    proposed = call('database_relation_propose', spec=relation, origin=plan['origin'])
                    approved = call('database_relation_approve', proposal_operation_id=proposed['id'],
                        note='Scripted authored FK endpoint approval; not independent semantic review.', human_confirmed=True)
                    relations.append(approved['id'])
                proposed = call('database_query_propose', spec=plan['spec'], origin=plan['origin'], relation_operation_ids=relations)
                approved = call('database_query_approve', proposal_operation_id=proposed['id'],
                    note='Scripted authored-development query approval; not independent semantic review.', human_confirmed=True)
                executed = call('database_query_execute', approval_operation_id=approved['id'], parameters=plan['parameters'])
                sanity.append({'approval_operation_id': approved['id'], 'execution_operation_id': executed['id'],
                    'scope': 'Existing pack default parameters; software sanity execution, not frozen question selection or accuracy.'})
            catalog_report = {}
            catalog = build_catalog(service, row, catalog_report, None)
            save(folder / 'fixed-catalog.json', catalog)
            save(folder / 'workspace-row.json', row)
            save(folder / 'sanity-executions.json', sanity)
            if sha(original.read_bytes()) != before:
                raise ValueError('Original frozen source changed')
            item.update(status='prepared', workspace_id=row['id'], revision=row['revision'], draft_digest=row['digest'],
                source=source, frozen_source_sha256=before, logical_source_sha256=logical_before,
                catalog_queries=len(catalog), sanity_queries_executed=len(sanity),
                reviewed_fields=[{'table': e['source']['file'], 'column': e['source']['column'],
                    'interpretation': e['interpretation']} for e in row['draft']['entries']],
                query_config_sha256=sha(config_path.read_bytes()), tool_question_labels_sha256=sha(question_path.read_bytes()),
                binder_sha256=sha((packs / 'bind_config.py').read_bytes()), catalog_preflight=catalog_report)
            save(output / 'workspaces.json', report)
        report['status'] = 'prepared'
    except BaseException as exc:
        report.update(status='failed', error_class=type(exc).__name__)
        save(output / 'workspaces.json', report)
        raise
    save(output / 'workspaces.json', report)
    return deepcopy(report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('freeze', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = prepare(args.freeze, args.output)
    print(json.dumps({'status': result['status'], 'domains': len(result['domains']),
        'sanity_queries_executed': sum(x['sanity_queries_executed'] for x in result['domains']),
        'comparison_episodes_executed': 0, 'model_calls': 0}))

```
## tests/test_preparation_native_workspaces.py
```python
"""Real private service/SQLite setup checks, no models or frozen QA scoring."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('prepare_native_workspaces', ROOT / 'scripts/prepare_native_comparison_workspaces.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PrivateComparatorSetup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.freeze = self.root / 'freeze'
        sources = []
        for domain in ('commerce-small', 'manufacturing-small', 'organization-small'):
            pack = ROOT / 'examples/factory_lab/extensions/domain-packs' / domain
            target = self.freeze / 'sources' / domain
            target.mkdir(parents=True)
            shutil.copyfile(pack / 'source.seed.sqlite', target / 'source.sqlite')
            documents = []
            for p in sorted((pack / 'documents').glob('*.txt')):
                shutil.copyfile(p, target / p.name)
                documents.append({'name': p.name, 'bytes': p.stat().st_size,
                    'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
            sources.append({'domain': domain, 'source_sha256': hashlib.sha256((target / 'source.sqlite').read_bytes()).hexdigest(),
                'documents': documents})
        (self.freeze / 'sources/manifest.json').write_text(json.dumps({'datasets': sources}))

    def test_real_existing_catalogs_and_queries_preserve_source_lineage(self):
        result = module.prepare(self.freeze, self.root / 'private')
        self.assertEqual(result['status'], 'prepared')
        self.assertEqual(result['model_calls'], 0)
        self.assertEqual(result['comparison_episodes_executed'], 0)
        self.assertEqual([d['catalog_queries'] for d in result['domains']], [4, 4, 4])
        self.assertEqual(sum(d['sanity_queries_executed'] for d in result['domains']), 12)
        for domain in result['domains']:
            original = self.freeze / 'sources' / domain['domain'] / 'source.sqlite'
            captured = self.root / 'private/registry' / (domain['source']['source_id'] + '.sqlite')
            self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), domain['frozen_source_sha256'])
            self.assertEqual(module.logical_digest(original), module.logical_digest(captured))
            catalog = json.loads((self.root / 'private' / domain['domain'] / 'fixed-catalog.json').read_text())
            self.assertEqual(len(catalog), 4)
            self.assertTrue(domain['catalog_preflight']['complete'])
            self.assertNotIn('missing_evidence', json.dumps(catalog))
        with self.assertRaisesRegex(ValueError, 'already exists'):
            module.prepare(self.freeze, self.root / 'private')

    def test_source_failure_retains_denominator_and_refuses_restart(self):
        with sqlite3.connect(self.freeze / 'sources/commerce-small/source.sqlite') as con:
            con.execute('DELETE FROM products')
        with self.assertRaisesRegex(ValueError, 'source hash mismatch'):
            module.prepare(self.freeze, self.root / 'private')
        result = json.loads((self.root / 'private/workspaces.json').read_text())
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(len(result['domains']), 3)
        self.assertTrue(all(d['status'] == 'not_started' for d in result['domains']))
        with self.assertRaisesRegex(ValueError, 'already exists'):
            module.prepare(self.freeze, self.root / 'private')


if __name__ == '__main__':
    unittest.main()

```