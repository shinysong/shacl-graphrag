"""Real private service/SQLite setup checks, no models or frozen QA scoring."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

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
        generator_spec = importlib.util.spec_from_file_location('authored_source_generator',
            ROOT / 'examples/factory_lab/extensions/domain-packs/generate.py')
        generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator)
        sources = []
        for domain in ('commerce-small', 'manufacturing-small', 'organization-small'):
            pack = ROOT / 'examples/factory_lab/extensions/domain-packs' / domain
            target = self.freeze / 'sources' / domain
            target.mkdir(parents=True)
            if domain == 'commerce-small':
                shutil.copyfile(pack / 'source.seed.sqlite', target / 'source.sqlite')
            else:
                with sqlite3.connect(target / 'source.sqlite') as con:
                    generator.BUILDERS[domain](con)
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


if __name__ == '__main__':
    unittest.main()
