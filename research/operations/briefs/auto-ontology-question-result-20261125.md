# Native question receipt boundary review

Scope: new pure receipt adapter for the installed NVIDIA auto-ontology pin ee42eff638ebd136c1c4fe4ab290785f912bb4bc, Apache-2.0. Not yet connected to server/chat. No paid calls authorized by this task. No claim of complete integration or model QA.

Inspected upstream: react.loop.run_episode returns EpisodeResult. submit invokes check_query then: if can_run_queries=False, it returns a Submission with QueryResponse(result=[], sliced=False), leaving statement/error/sql_correction unset. Real _run_sql stores statement=executed SQL and result=[JSON array of record objects], even for zero rows (['[]']). Info answers return sql='' and db_response=None. Failed submissions normally remain tool observations and eventually submission=None. Trajectory preserves tool observations but upstream clips AI text to2000chars, so gateway originals still required.

Change: normalize native EpisodeResult into versioned receipt. Distinguish executed_empty, executed_rows, accepted_not_run, execution_unverified, execution_failed, catalog_answer, unfinished. Preserve full native trajectory/submission, bindings to workspace revision/draft/source/semantics/access SHA, original model answer unchanged, no cost assumption. In-memory envelope is operator-supplied and NOT authenticated execution witness. Worker must enforce bindings/access/cancel/timeout in a later phase. Predicted (nonSQL) episode rejected explicitly.

No endpoint or native execution worker is exposed by this step. Native API probe and eventual real QA are separate. This review gates ONLY registered offline software tests for this component and existing bridge. Methods must evaluate clarity of outcome/failure denominators and limits, implementation must check actual code below. Omitted application integration is unfinished goal work, not claimed completed.

Checks: auto-ontology-question-tests, research-ops-tests. Optional native offline test uses installed pinned upstream Python in an isolated subprocess with network-denying audit hook, no inherited secrets, no model call, supplied test schema only. Invokes real native submit/check and SQLite execution for rows, empty and budget-only unrun. Does not claim semantic search or model QA. No database install, no provider/network calls, no push.

## apps/factory_lab/auto_ontology_question_result.py

