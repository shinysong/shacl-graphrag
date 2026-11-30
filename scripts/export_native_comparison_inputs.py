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
