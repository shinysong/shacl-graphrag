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
from apps.factory_lab.auto_ontology_question_worker import frame_trace
from auto_ontology.retrieval.text_to_sql.agents.sql_execution import _deduplicate_result_columns
from auto_ontology.retrieval.text_to_sql.state import get_question_for_processing
from auto_ontology.retrieval.text_to_sql.react.prompts import user_message
from apps.factory_lab.question_source_context import native_input, normalize

# The real pinned ReAct prompt construction must retain shared policy context.
# This is an offline API input probe, not a model response or retrieval trial.
policy={'domain':'probe','source_sha256':'a'*64,'source_file':'probe.sqlite',
        'origin':'authored source','tables':[],
        'documents':[{'text':'SOURCE_POLICY_SENTINEL owner review required'}],
        'scope':'source context only'}
question='Describe source records'
assert native_input(question,None)==question
native_question=native_input(question,normalize(policy))
actual_prompt=user_message(get_question_for_processing({'initial_question':native_question}),None)
assert 'SOURCE_POLICY_SENTINEL' in actual_prompt
assert question in actual_prompt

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
frame=connector.execute('SELECT id,id FROM items WHERE quantity>0')
record=frame_trace(frame,_deduplicate_result_columns)
assert record['columns']==['id','id']
assert record['result_columns']==['id','id__2']
assert json.loads(record['records_json'])==[{'id':'item-1','id__2':'item-1'}]
assert list(frame.columns)==['id','id']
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