```python
"""Lossless receipts for the pinned upstream's native ReAct episode API.

This module does not start a model, grant access, approve meaning, or retry.
The eventual isolated worker supplies the EpisodeResult and frozen bindings.
It deliberately does not use REST's flattened answer to establish SQL execution.
"""
from copy import deepcopy
from hashlib import sha256
import json

from .auto_ontology_bridge import UPSTREAM_COMMIT


VERSION = 'auto-ontology-question-result-1'


def _json_copy(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))


def _binding(value):
    required = {'workspace_id', 'revision', 'draft_digest', 'source_sha256',
                'semantic_sha256', 'access_scope_sha256'}
    if not isinstance(value, dict) or set(value) != required:
        raise ValueError('Exact workspace, source, semantic and access bindings required')
    if not isinstance(value['workspace_id'], str) or not value['workspace_id']:
        raise ValueError('Workspace identifier required')
    if type(value['revision']) is not int or value['revision'] < 1:
        raise ValueError('Positive workspace revision required')
    for key in required - {'workspace_id', 'revision'}:
        text = value[key]
        if not isinstance(text, str) or len(text) != 64 or any(
                c not in '0123456789abcdef' for c in text):
            raise ValueError('Bindings require lowercase SHA256 values')
    return dict(value)


def _submission(value):
    if value is None:
        return None
    response = value.db_response
    return {'sql': value.sql, 'response': value.response,
            'assumptions': value.assumptions,
            'db_response': None if response is None else {
                name: deepcopy(getattr(response, name, None)) for name in (
                    'result', 'sliced', 'error', 'statement', 'numeric_kinds',
                    'values_digest', 'sql_correction')}}


def episode_receipt(result, *, question, binding, upstream_commit=UPSTREAM_COMMIT):
    """Retain native evidence; distinguish an unrun query from executed emptiness.

    ``statement`` is populated by the pinned native _run_sql. Its budget-only
    submit branch instead returns result=[] with no statement. These are native
    API observations, not authenticated database receipts or semantic truth.
    No submission never means the source lacks an answer.
    """
    if upstream_commit != UPSTREAM_COMMIT:
        raise ValueError('Native episode receipt requires the inspected upstream pin')
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 6000:
        raise ValueError('Question must contain 1..6000 characters')
    binding = _binding(binding)
    raw = _json_copy({'reason': result.reason, 'tool_calls': result.tool_calls,
                      'trajectory': result.trajectory,
                      'submission': _submission(result.submission)})
    if (not isinstance(raw['reason'], str) or
            type(raw['tool_calls']) is not int or raw['tool_calls'] < 0 or
            not isinstance(raw['trajectory'], list) or
            any(not isinstance(item, dict) for item in raw['trajectory'])):
        raise ValueError('Invalid native episode envelope')
    status = 'unfinished'
    row_count = None
    rows = None
    warning = None
    submitted = raw['submission']
    if getattr(result, 'prediction', None) is not None:
        # This adapter is SQL-only. Do not silently throw away a prediction.
        raise ValueError('Prediction episodes require a separate receipt adapter')
    if submitted is not None:
        sql, response = submitted['sql'], submitted['db_response']
        if not isinstance(sql, str) or not isinstance(submitted['response'], str):
            raise ValueError('Invalid native submission')
        if not sql.strip() and response is None:
            status = 'catalog_answer'
        elif not sql.strip() or response is None:
            status = 'execution_unverified'
        elif response['error']:
            status = 'execution_failed'
        elif (response['statement'] is None and response['result'] == [] and
              response['sliced'] is False and not response['sql_correction']):
            status = 'accepted_not_run'
        elif response['sql_correction']:
            status = 'execution_unverified'
            warning = 'Native submission has a SQL correction; preserve without repairing.'
        elif isinstance(response['statement'], str) and response['statement'].strip():
            # Native successful QueryResponse encodes records as one JSON string.
            # Do not silently coerce malformed/unknown response shapes to zero rows.
            payload = response['result']
            if isinstance(payload, list) and len(payload) == 1 and isinstance(payload[0], str):
                try:
                    decoded = json.loads(payload[0])
                except (ValueError, TypeError):
                    decoded = None
                if isinstance(decoded, list) and all(isinstance(r, dict) for r in decoded):
                    rows = decoded
                    row_count = len(rows)
                    status = 'executed_rows' if rows else 'executed_empty'
                else:
                    status = 'execution_unverified'
            else:
                status = 'execution_unverified'
        else:
            status = 'execution_unverified'
    tools = [deepcopy(item) for item in raw['trajectory'] if item.get('role') == 'tool']
    return {'format': VERSION, 'upstream_commit': upstream_commit,
            'upstream_license': 'Apache-2.0', 'api': 'react.loop.run_episode',
            'question': question, 'binding': binding, 'status': status,
            'answer': submitted['response'] if submitted else None,
            'rows': rows, 'returned_row_count': row_count,
            'retrieval_observations': [item for item in tools if item.get('name') == 'retrieve'],
            'tool_observations': tools, 'native': raw,
            'native_sha256': sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False,
                                              allow_nan=False).encode()).hexdigest(),
            'cost': {'status': 'unreconciled', 'reported_usd': None,
                     'note': 'Reconcile with the existing gateway ledger; absence is not zero.'},
            'warning': warning,
            'limitations': [
                'Native API result, not independently authenticated execution evidence.',
                'Catalog certification is not workspace execution permission.',
                'Unfinished or empty results do not establish source absence.',
                'Conformance, question interpretation and factual truth are not established.',
                'Context, source and access bindings must be enforced by the invoking worker.',
                'Native AI trajectory text may be clipped upstream; original gateway receipts required.',
            ]}

```

## Unit-test coverage summary (implementation omitted)
Six tests in tests/test_auto_ontology_question_result.py: distinguish ['[]']+statement from []+no statement; retain rows, retrieval, versions and deterministic raw hash; malformed response shapes stay unverified; errors/corrections/sliced flags retained; no submission remains unfinished, info remains catalog-only; invalid bindings/pin/prediction rejected. Reviewers must mark omitted test implementation unverified. Registered execution covers actual file.

Check registration: scripts/research_ops.py adds auto-ontology-question-tests using uv run --locked python -m pytest -q tests/test_auto_ontology_question_result.py tests/test_auto_ontology_question_native.py tests/test_workspace_auto_ontology_bridge.py. tests/test_research_ops.py expected explicit name allowlist adds only that name. No existing check command altered.

## tests/test_auto_ontology_question_native.py

