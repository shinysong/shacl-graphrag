# Shared offline comparison inputs
Review only own packet; no source edits/otherreviews/secrets/gold/provider calls. Current actual native QA11rowshop successful including approved-overlayaggregate6/79; actual rules review RDFS-onlyrowclassification; not businessSHACL efficacy. Frozen comparison still18questions3domains x2arms36episodesUNEXECUTED. Prior native/fixed API workers exist but no common private comparison runner, no public grants for these domains. This change prepares common source/context packets and every unexecuted slot. Does not connect/run arms.
Exact authored frozen source hashes,rowcounts,FKs,policyhashes and frozen runtimequestion hash checked. Never opens posthoc rubric; manifest includes its hash only, not content. Readonly immutableSQLite for counts/schema/3samples. Same packet reference/hash forbotharms, questionkind only bookkeeping. Both runners MUST later actually receive and trace equal policycontext. Native supportsSQLgeneration/fixedtool limits remain experimental difference, not equal capabilities. Temp upstreamdefault vsfixed0 remains uncontrolled until executiondesign. Existing livegatewayexclusive; no secondowner or paidlaunch. Source manifest is trusted authored freeze input, not hostile userupload. Only imports stdlib. New output nooverwrite; no rollback if filesystemwritesfail, preservefailurepartials. No time/cost/accuracy/performance claims. Unit tests verify goldcanary absent, identicalarms36slots, allunexecuted, source/policy/question tamper rejection and nooverwrite. Registered checks data-preparation-tests and research-ops-tests. After gate run real frozen sourcepreparation once. No paidexperiment readiness claim.

