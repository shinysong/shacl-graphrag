# Source-only public reproduction bundle
Review exporter and tests, no public push/deploy/API/DBserver. Operator inspected exact frozen authoredsources3domains740rows10TXTpolicies (repositoryApache2 synthetic fixtures), compared existing public deterministic builders; no suspiciousprivatepaths/keyshapes/cloudIDs inexactsourcecells/documents. This inspection is not a universalprivacyguarantee and exporter explicitlynotaprivacyscanner. Freeze/source manifests includeprivateIDs/paths andposthocfilepointer; copyONLYwhitelistedmetadata/sourcebytes/runtimequestions, NEVERopen/copyrubric/results/ledgers/credentials. Original18questions/36slots/consumeddevelopment, notfreshcohort. Existingprepare+load_schedule integrationverifiedbytests. Files malformed/changed/symlinked reject; partialfailedoutputretained/nooverwrite. Source hash/rowcounts/FK/docs checkedviaexisting source_context (bodyomittedunverifiedexceptintegrationtests). checked() symlinkpath helperbodyomitted. No question-specificanswerrepair ornewruntimefacts.
After gates actualexportonceintoNEWignoredoutput; inspectexpectedfileinventory/allcopiedhashes/questionsverbatim/originalbytesunchanged; then copyONLYsourcebundleintotracked examples/factory_lab/native-comparison-20261125 (notpublication). Existing publicguideupdate willdistinguishreproducibleinputs/36preparationslots fromprivateapprovedworkspace/catalog/ledger and UNEXECUTED paidcomparison. Separate evaluationrubric remainsprivateunopened. Noactualmodels/SQLbusinessanswers/SHACLbenefit claim.

