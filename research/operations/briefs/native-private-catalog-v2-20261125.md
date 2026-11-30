# Three private actual catalog-only ingestions
Independent review own packet/output only; no source edits, other reviews, gold, secrets or service execution. Review the complete proposed operator below. Goal is actual official metadata ingestion/export for same three already registered comparison sources. NOT semantic generation/indexing, LLM answers, approval or efficacy. 36 QA episodes remain unexecuted. Public shop and its PG at55438 must stay untouched. New owned temporary PG at55439/name factory-comparison-catalog-20261125, cached pinned image pull=never,256MiB/1CPU, private bind-data retained. No paid budget/gateway/credentials inherited by worker; child_environment catalog points model endpoints at loopback1. Official Alembic migration60s, readiness30s, each invocation90s; no automatic retry. Input reports/sources source-only, no question/rubric open. Verify full registered hash before/after; all receipts/failures/later-not-started retained. Finally cleanup by exact owned containerID+random label only; persistent private data for future explicit restoration. No app/server restart, public grants, AWS/cloud/download/push. Local software regression checks do not start this resource: auto-ontology-question-tests and research-ops-tests. Operator launches once only after both READY+synthesis/checks. Fresh out.mkdir refuses reuse; ownership/logs/cleanup retained.

Potential boundaries: clean Docker daemon/local image/port availability are inspected, not performance guarantees. Container binds retained data, no anonymous volume deletion required. Operator killed uncatchably may need manual cleanup using ownership receipt; no background schedule installed. Errors can retain private files containing source data and catalog credentials; private artifacts not for publication.

Revision v2: initial independent implementation reviewer blocked cleanup because logging/stop failure could skip removal. Original unexecuted script and reviews retained. New cleanup_owned first verifies exact ID ownership, independently tries logs/stop/rm-force, then observes exact ID remains; errors retained. run saves captured stdout/stderr on command failure or timeout including migrations. Private mocked tests passed3: log timeout plus stop failure still removes/verifies, mismatched ownership never mutates, timeout partial output preserved. No actual services yet. Full imported bridge guarantees are not independently reviewed in this abbreviated packet; registered regression checks plus coordinator inspection required. Existing child_environment constructs clean env with PG loopback/model aliases all127.0.0.1:1 for catalog, worker socket audit limits Python connects to PG only. Existing catalog branch invokes official ingest_databases(embed=False), metadata_only=True and export_model scoped to IDs. These observations are not paid QA or OS-level network sandbox claims.

Script SHA256: 277419ab6ff1ee92b04897b3abfe071a50b40f5030a24c213c490ab94621770b

