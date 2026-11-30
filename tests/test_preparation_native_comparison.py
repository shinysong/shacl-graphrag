import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('prepare_native_comparison', Path(__file__).resolve().parents[1] / 'scripts/prepare_native_comparison.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ComparisonPreparation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.freeze = self.root / 'freeze'
        self.freeze.mkdir()
        sources, questions = [], []
        for i in range(3):
            domain = f'domain-{i}'
            folder = self.freeze / 'sources' / domain
            folder.mkdir(parents=True)
            database = folder / 'source.sqlite'
            with sqlite3.connect(database) as con:
                con.execute('CREATE TABLE records(id INTEGER PRIMARY KEY, value INTEGER)')
                con.executemany('INSERT INTO records VALUES(?,?)', [(1, 0), (2, 7)])
            text = b'Policy: owner review required.'
            (folder / 'policy.txt').write_bytes(text)
            sources.append({'domain': domain, 'source_sha256': hashlib.sha256(database.read_bytes()).hexdigest(),
                'origin': 'authored development', 'tables': {'records': 2}, 'foreign_key_violations': 0,
                'documents': [{'name': 'policy.txt', 'bytes': len(text), 'sha256': hashlib.sha256(text).hexdigest()}]})
            for kind in sorted(module.KINDS):
                questions.append({'id': f'{domain}-{kind}', 'domain': domain, 'kind': kind, 'question': 'Describe the recorded source.'})
        (self.freeze / 'sources/manifest.json').write_text(json.dumps({'datasets': sources}))
        data = json.dumps(questions).encode()
        (self.freeze / 'runtime-questions.json').write_bytes(data)
        (self.freeze / 'manifest.json').write_text(json.dumps({'arms': module.ARMS, 'repeats': 1,
            'files': {'runtime-questions.json': module.sha(data)}}))
        # Not JSON: a rubric read would fail. This never belongs in runtime.
        (self.freeze / 'posthoc-rubric.json').write_text('SECRET_EXPECTED_ANSWER_CANARY')

    def test_shared_packets_all_slots_no_gold_no_execution(self):
        out = self.root / 'out'
        result = module.prepare(self.freeze, out)
        self.assertEqual(result['planned_episodes'], 36)
        self.assertEqual(result['source_rows_checked'], 6)
        self.assertEqual(result['executed_episodes'], 0)
        self.assertFalse(result['ready_for_paid_execution'])
        for first, second in zip(result['episodes'][::2], result['episodes'][1::2]):
            self.assertEqual(first['runtime_packet'], second['runtime_packet'])
            self.assertEqual(first['runtime_packet_sha256'], second['runtime_packet_sha256'])
            raw = (out / first['runtime_packet']).read_bytes()
            self.assertNotIn(b'CANARY', raw)
            self.assertNotIn('kind', json.loads(raw))
            self.assertIn('owner review required', raw.decode())
            self.assertEqual(first['status'], 'unexecuted')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            module.prepare(self.freeze, out)

    def test_source_change_rejected_without_output(self):
        with sqlite3.connect(self.freeze / 'sources/domain-0/source.sqlite') as con:
            con.execute('UPDATE records SET value=999 WHERE id=2')
        with self.assertRaisesRegex(ValueError, 'Source hash mismatch'):
            module.prepare(self.freeze, self.root / 'out')
        self.assertFalse((self.root / 'out').exists())

    def test_changed_policy_rejected(self):
        (self.freeze / 'sources/domain-1/policy.txt').write_text('different policy')
        with self.assertRaisesRegex(ValueError, 'policy document mismatch'):
            module.prepare(self.freeze, self.root / 'out')

    def test_changed_question_rejected(self):
        with (self.freeze / 'runtime-questions.json').open('a') as f:
            f.write(' ')
        with self.assertRaisesRegex(ValueError, 'question hash mismatch'):
            module.prepare(self.freeze, self.root / 'out')


if __name__ == '__main__':
    unittest.main()
