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