```python
"""One owned, private, catalog-only three-source execution. No model gateway."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from apps.factory_lab.auto_ontology_bridge import BridgeLimits, child_environment, invoke
from apps.factory_lab.workspace_database import SQLiteSources

BASE = Path(__file__).resolve().parent
INPUT = ROOT / '_workspace/auto-ontology-question-backend-20261125/private-comparison-workspaces-v1'
UPSTREAM = ROOT / '_workspace/extensions-20261119/upstream/auto-ontology'
PYTHON = ROOT / '_workspace/extensions-20261119/auto-venv/bin/python'
IMAGE = 'pgvector/pgvector@sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd'
NAME = 'factory-comparison-catalog-20261125'
PORT = 55439

def save(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temp.replace(path)

LOG_ROOT = None
COMMAND_NUMBER = 0

def run(argv, timeout=30, **kw):
    global COMMAND_NUMBER
    COMMAND_NUMBER += 1
    prefix = LOG_ROOT / ('command-%03d' % COMMAND_NUMBER) if LOG_ROOT else None
    try:
        result = subprocess.run(argv, timeout=timeout, capture_output=True, check=True, **kw)
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
        if prefix:
            prefix.with_suffix('.stdout').write_bytes(exc.stdout or b'')
            prefix.with_suffix('.stderr').write_bytes(exc.stderr or b'')
            save(prefix.with_suffix('.json'), {'argv': argv, 'error_class': type(exc).__name__, 'timeout': timeout})
        raise
    if prefix:
        prefix.with_suffix('.stdout').write_bytes(result.stdout)
        prefix.with_suffix('.stderr').write_bytes(result.stderr)
        save(prefix.with_suffix('.json'), {'argv': argv, 'returncode': result.returncode})
    return result

def cleanup_owned(cid, label, out):
    cleanup = {'container_id': cid, 'retained_bind_data': str(out / 'data'),
               'state': 'no_container_created', 'errors': []}
    if not cid:
        return cleanup
    try:
        owner = run(['docker', 'inspect', '--format', '{{index .Config.Labels "factory.private-catalog-owner"}}', cid]).stdout.decode().strip()
        assert owner == label, 'Ownership mismatch'
    except BaseException as exc:
        cleanup.update(state='ownership_unverified_no_mutation')
        cleanup['errors'].append({'phase': 'ownership', 'error_class': type(exc).__name__})
        return cleanup
    # Each action is independent: diagnostic failure must never skip stop/remove.
    for phase, argv, timeout in (
            ('logs', ['docker', 'logs', cid], 15),
            ('stop', ['docker', 'stop', '--time', '10', cid], 20),
            ('remove', ['docker', 'rm', '--force', cid], 20)):
        try:
            result = run(argv, timeout=timeout)
            if phase == 'logs':
                (out / 'postgres.log').write_bytes(result.stdout + result.stderr)
        except BaseException as exc:
            cleanup['errors'].append({'phase': phase, 'error_class': type(exc).__name__})
    try:
        remains = run(['docker', 'ps', '-aq', '--no-trunc', '--filter', 'id=' + cid]).stdout.strip()
        cleanup['state'] = 'owned_container_remains' if remains else 'owned_container_removed_bind_data_retained'
    except BaseException as exc:
        cleanup['state'] = 'removal_unverified'
        cleanup['errors'].append({'phase': 'verify_removed', 'error_class': type(exc).__name__})
    return cleanup

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--review-job', required=True)
    args = parser.parse_args()
    state = json.loads((ROOT / '_workspace/research-ops-codex' / args.review_job / 'state.json').read_text())
    for role in ('methods', 'implementation', 'synthesis'):
        assert state['steps'][role]['result']['decision'] == 'ready'
    for check in ('auto-ontology-question-tests', 'research-ops-tests'):
        assert state['steps']['check-' + check]['result']['exit_code'] == 0
    # Also bind execution to the exact reviewed script bytes.
    packet = json.loads((ROOT / '_workspace/research-ops-codex' / args.review_job / 'packet.json').read_text())
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() in json.dumps(packet)
    os.umask(0o077)
    out = BASE / 'actual-v1'
    out.mkdir(mode=0o700)  # never overwrite an earlier attempt
    global LOG_ROOT
    LOG_ROOT = out
    source_report = json.loads((INPUT / 'workspaces.json').read_text())
    report = {'status': 'preparing', 'phase': 'preflight', 'review_job': args.review_job,
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'input_report_sha256': hashlib.sha256((INPUT / 'workspaces.json').read_bytes()).hexdigest(),
        'model_calls': 0, 'comparison_episodes_executed': 0,
        'domains': [{'domain': s['domain'], 'source': s['source'], 'status': 'not_started'} for s in source_report['domains']],
        'limits': {'invocation_seconds': 90, 'pg_memory_bytes': 268435456, 'pg_cpus': 1},
        'limitations': ['Catalog metadata only: no semantic generation, embeddings, native QA reference or answer comparison.',
                       'Input documents and question rubrics are not read by this operator.']}
    save(out / 'result.json', report)
    cid = None
    label = secrets.token_hex(16)
    try:
        assert len(report['domains']) == 3
        assert {s['domain'] for s in report['domains']} == {'commerce-small', 'manufacturing-small', 'organization-small'}
        registry = SQLiteSources(INPUT / 'registry')
        for item in report['domains']:
            record = registry._record(item['source']['source_id'])
            assert hashlib.sha256(registry._data(record)).hexdigest() == item['source']['snapshot_sha256']
        existing = run(['docker', 'ps', '-aq', '--filter', 'name=^/' + NAME + '$']).stdout.strip()
        assert not existing, 'Name already exists; no ownership assumed'
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', PORT))
        run(['docker', 'image', 'inspect', IMAGE])  # cached image only
        postgres = {'host': '127.0.0.1', 'port': PORT, 'user': 'factory_catalog',
                    'database': 'factory_catalog', 'password': secrets.token_hex(24)}
        config = {'postgres': postgres}
        save(out / 'catalog-operator.json', config)
        (out / 'postgres.env').write_text('POSTGRES_USER=factory_catalog\nPOSTGRES_DB=factory_catalog\nPOSTGRES_PASSWORD=' + postgres['password'] + '\n')
        data = out / 'data'
        data.mkdir(mode=0o700)
        report['phase'] = 'container_create'
        save(out / 'result.json', report)
        # If docker reports a creation timeout, inspect this unique label in finally;
        # never repeat the creation command or take a different service's name.
        try:
            cid = run(['docker', 'run', '-d', '--pull=never', '--name', NAME,
                '--label', 'factory.private-catalog-owner=' + label,
                '--publish', f'127.0.0.1:{PORT}:5432', '--memory', '256m', '--cpus', '1',
                '--env-file', str(out / 'postgres.env'), '--mount', f'type=bind,src={data},dst=/var/lib/postgresql/data', IMAGE]).stdout.decode().strip()
        finally:
            found = run(['docker', 'ps', '-aq', '--filter', 'label=factory.private-catalog-owner=' + label]).stdout.decode().strip()
            if found:
                assert '\n' not in found
                cid = found
                save(out / 'ownership.json', {'container_id': cid, 'name': NAME, 'label': label, 'image': IMAGE, 'port': PORT})
        assert cid
        report['phase'] = 'readiness'
        save(out / 'result.json', report)
        until = time.monotonic() + 30
        while True:
            ready = subprocess.run(['docker', 'exec', cid, 'pg_isready', '-U', 'factory_catalog', '-d', 'factory_catalog'], capture_output=True, timeout=5)
            if ready.returncode == 0:
                break
            if time.monotonic() >= until:
                raise TimeoutError('Owned PostgreSQL readiness deadline')
            time.sleep(0.25)
        report['phase'] = 'extensions_and_migrations'
        save(out / 'result.json', report)
        created = run(['docker', 'exec', cid, 'psql', '-U', 'factory_catalog', '-d', 'factory_catalog', '-v', 'ON_ERROR_STOP=1',
            '-c', 'CREATE EXTENSION IF NOT EXISTS vector; CREATE EXTENSION IF NOT EXISTS pg_trgm;'])
        (out / 'extensions.log').write_bytes(created.stdout + created.stderr)
        env = child_environment(config, 'catalog')
        migration = run([str(PYTHON), '-m', 'alembic', 'upgrade', 'head'], cwd=UPSTREAM, env=env, timeout=60)
        (out / 'migration.log').write_bytes(migration.stdout + migration.stderr)
        migration.check_returncode()
        for item in report['domains']:
            item['status'] = 'running'
            report['phase'] = 'official_catalog:' + item['domain']
            save(out / 'result.json', report)
            receipt = invoke(registry, item['source']['source_id'], output_root=out / item['domain'],
                upstream_root=UPSTREAM, python_executable=PYTHON, operator_config=config,
                mode='catalog', limits=BridgeLimits(timeout_seconds=90))
            save(out / (item['domain'] + '-receipt.json'), receipt)
            item.update(status=receipt['status'], receipt=receipt)
            save(out / 'result.json', report)
            if receipt['status'] != 'returned_requires_review':
                raise RuntimeError('Official catalog returned failure; later sources remain not_started')
            record = registry._record(item['source']['source_id'])
            assert hashlib.sha256(registry._data(record)).hexdigest() == item['source']['snapshot_sha256']
            item['source_unchanged'] = True
            save(out / 'result.json', report)
        report.update(status='catalog_returned', phase='completed')
    except BaseException as exc:
        report.update(status='failed', error_class=type(exc).__name__)
        for item in report['domains']:
            if item['status'] == 'running':
                item['status'] = 'failed'
        raise
    finally:
        cleanup = cleanup_owned(cid, label, out)
        if cleanup['state'] not in ('no_container_created', 'owned_container_removed_bind_data_retained'):
            report['status'] = 'cleanup_failed'
        save(out / 'cleanup.json', cleanup)
        save(out / 'result.json', report)
    print(json.dumps({'status': report['status'], 'domains': [s['status'] for s in report['domains']], 'output': str(out)}))
    return 0 if report['status'] == 'catalog_returned' else 1

if __name__ == '__main__':
    raise SystemExit(main())

```
