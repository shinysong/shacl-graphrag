"""Authored source-only fixture; no model, server or evaluation truth."""
import json
from pathlib import Path
import sqlite3

import pytest

from scripts import export_native_comparison_inputs as bundle
from scripts.prepare_native_comparison import prepare
from scripts.run_native_comparison import load_schedule


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


@pytest.fixture
def frozen(tmp_path):
    root = tmp_path / 'freeze'
    datasets, questions = [], []
    for domain in ('commerce-small', 'manufacturing-small', 'organization-small'):
        folder = root / 'sources' / domain
        folder.mkdir(parents=True)
        database = folder / 'source.sqlite'
        with sqlite3.connect(database) as con:
            con.execute('CREATE TABLE records(id INTEGER PRIMARY KEY, title TEXT)')
            con.execute("INSERT INTO records VALUES(1,'Authored public fixture')")
        policy = b'An authored source policy, not an expected answer.'
        (folder / 'policy.txt').write_bytes(policy)
        datasets.append({'domain': domain, 'origin': 'authored synthetic consumed development',
            'source_sha256': bundle.sha(database.read_bytes()), 'source_bytes': database.stat().st_size,
            'tables': {'records': 1}, 'total_rows': 1, 'foreign_key_violations': 0,
            'documents': [{'name': 'policy.txt', 'bytes': len(policy), 'sha256': bundle.sha(policy)}],
            'source_original': '/private/original.sqlite', 'capture_lineage': {'source_id': 'PRIVATE-DO-NOT-COPY'}})
        for kind in sorted(bundle.KINDS):
            questions.append({'id': domain + '-' + kind, 'domain': domain,
                              'kind': kind, 'question': 'Describe these authored records.'})
    put(root / 'sources/manifest.json', {'datasets': datasets, 'private_path': '/private'})
    put(root / 'runtime-questions.json', questions)
    # A poison rubric is deliberately present but must never be opened.
    (root / 'posthoc-rubric.json').write_bytes(b'\xffDO NOT READ')
    put(root / 'manifest.json', {'questions': 18, 'planned_episodes': 36,
        'arms': list(bundle.ARMS), 'repeats': 1,
        'files': {'runtime-questions.json': bundle.sha((root / 'runtime-questions.json').read_bytes()),
                  'posthoc-rubric.json': 'not-needed-by-export'}})
    return root, tmp_path / 'public'


def test_export_verbatim_allowlist_and_real_prepare_compatibility(frozen, monkeypatch, tmp_path):
    root, output = frozen
    before = {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
    original = Path.open
    def guarded(path, *args, **kwargs):
        if path.name == 'posthoc-rubric.json':
            raise AssertionError('Rubric must not be read')
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'open', guarded)
    result = bundle.export(root, output)
    assert result['status'] == 'exported' and result['executed_episodes'] == 0
    assert result['rubric_opened'] is False and result['model_calls'] == 0
    assert (output / 'runtime-questions.json').read_bytes() == before[root / 'runtime-questions.json']
    for path in output.rglob('*.json'):
        text = path.read_text()
        assert '/private' not in text and 'PRIVATE-DO-NOT-COPY' not in text
        assert 'posthoc-rubric' not in text
    expected = {'export-status.json', 'manifest.json', 'runtime-questions.json', 'sources/manifest.json'}
    for domain in ('commerce-small', 'manufacturing-small', 'organization-small'):
        expected.update({'sources/' + domain + '/source.sqlite', 'sources/' + domain + '/policy.txt'})
        assert (output / 'sources' / domain / 'source.sqlite').read_bytes() == before[root / 'sources' / domain / 'source.sqlite']
    assert {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()} == expected
    for p, data in before.items():
        if p.name != 'posthoc-rubric.json':
            assert p.read_bytes() == data
    # Exercise genuine existing preparation/scheduling against exported format.
    prepared = tmp_path / 'prepared'
    assert prepare(output, prepared)['planned_episodes'] == 36
    schedule = load_schedule(prepared)
    assert len(schedule['schedule']) == 36
    with pytest.raises(ValueError, match='Output exists'):
        bundle.export(root, output)


@pytest.mark.parametrize('change', ['source', 'document', 'symlink', 'row_count', 'origin'])
def test_failed_validation_retains_partial_denominator(frozen, change):
    root, output = frozen
    source = root / 'sources/commerce-small'
    if change == 'source':
        (source / 'source.sqlite').write_bytes(b'broken')
    elif change == 'document':
        (source / 'policy.txt').write_text('changed')
    elif change == 'symlink':
        path = source / 'policy.txt'; path.unlink(); path.symlink_to(root / 'runtime-questions.json')
    else:
        manifest = json.loads((root / 'sources/manifest.json').read_text())
        if change == 'row_count': manifest['datasets'][0]['total_rows'] = 99
        else: manifest['datasets'][0]['origin'] = 'production data'
        put(root / 'sources/manifest.json', manifest)
    with pytest.raises(ValueError):
        bundle.export(root, output)
    saved = json.loads((output / 'export-status.json').read_text())
    assert saved['status'] == 'failed' and saved['planned_episodes'] == 36
    assert saved['executed_episodes'] == 0 and saved['rubric_opened'] is False
    with pytest.raises(ValueError, match='Output exists'):
        bundle.export(root, output)


def test_reject_output_inside_input_and_bad_questions(frozen):
    root, output = frozen
    with pytest.raises(ValueError, match='separate'):
        bundle.export(root, root / 'new-output')
    questions = json.loads((root / 'runtime-questions.json').read_text())
    questions[0]['expected_answer'] = 'Never runtime'
    put(root / 'runtime-questions.json', questions)
    manifest = json.loads((root / 'manifest.json').read_text())
    manifest['files']['runtime-questions.json'] = bundle.sha((root / 'runtime-questions.json').read_bytes())
    put(root / 'manifest.json', manifest)
    with pytest.raises(ValueError, match='Invalid frozen question'):
        bundle.export(root, output)
    assert not output.exists()
