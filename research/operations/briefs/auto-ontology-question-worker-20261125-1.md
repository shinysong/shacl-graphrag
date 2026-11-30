# Offline native QA worker review
Scope: operator-only supervisor+native child, NOT yet server/UI connected. No paid launch/deploy. Caller must authorize source and budget. Preserve original fixed executor.
Supervisor validates source/review/semantic/access hashes with CURRENT callback, only explicit complete-source grants, prior successful semantic export; partial access unsupported. Snapshot copy, constructed loopback PG/gateway environment, no inherited secrets, one process, no fallback/relaunch, cancellation/current checks50ms, timeout kills owned group, partial artifacts retained. Child uses pinned official pipeline.create_steps/run_steps and native retrievers/LLM/SQLite APIs; read-only SQLite subclass+authorizer; raw SQL/retrieval and node outputs; native scoped export checked pre/post. Final formatter formats submitted explanation, no additional model call.
Limits: Python socket audit not OS sandbox; per-file16MiB/no aggregate quota, address3GiB; whole-source only, catalog pre/post fingerprints not transaction isolation, bindings do not prove native proposal equals human edits. Gateway before future paid launch must enforce budget/no duplicate attempts; native embedding code may locally retry connection errors. Not complete QA or effect evidence.
Tests omitted: new7 real fake-child lifecycle/read-only tests cover success/permission/source/semantic drift/cancel/revision/timeout/failure/oversize/invalidlimits and read-only SQL. Existing native installed SQL probe is real submit+SQLite, not semantic retrieval/model. Omitted tests unverified until execution. Checks auto-ontology-question-tests, research-ops-tests, source-query-tests.
Code below AST-normalized with docstrings/comments removed and indentation reduced; original SHA binds source. All executable logic included.

Revision2: main inspection found duplicate column names could break tracer JSON before native deduplication. Added frame_trace reusing native _deduplicate_result_columns and retaining original names; optional real native SQL probe now verifies SELECT id,id yields original duplicate names plus native id/id__2 result without mutating input. Earlier offline review outputs retained, not applied after source change. No checks run under that earlier packet.

