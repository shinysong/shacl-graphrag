"""Operator-only supervised native question worker; not a public HTTP endpoint.

Caller owns source access, campaign authorization and the current binding reader.
Meaning certification never grants access here. Partial access scopes are refused
until a separately scoped native catalog can enforce them without leaking context.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
import uuid

from .auto_ontology_bridge import UPSTREAM_COMMIT, _save, _verify_upstream, child_environment
from .auto_ontology_question_result import _binding


WORKER = Path(__file__).with_name('auto_ontology_question_worker.py')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def access_digest(grant):
    return digest(json.dumps(grant, sort_keys=True, separators=(',', ':'),
                             ensure_ascii=False, allow_nan=False).encode())


@dataclass(frozen=True)
class QuestionLimits:
    timeout_seconds: int = 180
    max_source_bytes: int = 16 * 1024 * 1024
    max_output_bytes: int = 16 * 1024 * 1024
    max_tool_calls: int = 8
    max_sql_runs: int = 4

    def validate(self):
        for value, ceiling in zip(asdict(self).values(),
                                  (600, 64 * 1024 * 1024, 32 * 1024 * 1024, 24, 10)):
            if type(value) is not int or not 1 <= value <= ceiling:
                raise ValueError('Question worker limits exceed supported bounds')


def _file(path, maximum):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Missing or indirect native reference file')
    with path.open('rb') as stream:
        value = stream.read(maximum + 1)
    if len(value) > maximum:
        raise ValueError('Native reference exceeds byte limit')
    return value


def _stop(process):
    if process is not None and process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=10)


def invoke_question(registry, source_id, *, reference_invocation, question, binding,
                    access_grant, current_binding, output_root, upstream_root,
                    python_executable, operator_config, cancel=None, limits=None,
                    shared_context=None):
    """One owned child, no retries/fallback; retain partial artifacts on all exits.

    ``current_binding`` is a trusted server callback reading CURRENT source,
    workspace, semantic and access versions, not a callback supplied by a browser.
    A successful semantic-generation or reviewed-import invocation supplies the exact
    native catalog identity/export. A catalog re-export is checked in the child.
    """
    root = Path(output_root).resolve()
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    folder = root / uuid.uuid4().hex
    folder.mkdir(mode=0o700)
    receipt_path = folder / 'receipt.json'
    receipt = {'format': 'auto-ontology-question-process-1', 'invocation_id': folder.name,
               'upstream_commit': UPSTREAM_COMMIT, 'status': 'preflight',
               'returncode': None, 'result': None, 'outputs': [],
               'cost_status': 'unreconciled_gateway_ledger_required',
               'retry': 'none', 'fallback': 'none'}
    _save(receipt_path, receipt)
    process = None
    snapshot = None
    try:
        limits = limits or QuestionLimits()
        limits.validate()
        receipt['limits'] = asdict(limits)
        expected = _binding(binding)
        from .question_source_context import normalize, fingerprint
        shared_context = normalize(shared_context, source_sha256=expected['source_sha256'])
        if not callable(current_binding) or cancel is not None and not callable(cancel):
            raise ValueError('Trusted current-binding and cancellation callbacks required')
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 6000:
            raise ValueError('Question must contain 1..6000 characters')
        required = {'scope', 'source_id', 'source_sha256'}
        if (not isinstance(access_grant, dict) or set(access_grant) != required or
                access_grant['scope'] != 'complete_registered_snapshot' or
                access_grant['source_id'] != source_id or
                access_grant['source_sha256'] != expected['source_sha256'] or
                access_digest(access_grant) != expected['access_scope_sha256']):
            raise ValueError('Explicit complete-source access grant required; partial scopes unsupported')
        def status():
            if cancel is not None and cancel():
                return 'cancelled'
            if _binding(current_binding()) != expected:
                return 'invalidated'
            return None
        terminal = status()
        if terminal:
            receipt['status'] = terminal
            return receipt
        # Build a credential-free environment; upstream can only reach the
        # explicit loopback catalog and metered model gateway.
        env = child_environment(operator_config, 'semantic')
        env.update(TEXT_TO_SQL_REACT_MODEL_RETRIES='1',
                   TEXT_TO_SQL_REACT_MAX_TOOL_CALLS=str(limits.max_tool_calls),
                   TEXT_TO_SQL_REACT_MAX_SQL_RUNS=str(limits.max_sql_runs),
                   OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
        upstream_root = Path(upstream_root).resolve()
        _verify_upstream(upstream_root)
        executable = Path(python_executable).absolute()
        if not executable.is_file():
            raise ValueError('Installed native Python unavailable')
        reference = Path(reference_invocation).resolve()
        export = _file(reference / 'native-export.yaml', 8 * 1024 * 1024)
        from .auto_ontology_question_reference import validate
        provenance = validate(reference, source_id, expected, export, _file)
        catalog_ids, name = provenance['catalog_ids'], provenance['database_name']
        data = registry._data(registry._record(source_id))
        if len(data) > limits.max_source_bytes or digest(data) != expected['source_sha256']:
            raise ValueError('Registered source differs from question binding or size limit')
        snapshot = folder / (name + '.sqlite')
        snapshot.write_bytes(data)
        snapshot.chmod(0o400)
        (folder / 'semantic.yaml').write_bytes(export)
        (folder / 'semantic.yaml').chmod(0o400)
        request = {'format': 'native-question-worker-1', 'question': question,
                   'binding': expected, 'access_grant': access_grant,
                   'catalog_ids': catalog_ids, 'database_name': name,
                   'upstream_root': str(upstream_root), 'limits': asdict(limits)}
        if shared_context is not None:
            request['shared_source_context'] = shared_context
            receipt['shared_source_context_sha256'] = fingerprint(shared_context)
        _save(folder / 'request.json', request)
        terminal = status()
        if terminal:
            receipt['status'] = terminal
            return receipt
        receipt.update(status='running', binding=expected, source_id=source_id)
        _save(receipt_path, receipt)
        started = time.monotonic()
        with (folder / 'stdout.log').open('wb') as stdout, (folder / 'stderr.log').open('wb') as stderr:
            process = subprocess.Popen([str(executable), '-I', str(WORKER)],
                                       cwd=folder, env=env, stdin=subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr, start_new_session=True)
            while process.poll() is None:
                terminal = status()
                if terminal or time.monotonic() - started >= limits.timeout_seconds:
                    receipt['status'] = terminal or 'timed_out'
                    _stop(process)
                    break
                time.sleep(0.05)
            else:
                receipt['status'] = 'returned' if process.returncode == 0 else 'failed'
        if receipt['status'] == 'returned':
            terminal = status()
            if terminal:
                receipt['status'] = terminal
            else:
                value = json.loads(_file(folder / 'native-question.json', limits.max_output_bytes))
                if (not isinstance(value, dict) or
                        value.get('format') != 'auto-ontology-native-question-1' or
                        value.get('status') not in {'unfinished', 'catalog_answer', 'accepted_not_run',
                                                    'executed_rows', 'executed_empty', 'execution_unverified'} or
                        value.get('binding') != expected or
                        value.get('upstream_commit') != UPSTREAM_COMMIT):
                    raise ValueError('Native output binding mismatch')
                if shared_context is not None and value.get('shared_source_context_sha256') != fingerprint(shared_context):
                    raise ValueError('Native output shared context mismatch')
                receipt['result'] = value
    except BaseException as exc:
        _stop(process)
        receipt['status'] = 'failed'
        receipt['error_class'] = type(exc).__name__
        # Native/local exceptions may contain operator paths or credentials.
        receipt['error'] = 'Native question attempt failed; private artifacts retained, no retry.'
        if not isinstance(exc, Exception):
            raise
    finally:
        receipt['returncode'] = process.returncode if process else None
        if snapshot is not None and snapshot.exists() and digest(snapshot.read_bytes()) != binding['source_sha256']:
            receipt['status'] = 'source_copy_changed'
            receipt['result'] = None
        receipt['outputs'] = [{'name': p.name, 'bytes': p.stat().st_size,
                               'sha256': digest(p.read_bytes())} for p in sorted(folder.iterdir())
                              if p.is_file() and p.name not in ('receipt.json', 'receipt.tmp')]
        _save(receipt_path, receipt)
    return receipt