```python
"""Optional real installed-API probe. No LLM, catalog service or network calls.

Unlike the envelope unit fixtures, this invokes native submit/check/_run_sql
and the native SQLite connector. The predeclared schema context is a test
fixture, not semantic retrieval or an end-to-end question-answer experiment.
"""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from apps.factory_lab.auto_ontology_bridge import UPSTREAM_COMMIT


ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / '_workspace/extensions-20261119/upstream/auto-ontology'
PYTHON = ROOT / '_workspace/extensions-20261119/auto-venv/bin/python'

PROBE = r'''
import hashlib, json, sqlite3, sys
from pathlib import Path
from types import SimpleNamespace as NS

# Explicit source root only; no inherited PYTHONPATH or credentials.
sys.path.insert(0, sys.argv[1])
def deny_network(event, args):
    if event == 'socket.connect':
        raise PermissionError('Offline native API probe forbids network')
sys.addaudithook(deny_network)
import dotenv
dotenv.load_dotenv = lambda *a, **kw: False
from auto_ontology.connectors.sqlite import SQLiteDatabase
from auto_ontology.retrieval.text_to_sql.react.context import ToolContext
from auto_ontology.retrieval.text_to_sql.react.loop import submit
from apps.factory_lab.auto_ontology_question_result import episode_receipt

class SourceSchema:
    columns_map = {'items': {'id': {}, 'quantity': {}}}
    def table_exists(self, name):
        return name.lower() in self.columns_map

class ObservedSQLite(SQLiteDatabase):
    def execute(self, sql, *a, **kw):
        self.observed_sql.append(sql)
        return super().execute(sql, *a, **kw)

path=Path(sys.argv[2])/'probe.sqlite'
with sqlite3.connect(path) as db:
    db.executescript('CREATE TABLE items(id TEXT, quantity INTEGER);'
                     "INSERT INTO items VALUES ('item-1',3),('item-2',0);")
before=hashlib.sha256(path.read_bytes()).hexdigest()
connector=ObservedSQLite(str(path)); connector.observed_sql=[]
binding=dict(workspace_id='native-offline-probe', revision=1,
             **{k:'a'*64 for k in ('draft_digest','source_sha256','semantic_sha256','access_scope_sha256')})
binding['source_sha256']=before
results=[]
for name, sql, allowed in (
    ('rows','SELECT id FROM items WHERE quantity > 0',True),
    ('empty','SELECT id FROM items WHERE quantity > 100',True),
    ('unrun','SELECT id FROM items WHERE quantity > 0',False),
):
    ctx=ToolContext(retriever=None, connectors=[connector], database_name=connector.database_name,
                    schemas={connector.database_name:{'':SourceSchema()}},
                    shown_tables={('', 'items')}, can_run_queries=lambda:allowed)
    old=len(connector.observed_sql)
    observation, submission=submit(ctx,sql,response='Supplied probe response; not model generated')
    assert submission is not None, observation
    episode=NS(reason='submitted',tool_calls=1,prediction=None,submission=submission,
               trajectory=[{'role':'tool','name':'submit','content':observation}])
    receipt=episode_receipt(episode,question='Fixed native API boundary probe',binding=binding)
    results.append(dict(case=name,receipt=receipt,
                        actual_connector_sql=connector.observed_sql[old:]))
connector.close()
assert before==hashlib.sha256(path.read_bytes()).hexdigest()
print(json.dumps(results))
'''


class InstalledNativeQuestionProbe(unittest.TestCase):
    @unittest.skipUnless(PYTHON.is_file(),
                         'Pinned optional upstream installation unavailable')
    def test_native_executed_empty_and_budget_only_submission(self):
        pin = subprocess.run(['git', '-C', str(UPSTREAM), 'rev-parse', 'HEAD'],
                             capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(pin, UPSTREAM_COMMIT)
        subprocess.run(['git', '-C', str(UPSTREAM), 'diff', '--exit-code', 'HEAD', '--'],
                       capture_output=True, check=True)
        with tempfile.TemporaryDirectory() as tmp:
            env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8',
                   'PYTHON_DOTENV_DISABLED': '1', 'PYTHONNOUSERSITE': '1'}
            for prefix in ('REASONING', 'NON_REASONING', 'EMBED', 'RERANK'):
                env[prefix + '_ENDPOINT'] = 'http://127.0.0.1:1/v1'
                env[prefix + '_API_KEY'] = 'disabled-offline-probe'
                env[prefix + '_MODEL'] = 'disabled'
            process = subprocess.run([str(PYTHON), '-I', '-c', PROBE,
                                      str(ROOT), tmp], cwd=tmp, env=env,
                                     capture_output=True, text=True, timeout=60)
            self.assertEqual(process.returncode, 0, process.stderr[-6000:])
            rows, empty, unrun = json.loads(process.stdout)
            self.assertEqual(rows['receipt']['status'], 'executed_rows')
            self.assertEqual(rows['receipt']['rows'], [{'id': 'item-1'}])
            self.assertEqual(empty['receipt']['status'], 'executed_empty')
            self.assertEqual(empty['receipt']['rows'], [])
            self.assertEqual(unrun['receipt']['status'], 'accepted_not_run')
            self.assertIsNone(unrun['receipt']['rows'])
            self.assertTrue(rows['actual_connector_sql'])
            self.assertTrue(empty['actual_connector_sql'])
            self.assertEqual(unrun['actual_connector_sql'], [])

```

Prior check c2cd6b: 23 passed,10subtests,1failed actual native import missing dotenv. Wrong empty upstream/.venv selected. The prior actual semantic bridge uses _workspace/extensions-20261119/auto-venv/bin/python, now selected explicitly. Original failure retained. Adapter and pin unchanged. This is a fresh review for test-environment correction, not retrying provider calls.