## scripts/prepare_native_comparison.py
```python
"""Prepare shared source context and all comparison slots without model calls.

This command never opens the posthoc rubric, grants live access, imports a native
catalog or executes either question engine. Its output is preparation, not QA.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3


ARMS = ('fixed-existing', 'auto-ontology-native')
KINDS = {'overview', 'filter', 'relationship', 'aggregate', 'applicability', 'unanswerable'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def read_json(path):
    return json.loads(path.read_bytes())


def name(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,149}', value):
        raise ValueError('Invalid frozen artifact identifier')
    return value


def quoted(value):
    return '"' + value.replace('"', '""') + '"'


def source_context(folder, frozen):
    database = folder / 'source.sqlite'
    before = sha(database.read_bytes())
    if before != frozen['source_sha256']:
        raise ValueError('Source hash mismatch: ' + folder.name)
    with sqlite3.connect(database.resolve().as_uri() + '?mode=ro&immutable=1', uri=True) as con:
        con.row_factory = sqlite3.Row
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        if set(tables) != set(frozen['tables']):
            raise ValueError('Frozen table inventory mismatch')
        observations = []
        for table in tables:
            count = con.execute('SELECT COUNT(*) FROM ' + quoted(table)).fetchone()[0]
            if count != frozen['tables'][table]:
                raise ValueError('Frozen row count mismatch')
            columns = [dict(r) for r in con.execute('PRAGMA table_info(' + quoted(table) + ')')]
            primary = sorted((r for r in columns if r['pk']), key=lambda r: r['pk'])
            order = ' ORDER BY ' + ','.join(quoted(r['name']) for r in primary) if primary else ''
            samples = [dict(r) for r in con.execute('SELECT * FROM ' + quoted(table) + order + ' LIMIT 3')]
            observations.append({'table': table, 'rows': count, 'columns': columns,
                'foreign_keys': [dict(r) for r in con.execute('PRAGMA foreign_key_list(' + quoted(table) + ')')],
                'samples': samples, 'sample_scope': 'at most 3 rows; primary-key order where available, otherwise SQLite scan order'})
        violations = list(con.execute('PRAGMA foreign_key_check'))
        if len(violations) != frozen['foreign_key_violations'] or violations:
            raise ValueError('Foreign key integrity mismatch')
    documents = []
    for doc in frozen['documents']:
        data = (folder / name(doc['name'])).read_bytes()
        if len(data) != doc['bytes'] or sha(data) != doc['sha256']:
            raise ValueError('Frozen policy document mismatch')
        documents.append({'name': doc['name'], 'sha256': sha(data), 'text': data.decode('utf-8')})
    if sha(database.read_bytes()) != before:
        raise ValueError('Source changed during preparation')
    return {'domain': folder.name, 'source_sha256': before, 'source_file': str(database.resolve()),
        'origin': frozen['origin'], 'tables': observations, 'documents': documents,
        'scope': 'Same full snapshot available to both arms; samples and document text are shared context, not query evidence or execution approval.'}


def prepare(freeze, output):
    freeze, output = Path(freeze), Path(output)
    if output.exists():
        raise ValueError('Output already exists; preserve prior preparation')
    manifest = read_json(freeze / 'manifest.json')
    raw = (freeze / 'runtime-questions.json').read_bytes()
    if sha(raw) != manifest['files']['runtime-questions.json']:
        raise ValueError('Frozen question hash mismatch')
    questions = json.loads(raw)
    sources = read_json(freeze / 'sources/manifest.json')['datasets']
    if len(sources) != 3 or len(questions) != 18 or tuple(manifest['arms']) != ARMS or manifest['repeats'] != 1:
        raise ValueError('Expected predeclared three-domain 36-episode scope')
    domains = [name(s['domain']) for s in sources]
    if len(set(domains)) != 3:
        raise ValueError('Duplicate source domain')
    seen, groups = set(), {d: [] for d in domains}
    for q in questions:
        if set(q) != {'id', 'domain', 'kind', 'question'} or q['domain'] not in groups or q['kind'] not in KINDS:
            raise ValueError('Invalid runtime question fields')
        ident = name(q['id'])
        if ident in seen or not isinstance(q['question'], str) or not 1 <= len(q['question']) <= 6000:
            raise ValueError('Duplicate or invalid question')
        seen.add(ident)
        groups[q['domain']].append(q['kind'])
    if any(len(k) != 6 or set(k) != KINDS for k in groups.values()):
        raise ValueError('Missing or duplicate question kind')
    contexts = {s['domain']: source_context(freeze / 'sources' / s['domain'], s) for s in sources}
    packets, slots = {}, []
    for q in questions:
        # Kind is evaluation bookkeeping, never included in the model packet.
        packet = {'question': q['question'], 'shared_source_context': contexts[q['domain']]}
        data = encoded(packet)
        packets[q['id'] + '.json'] = data
        for arm in ARMS:
            slots.append({'episode_id': q['id'] + '--' + arm, 'question_id': q['id'],
                'domain': q['domain'], 'kind': q['kind'], 'arm': arm,
                'runtime_packet': 'packets/' + q['id'] + '.json', 'runtime_packet_sha256': sha(data),
                'status': 'unexecuted', 'attempts': [], 'answer': None})
    output.mkdir(parents=True)
    (output / 'packets').mkdir()
    for filename, data in packets.items():
        (output / 'packets' / filename).write_bytes(data)
    report = {'format': 'native-comparison-preparation-1', 'episodes': slots,
        'runtime_questions_sha256': sha(raw), 'shared_contexts_sha256': sha(encoded(contexts)),
        'new_model_calls': 0, 'executed_episodes': 0, 'planned_episodes': len(slots),
        'source_rows_checked': sum(sum(s['tables'].values()) for s in sources),
        'rubric_opened': False, 'ready_for_paid_execution': False,
        'remaining_gates': ['independent experiment review', 'aligned meaning and tool permissions',
            'same model and controlled temperature policy', 'separate private catalog and exclusive gateway ownership',
            'bounded attempt/cost/time authorization and nonrefunded ledger', 'actual arm execution and separate posthoc scoring'],
        'limitations': ['Consumed authored development, not held-out transfer.',
            'Identical available source context does not equal identical tools or correct interpretation.',
            'Prepared packets must be actually delivered and traced by both arm runners; not yet connected.',
            'No automatic fallback, source repair, live grant, model call or effect measurement.']}
    (output / 'preparation.json').write_bytes(encoded(report))
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('freeze', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    result = prepare(args.freeze, args.output)
    print(json.dumps({k: result[k] for k in ('planned_episodes', 'executed_episodes', 'source_rows_checked', 'ready_for_paid_execution')}))

```
## tests/test_preparation_native_comparison.py
```python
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

```