Source apps/factory_lab/auto_ontology_question_process.py SHA256 ae85e7a6dab79afec27ff729f0d79ffe0fc879290addd930c90734d292336986
```python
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
 return digest(json.dumps(grant, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode())
@dataclass(frozen=True)
class QuestionLimits:
 timeout_seconds: int = 180
 max_source_bytes: int = 16 * 1024 * 1024
 max_output_bytes: int = 16 * 1024 * 1024
 max_tool_calls: int = 8
 max_sql_runs: int = 4
 def validate(self):
  for value, ceiling in zip(asdict(self).values(), (600, 64 * 1024 * 1024, 32 * 1024 * 1024, 24, 10)):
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
def invoke_question(registry, source_id, *, reference_invocation, question, binding, access_grant, current_binding, output_root, upstream_root, python_executable, operator_config, cancel=None, limits=None):
 root = Path(output_root).resolve()
 root.mkdir(parents=True, exist_ok=True, mode=448)
 folder = root / uuid.uuid4().hex
 folder.mkdir(mode=448)
 receipt_path = folder / 'receipt.json'
 receipt = {'format': 'auto-ontology-question-process-1', 'invocation_id': folder.name, 'upstream_commit': UPSTREAM_COMMIT, 'status': 'preflight', 'returncode': None, 'result': None, 'outputs': [], 'cost_status': 'unreconciled_gateway_ledger_required', 'retry': 'none', 'fallback': 'none'}
 _save(receipt_path, receipt)
 process = None
 snapshot = None
 try:
  limits = limits or QuestionLimits()
  limits.validate()
  receipt['limits'] = asdict(limits)
  expected = _binding(binding)
  if not callable(current_binding) or (cancel is not None and (not callable(cancel))):
   raise ValueError('Trusted current-binding and cancellation callbacks required')
  if not isinstance(question, str) or not 1 <= len(question.strip()) <= 6000:
   raise ValueError('Question must contain 1..6000 characters')
  required = {'scope', 'source_id', 'source_sha256'}
  if not isinstance(access_grant, dict) or set(access_grant) != required or access_grant['scope'] != 'complete_registered_snapshot' or (access_grant['source_id'] != source_id) or (access_grant['source_sha256'] != expected['source_sha256']) or (access_digest(access_grant) != expected['access_scope_sha256']):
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
  env = child_environment(operator_config, 'semantic')
  env.update(TEXT_TO_SQL_REACT_MODEL_RETRIES='1', TEXT_TO_SQL_REACT_MAX_TOOL_CALLS=str(limits.max_tool_calls), TEXT_TO_SQL_REACT_MAX_SQL_RUNS=str(limits.max_sql_runs), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
  upstream_root = Path(upstream_root).resolve()
  _verify_upstream(upstream_root)
  executable = Path(python_executable).absolute()
  if not executable.is_file():
   raise ValueError('Installed native Python unavailable')
  reference = Path(reference_invocation).resolve()
  previous = json.loads(_file(reference / 'receipt.json', 1024 * 1024))
  export = _file(reference / 'native-export.yaml', 8 * 1024 * 1024)
  if previous.get('status') != 'returned_requires_review' or previous.get('mode') != 'semantic' or previous.get('upstream_commit') != UPSTREAM_COMMIT or (previous.get('source_id') != source_id) or (previous.get('source_sha256') != expected['source_sha256']) or (digest(export) != expected['semantic_sha256']):
   raise ValueError('Native semantic reference differs from frozen question binding')
  exports = [s for s in previous.get('stages', []) if s.get('stage') == 'official_scoped_native_export' and s.get('status') == 'returned']
  returned_stages = {s.get('stage') for s in previous.get('stages', []) if s.get('status') == 'returned'}
  if len(exports) != 1 or not {'official_catalog_and_embedding_ingest', 'official_semantic_compile'} <= returned_stages:
   raise ValueError('Native reference requires successful semantic generation and scoped export')
  descriptor = exports[0]['result']
  catalog_ids = descriptor['catalog_ids']
  name = previous['connector_binding']['database_name']
  if not isinstance(catalog_ids, list) or len(catalog_ids) != 1 or (not isinstance(catalog_ids[0], str)) or (not re.fullmatch('[a-f0-9-]{36}', catalog_ids[0])) or (not isinstance(name, str)) or (not re.fullmatch('[a-f0-9]{32}', name)) or (descriptor.get('sha256') != digest(export)) or (descriptor.get('bytes') != len(export)):
   raise ValueError('Native catalog identity/export descriptor invalid')
  data = registry._data(registry._record(source_id))
  if len(data) > limits.max_source_bytes or digest(data) != expected['source_sha256']:
   raise ValueError('Registered source differs from question binding or size limit')
  snapshot = folder / (name + '.sqlite')
  snapshot.write_bytes(data)
  snapshot.chmod(256)
  (folder / 'semantic.yaml').write_bytes(export)
  (folder / 'semantic.yaml').chmod(256)
  request = {'format': 'native-question-worker-1', 'question': question, 'binding': expected, 'access_grant': access_grant, 'catalog_ids': catalog_ids, 'database_name': name, 'upstream_root': str(upstream_root), 'limits': asdict(limits)}
  _save(folder / 'request.json', request)
  terminal = status()
  if terminal:
   receipt['status'] = terminal
   return receipt
  receipt.update(status='running', binding=expected, source_id=source_id)
  _save(receipt_path, receipt)
  started = time.monotonic()
  with (folder / 'stdout.log').open('wb') as stdout, (folder / 'stderr.log').open('wb') as stderr:
   process = subprocess.Popen([str(executable), '-I', str(WORKER)], cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, start_new_session=True)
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
    if not isinstance(value, dict) or value.get('format') != 'auto-ontology-native-question-1' or value.get('status') not in {'unfinished', 'catalog_answer', 'accepted_not_run', 'executed_rows', 'executed_empty', 'execution_unverified'} or (value.get('binding') != expected) or (value.get('upstream_commit') != UPSTREAM_COMMIT):
     raise ValueError('Native output binding mismatch')
    receipt['result'] = value
 except BaseException as exc:
  _stop(process)
  receipt['status'] = 'failed'
  receipt['error_class'] = type(exc).__name__
  receipt['error'] = 'Native question attempt failed; private artifacts retained, no retry.'
  if not isinstance(exc, Exception):
   raise
 finally:
  receipt['returncode'] = process.returncode if process else None
  if snapshot is not None and snapshot.exists() and (digest(snapshot.read_bytes()) != binding['source_sha256']):
   receipt['status'] = 'source_copy_changed'
   receipt['result'] = None
  receipt['outputs'] = [{'name': p.name, 'bytes': p.stat().st_size, 'sha256': digest(p.read_bytes())} for p in sorted(folder.iterdir()) if p.is_file() and p.name not in ('receipt.json', 'receipt.tmp')]
  _save(receipt_path, receipt)
 return receipt
```
