"""Read-only recount of saved campaign outcomes and annotator labels; no model calls.
Run: uv run --locked python research/publication-20261130/recount.py
"""
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'research/post-answer-review-1/paired-six-model-001'

def read(name):
    return json.loads((BASE / name).read_text())

def recount():
    outputs = read('outputs.json')
    ledger = read('ledger.json')
    annotations = read('independent-annotations.json')
    slots = {o['slot_id']: o for o in outputs}
    if len(slots) != len(outputs):
        raise ValueError('Duplicate output slots')
    groups = defaultdict(dict)
    for o in outputs:
        groups[(o['question_id'], o['model'])][o['phase']] = o
    phases = ('draft', 'self_review', 'report')
    complete = {k: v for k, v in groups.items()
                if set(v) == set(phases) and all(x['state'] == 'completed' for x in v.values())}
    reviewers = {}
    labels = {}
    for role in ('METHODS', 'IMPLEMENTATION'):
        by_slot = {}
        for batch in annotations:
            mapping = {r['anonymous_id']: r['slot_id'] for r in batch['coordinator-mapping.json']}
            for row in batch[role + '-annotations.json']:
                sid = mapping[row['anonymous_id']]
                if sid in by_slot:
                    raise ValueError('Duplicate annotation slot')
                if slots[sid]['state'] != 'completed':
                    raise ValueError('Annotation on incomplete output')
                by_slot[sid] = row
        expected = {s for s, o in slots.items() if o['state'] == 'completed'}
        if set(by_slot) != expected:
            raise ValueError('Annotation coverage differs from completed outputs')
        def matches(sid):
            values = list(by_slot[sid]['subtargets'].values())
            return bool(values) and all(v == 'matches_reference' for v in values)
        reviewers[role] = {
            'outputs': len(by_slot),
            'complete_triples_all_subtargets_match': {
                p: sum(matches(v[p]['slot_id']) for v in complete.values()) for p in phases},
            'all_completed_all_subtargets_match': {
                p: sum(matches(s) for s, o in slots.items() if o['phase'] == p and o['state'] == 'completed') for p in phases},
            'answer_supported_complete_triples': {
                p: dict(Counter(by_slot[v[p]['slot_id']]['answer_supported'] for v in complete.values())) for p in phases}}
        labels[role] = by_slot
    axes = ('subtargets', 'answer_supported', 'unsupported_certainty', 'unnecessary_withholding',
            'citation_support', 'declaration_faithfulness', 'review_pointer')
    disagreements = [s for s in labels['METHODS']
                     if any(labels['METHODS'][s][a] != labels['IMPLEMENTATION'][s][a] for a in axes)]
    attempts = ledger['attempts']
    if len({a['slot_id'] for a in attempts}) != len(attempts):
        raise ValueError('Repeated attempts need explicit handling')
    if {a['slot_id'] for a in attempts} != {s for s,o in slots.items() if o['state'] != 'dependency_not_run'}:
        raise ValueError('Attempts/output coverage mismatch')
    return {
        'method': 'recount of saved slots, ledger and individual native-AI annotations; no new factual adjudication',
        'planned_slots': len(outputs), 'attempts': len(attempts),
        'states': dict(Counter(o['state'] for o in outputs)),
        'by_phase': {p:dict(Counter(o['state'] for o in outputs if o['phase']==p)) for p in phases},
        'complete_triples': len(complete), 'reviewers': reviewers,
        'output_level_disagreements':len(disagreements),
        'reported_usd': str(sum((Decimal(a['reported_usd']) for a in attempts if a.get('reported_usd') is not None), Decimal(0))),
        'inputs_sha256': {str((BASE/n).relative_to(ROOT)):hashlib.sha256((BASE/n).read_bytes()).hexdigest()
                          for n in ('outputs.json','ledger.json','independent-annotations.json')},
        'limits': ['Existing consumed-development cohort and existing AI annotations.',
                   'Target agreement is not whole-answer grounding.',
                   'No new paid calls, truth adjudication, model availability check or human expert evaluation.',
                   'Python-SHACL message parity and request settings are not recomputed by this script.']}

if __name__ == '__main__':
    print(json.dumps(recount(),ensure_ascii=False,indent=2))