## Exporter SHA256 d643ce3a1aa26fe957c9125e12a9a790667ae5dc1170825e27e2518e432dbd9b
```python
"""Export only the operator-reviewed synthetic source/question bundle.

This is not a privacy scanner or an approval to publish arbitrary databases.
Never read/copy the separate posthoc rubric, results, credentials or ledgers.
An unsuccessful attempt retains its output and cannot be overwritten.
"""
from copy import deepcopy
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.native_comparison_campaign import checked
from scripts.prepare_native_comparison import ARMS, KINDS, name, sha, source_context

ORIGIN = 'Authored synthetic consumed development; not fresh held-out or real domain transfer.'


def read(path, maximum):
    path = checked(path)
    if not path.is_file() or path.stat().st_size > maximum:
        raise ValueError('Missing or oversized frozen input')
    return path.read_bytes()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def export(freeze, output):
    freeze, output = checked(freeze), checked(output)
    if output.exists():
        raise ValueError('Output exists; preserve prior attempt')
    if output.is_relative_to(freeze) or freeze.is_relative_to(output):
        raise ValueError('Keep export separate from frozen inputs')
    manifest_raw = read(freeze / 'manifest.json', 100_000)
    manifest = json.loads(manifest_raw)
    questions_raw = read(freeze / 'runtime-questions.json', 100_000)
    questions = json.loads(questions_raw)
    sources_raw = read(freeze / 'sources/manifest.json', 100_000)
    sources = json.loads(sources_raw)['datasets']
    if (sha(questions_raw) != manifest['files']['runtime-questions.json'] or
            manifest['questions'] != 18 or manifest['planned_episodes'] != 36 or
            manifest['arms'] != list(ARMS) or manifest['repeats'] != 1 or
            len(questions) != 18 or len(sources) != 3):
        raise ValueError('Expected the frozen 18-question/36-slot input scope')
    domains = [name(s['domain']) for s in sources]
    if set(domains) != {'commerce-small', 'manufacturing-small', 'organization-small'}:
        raise ValueError('Unexpected or duplicate domain')
    seen, kinds = set(), {d: [] for d in domains}
    for q in questions:
        if (set(q) != {'id', 'domain', 'kind', 'question'} or
                q['domain'] not in kinds or q['kind'] not in KINDS or
                not isinstance(q['question'], str) or not 1 <= len(q['question']) <= 6000):
            raise ValueError('Invalid frozen question')
        ident = name(q['id'])
        if ident in seen:
            raise ValueError('Duplicate question')
        seen.add(ident)
        kinds[q['domain']].append(q['kind'])
    if any(len(v) != 6 or set(v) != KINDS for v in kinds.values()):
        raise ValueError('Expected six question kinds per domain')
    output.mkdir(parents=True, mode=0o700)
    status = {'format': 'native-comparison-input-export-1', 'status': 'validating',
              'questions': 18, 'planned_episodes': 36, 'executed_episodes': 0,
              'model_calls': 0, 'rubric_opened': False, 'domains': []}
    save(output / 'export-status.json', status)
    try:
        public_sources, files = [], {'runtime-questions.json': sha(questions_raw)}
        for source in sources:
            domain = source['domain']
            if 'authored synthetic' not in source['origin'].lower():
                raise ValueError('Only declared authored synthetic sources supported')
            folder = checked(freeze / 'sources' / domain)
            docs = source['documents']
            if len(docs) > 10 or len({d['name'] for d in docs}) != len(docs):
                raise ValueError('Invalid document inventory')
            paths = {'source.sqlite': read(folder / 'source.sqlite', 16 * 1024 * 1024)}
            for doc in docs:
                filename = name(doc['name'])
                if not filename.endswith('.txt') or filename == 'source.sqlite':
                    raise ValueError('Only reviewed TXT policy documents supported')
                paths[filename] = read(folder / filename, 100_000)
            # Existing verifier checks exact bytes, schema, full counts/FKs and docs.
            context = source_context(folder, source)
            if sum(t['rows'] for t in context['tables']) != source['total_rows']:
                raise ValueError('Source row total differs')
            target = output / 'sources' / domain
            target.mkdir(parents=True, mode=0o700)
            for filename, raw in paths.items():
                dest = target / filename
                dest.write_bytes(raw)
                if sha(read(dest, 16 * 1024 * 1024)) != sha(raw):
                    raise ValueError('Exported file differs')
                # Recheck the inputs after reading/validating; never rewrite them.
                if sha(read(folder / filename, 16 * 1024 * 1024)) != sha(raw):
                    raise ValueError('Source changed during export')
                files['sources/' + domain + '/' + filename] = sha(raw)
            public_sources.append({'domain': domain, 'origin': ORIGIN,
                'source_sha256': source['source_sha256'], 'source_bytes': len(paths['source.sqlite']),
                'tables': deepcopy(source['tables']), 'total_rows': source['total_rows'],
                'foreign_key_violations': source['foreign_key_violations'],
                'documents': [{k: d[k] for k in ('name', 'sha256', 'bytes')} for d in docs]})
            status['domains'].append({'domain': domain, 'status': 'exported'})
            save(output / 'export-status.json', status)
        (output / 'runtime-questions.json').write_bytes(questions_raw)
        save(output / 'sources/manifest.json', {'scope': ORIGIN, 'datasets': public_sources})
        files['sources/manifest.json'] = sha((output / 'sources/manifest.json').read_bytes())
        save(output / 'manifest.json', {'format': 'native-comparison-public-inputs-1',
            'status': 'source_inputs_only', 'source_origin': ORIGIN,
            'license': 'Apache-2.0; repository-authored synthetic fixtures',
            'questions': 18, 'domains': 3, 'questions_per_kind_per_domain': 1,
            'arms': list(ARMS), 'repeats': 1, 'planned_episodes': 36,
            'paid_authorization': 'None. This bundle does not authorize calls or grant source access.',
            'runtime_boundary': 'Question and same source/schema/policy context only; no scoring rubric or answers.',
            'files': files,
            'lineage': {'frozen_manifest_sha256': sha(manifest_raw),
                        'frozen_sources_manifest_sha256': sha(sources_raw),
                        'questions_copied_verbatim': True}})
        status['status'] = 'exported'
    except BaseException as exc:
        status.update(status='failed', error_class=type(exc).__name__)
        raise
    finally:
        save(output / 'export-status.json', status)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.freeze, args.output)))


if __name__ == '__main__':
    main()

```
## Complete authored tests
```python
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

```
