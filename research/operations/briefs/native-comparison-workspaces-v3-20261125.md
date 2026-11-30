# Same v2 source, compact review packet
Ownpacket/output only; no source/otherreviews/secrets/gold/calls/edits. V1BLOCKER earlyfailurelostlineage fixed in v2. Bothv2reviewsREADY butcombinedsynthesispacketexceeded28kcontext; no checks executed, no limitschanged. This v3packet omits testfixture setup and most contextual prose ONLY; identicalsource/tests frozen. Testfixture copies3canonicalexampleSQLite+policyfiles and trustedhashmanifest into tempdir. Existingservice/binder internals omitted/unverified. Actual sourcecode below complete.
Private3authoredfrozendomains740rows; existingcanonicalexampleconfigs+OLDquestionlabels bind4queries/domain. No frozen6newquestions/rubricread/newtools/nativecatalog/provider/publicgrant. Scripted source_only field/query approvals explicitlynotindependenthumanvalidation; human_confirmedTrue is operatorfixtureconfirmation.12olddefaultsanitySQLs NOT36QA. FulltableSQL/allrowslogicaldigest ordinaryJSONcompatibletables, notlargeperformance/index/view/triggerclaim; original/capturedbytehashlineage retained, originalunchanged. V1contextSHAoriginalcannotuseunchangedwithregisteredbytes; derivedcontextfreeze/matchedcontrols/privateowner/paidexperiment stillpending. Nooverwrite/failurepartials retained. Registered data-preparation-tests,source-query-tests,research-ops-tests thenonceactualprivateprepare.

## Script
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
            item.update(status='preparing', phase='source_hash')
            save(output / 'workspaces.json', report)
            folder = output / domain
            folder.mkdir(mode=0o700)
            trace = []
            def initial_step(label, function, request=None):
                item['phase'] = label
                attempt = {'step': label, 'request': request, 'state': 'started'}
                trace.append(attempt)
                save(folder / 'setup-trace.json', trace)
                save(output / 'workspaces.json', report)
                try:
                    result = function()
                    attempt.update(state='returned', result=result)
                    if label == 'register_source':
                        item['source'] = result
                    if label in ('create_database', 'change_fields'):
                        item.update(workspace_id=result['id'], revision=result['revision'], draft_digest=result['digest'])
                    return result
                except BaseException as exc:
                    attempt.update(state='failed', error_class=type(exc).__name__)
                    raise
                finally:
                    save(folder / 'setup-trace.json', trace)
                    save(output / 'workspaces.json', report)
            original = freeze / 'sources' / domain / 'source.sqlite'
            before = sha(original.read_bytes())
            item['frozen_source_sha256'] = before
            if before != frozen_source['source_sha256']:
                raise ValueError('Frozen source hash mismatch')
            source = initial_step('register_source', lambda: registry.register(original, label='Private comparison: ' + domain))
            captured = registry.root / (source['source_id'] + '.sqlite')
            def check_logical():
                logical_before = logical_digest(original)
                item['logical_source_sha256'] = logical_before
                if logical_before != logical_digest(captured):
                    raise ValueError('Registered snapshot changed logical source contents')
                return logical_before
            logical_before = initial_step('logical_source_check', check_logical)
            documents = DocumentSources(folder / 'documents', registry)
            service = WorkspaceService(folder / 'workspace.sqlite', database_registry=registry, source_documents=documents)
            config_path = packs / domain / 'query-config.json'
            question_path = packs / domain / 'runtime-questions.json'
            config = json.loads(config_path.read_text())
            # Existing pack questions label existing tools, never the new frozen evaluation questions.
            authored_questions = json.loads(question_path.read_text())
            create_request = {'action': 'create_database', 'title': domain,
                'source_id': source['source_id'], 'metadata': {}, 'domain': 'generic'}
            row = initial_step('create_database', lambda: service.handle(create_request), create_request)
            change_request = {'action': 'change', 'id': row['id'], 'revision': row['revision'],
                'decisions': [{'entry_id': e['id'], 'status': 'approved', 'target': 'source_only',
                    'note': 'Scripted authored-development approval; semantic correctness unverified.',
                    'interpretation': 'Recorded source column: ' + e['source']['file'] + '.' + e['source']['column']}
                    for e in row['draft']['entries']]}
            row = initial_step('change_fields', lambda: service.handle(change_request), change_request)
            def call(action, **body):
                item['phase'] = action
                save(output / 'workspaces.json', report)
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
            item['phase'] = 'policy_binding'
            save(output / 'workspaces.json', report)
            policy = next(d for d in frozen_source['documents'] if d['name'] == config['policy_document'])
            data = (freeze / 'sources' / domain / policy['name']).read_bytes()
            if sha(data) != policy['sha256'] or len(data) != policy['bytes']:
                raise ValueError('Frozen policy hash mismatch')
            binding = {'source_id': source['source_id'], 'snapshot_sha256': source['snapshot_sha256']}
            doc = initial_step('register_document', lambda: documents.register(freeze / 'sources' / domain / policy['name'], **binding,
                label='Authored development policy; interpretation unverified'))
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
            item.update(status='prepared', phase='completed', workspace_id=row['id'], revision=row['revision'], draft_digest=row['digest'],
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
        if 'item' in locals() and item['status'] == 'preparing':
            item.update(status='failed', error_class=type(exc).__name__)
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
## Exact test methods; fixture/imports omitted as described
```python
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
        self.assertEqual(result['domains'][0]['status'], 'failed')
        self.assertEqual(result['domains'][0]['phase'], 'source_hash')
        self.assertTrue(all(d['status'] == 'not_started' for d in result['domains'][1:]))
        with self.assertRaisesRegex(ValueError, 'already exists'):
            module.prepare(self.freeze, self.root / 'private')

    def test_post_create_failure_keeps_source_workspace_and_initial_trace(self):
        original = module.WorkspaceService.handle
        def fail_change(service, request):
            if request['action'] == 'change':
                raise ValueError('Injected field setup failure')
            return original(service, request)
        with patch.object(module.WorkspaceService, 'handle', fail_change):
            with self.assertRaisesRegex(ValueError, 'Injected field'):
                module.prepare(self.freeze, self.root / 'private')
        result = json.loads((self.root / 'private/workspaces.json').read_text())
        active = result['domains'][0]
        self.assertEqual(active['status'], 'failed')
        self.assertEqual(active['phase'], 'change_fields')
        self.assertTrue(active['source']['source_id'])
        self.assertTrue(active['workspace_id'])
        self.assertEqual(active['revision'], 1)
        self.assertTrue(active['logical_source_sha256'])
        self.assertTrue(all(d['status'] == 'not_started' for d in result['domains'][1:]))
        trace = json.loads((self.root / 'private/commerce-small/setup-trace.json').read_text())
        self.assertEqual([s['step'] for s in trace], ['register_source', 'logical_source_check', 'create_database', 'change_fields'])
        self.assertEqual(trace[-1]['state'], 'failed')
        self.assertEqual(trace[-2]['state'], 'returned')

```
