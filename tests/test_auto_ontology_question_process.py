"""Real child-process lifecycle checks with an explicit fake native worker.

These tests do not invoke a model, embedding service or native semantic search.
"""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from apps.factory_lab.auto_ontology_bridge import UPSTREAM_COMMIT
from apps.factory_lab.auto_ontology_question_process import (
    QuestionLimits, access_digest, digest, invoke_question)
from apps.factory_lab.auto_ontology_question_worker import readonly_connection
from apps.factory_lab.workspace_database import SQLiteSources


CHILD = '''
import json,time,hashlib
from pathlib import Path
r=json.loads(Path('request.json').read_text())
Path('child-started').write_text('yes')
{body}
value={{'format':'auto-ontology-native-question-1','binding':r['binding'],
        'upstream_commit':'{pin}','status':'executed_empty','answer':{{'response':'fake worker only'}}}}
if 'shared_source_context' in r:
    value['shared_source_context_sha256']=hashlib.sha256(json.dumps(r['shared_source_context'],ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()
Path('native-question.json').write_text(json.dumps(value))
'''


class QuestionProcessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.registry = SQLiteSources(self.root / 'registry')
        source = self.root / 'source.sqlite'
        with sqlite3.connect(source) as db:
            db.executescript('CREATE TABLE items(id INTEGER, quantity INTEGER);'
                             'INSERT INTO items VALUES(1,3);')
        self.source_id = self.registry.register(source)['source_id']
        self.data = self.registry._data(self.registry._record(self.source_id))
        self.export = b'format: supplied-test-model\n'
        self.grant = {'scope': 'complete_registered_snapshot', 'source_id': self.source_id,
                      'source_sha256': digest(self.data)}
        self.binding = {'workspace_id': 'test-workspace', 'revision': 3,
                        'draft_digest': 'd' * 64, 'source_sha256': digest(self.data),
                        'semantic_sha256': digest(self.export), 'access_scope_sha256': access_digest(self.grant)}
        self.reference = self.root / 'native-reference'
        self.reference.mkdir()
        (self.reference / 'native-export.yaml').write_bytes(self.export)
        self.previous = {'status': 'returned_requires_review', 'mode': 'semantic',
                         'source_id': self.source_id, 'source_sha256': digest(self.data),
                         'upstream_commit': UPSTREAM_COMMIT,
                         'connector_binding': {'database_name': 'b' * 32},
                         'stages': [{'stage': 'official_catalog_and_embedding_ingest', 'status': 'returned'},
                                    {'stage': 'official_semantic_compile', 'status': 'returned'},
                                    {'stage': 'official_scoped_native_export', 'status': 'returned',
                                     'result': {'catalog_ids': ['12345678-1234-1234-1234-123456789abc'],
                                                'sha256': digest(self.export), 'bytes': len(self.export)}}]}
        self.save_reference()
        self.child = self.root / 'fake-worker.py'
        self.child.write_text(CHILD.format(body='', pin=UPSTREAM_COMMIT))
        self.options = {'reference_invocation': self.reference, 'question': 'List items',
                        'binding': self.binding, 'access_grant': self.grant,
                        'current_binding': lambda: deepcopy(self.binding),
                        'output_root': self.root / 'runs', 'upstream_root': self.root,
                        'python_executable': sys.executable,
                        'operator_config': {'postgres': {'host': '127.0.0.1', 'port': 5432,
                            'user': 'test', 'password': 'operator-secret-do-not-record', 'database': 'test'},
                            'gateway': {'endpoint': 'http://127.0.0.1:12345/v1',
                                'token': 'gateway-secret-do-not-record', 'chat_model': 'test-model',
                                'embedding_model': 'test-embedding'},
                            'request_id': 'test-request', 'reservation_id': 'test-reservation'}}

    def save_reference(self):
        (self.reference / 'receipt.json').write_text(json.dumps(self.previous))

    def call(self, **options):
        with patch('apps.factory_lab.auto_ontology_question_process._verify_upstream'), \
                patch('apps.factory_lab.auto_ontology_question_process.WORKER', self.child):
            return invoke_question(self.registry, self.source_id, **{**self.options, **options})

    def folder(self, receipt):
        return self.root / 'runs' / receipt['invocation_id']

    def test_success_retains_exact_source_versions_result_and_no_credentials(self):
        result = self.call()
        self.assertEqual(result['status'], 'returned')
        self.assertEqual(result['result']['binding'], self.binding)
        self.assertEqual(result['result']['status'], 'executed_empty')
        self.assertEqual(self.data, (self.folder(result) / ('b' * 32 + '.sqlite')).read_bytes())
        self.assertEqual(self.data, self.registry._data(self.registry._record(self.source_id)))
        self.assertEqual(result['cost_status'], 'unreconciled_gateway_ledger_required')
        for file in self.folder(result).iterdir():
            if file.is_file() and file.suffix != '.sqlite':
                raw = file.read_bytes()
                self.assertNotIn(b'operator-secret-do-not-record', raw)
                self.assertNotIn(b'gateway-secret-do-not-record', raw)

    def test_shared_context_bound_to_source_and_retained_before_child(self):
        from apps.factory_lab.question_source_context import fingerprint
        context = {'domain': 'test', 'source_sha256': self.binding['source_sha256'],
            'source_file': 'source.sqlite', 'origin': 'authored source', 'tables': [],
            'documents': [{'text': 'Owner review is required.'}], 'scope': 'source context only'}
        result = self.call(shared_context=context)
        self.assertEqual(result['status'], 'returned')
        self.assertEqual(result['shared_source_context_sha256'], fingerprint(context))
        request = json.loads((self.folder(result) / 'request.json').read_text())
        self.assertEqual(request['question'], 'List items')
        self.assertEqual(request['shared_source_context'], context)
        for bad in ({**context, 'source_sha256': 'f'*64},
                    {**context, 'expected_answer': 'forbidden extra field'},
                    {**context, 'scope': 'x'*20001}):
            rejected = self.call(shared_context=bad)
            self.assertEqual(rejected['status'], 'failed')
            self.assertFalse((self.folder(rejected) / 'child-started').exists())

    def test_partial_access_or_changed_source_is_rejected_before_child(self):
        grant = {**self.grant, 'scope': 'approved_columns_only'}
        for options in ({'access_grant': grant},
                        {'binding': {**self.binding, 'source_sha256': 'e' * 64}}):
            result = self.call(**options)
            self.assertEqual(result['status'], 'failed')
            self.assertIsNone(result['returncode'])
            self.assertFalse((self.folder(result) / 'child-started').exists())

    def test_model_drift_and_incomplete_reference_do_not_launch(self):
        (self.reference / 'native-export.yaml').write_bytes(b'changed')
        result = self.call()
        self.assertEqual(result['status'], 'failed')
        self.assertIsNone(result['returncode'])
        (self.reference / 'native-export.yaml').write_bytes(self.export)
        self.previous['stages'][1]['status'] = 'failed'
        self.save_reference()
        result = self.call()
        self.assertEqual(result['status'], 'failed')
        self.assertIsNone(result['returncode'])

    def test_cancellation_and_version_change_stop_running_child(self):
        self.child.write_text(CHILD.format(body='time.sleep(5)', pin=UPSTREAM_COMMIT))
        calls = [0]
        def cancel():
            calls[0] += 1
            return calls[0] >= 5
        cancelled = self.call(cancel=cancel)
        self.assertEqual(cancelled['status'], 'cancelled')
        self.assertIsNotNone(cancelled['returncode'])
        self.assertIsNone(cancelled['result'])
        calls[0] = 0
        def current():
            calls[0] += 1
            return {**self.binding, 'revision': 4 if calls[0] >= 5 else 3}
        stale = self.call(current_binding=current)
        self.assertEqual(stale['status'], 'invalidated')
        self.assertIsNotNone(stale['returncode'])
        self.assertIsNone(stale['result'])

    def test_timeout_failure_and_oversize_keep_partial_artifacts(self):
        self.child.write_text(CHILD.format(body='time.sleep(5)', pin=UPSTREAM_COMMIT))
        timed = self.call(limits=QuestionLimits(timeout_seconds=1))
        self.assertEqual(timed['status'], 'timed_out')
        self.assertTrue((self.folder(timed) / 'child-started').exists())
        self.child.write_text(CHILD.format(body="raise RuntimeError('private error')", pin=UPSTREAM_COMMIT))
        failed = self.call()
        self.assertEqual(failed['status'], 'failed')
        self.assertNotEqual(failed['returncode'], 0)
        self.assertTrue((self.folder(failed) / 'stderr.log').stat().st_size)
        self.assertNotIn('private error', json.dumps(failed))
        self.child.write_text(CHILD.format(body='', pin=UPSTREAM_COMMIT))
        oversized = self.call(limits=QuestionLimits(max_output_bytes=32))
        self.assertEqual(oversized['status'], 'failed')
        self.assertTrue((self.folder(oversized) / 'native-question.json').exists())

    def test_limits_bindings_and_prelaunch_cancellation(self):
        for value in (QuestionLimits(timeout_seconds=True), QuestionLimits(max_tool_calls=25)):
            with self.assertRaises(ValueError):
                value.validate()
        result = self.call(cancel=lambda: True)
        self.assertEqual(result['status'], 'cancelled')
        self.assertIsNone(result['returncode'])
        result = self.call(current_binding=lambda: {**self.binding, 'revision': 4})
        self.assertEqual(result['status'], 'invalidated')
        self.assertIsNone(result['returncode'])


class ReadonlyQuestionConnectionTests(unittest.TestCase):
    def test_read_queries_work_and_side_effects_fail_without_source_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'source.sqlite'
            with sqlite3.connect(path) as db:
                db.executescript('CREATE TABLE items(value INTEGER); INSERT INTO items VALUES (3);')
            before = path.read_bytes()
            db = readonly_connection(path)
            try:
                self.assertEqual(db.execute('SELECT SUM(value) FROM items').fetchone()[0], 3)
                self.assertEqual(db.execute('PRAGMA table_info(items)').fetchone()['name'], 'value')
                for sql in ('DELETE FROM items', 'CREATE TABLE forbidden(x)',
                            "ATTACH DATABASE ':memory:' AS other", 'PRAGMA user_version=3',
                            "SELECT load_extension('not-loaded')"):
                    with self.subTest(sql=sql), self.assertRaises(sqlite3.DatabaseError):
                        db.execute(sql)
                self.assertEqual(db.execute('SELECT value FROM items').fetchone()[0], 3)
            finally:
                db.close()
            self.assertEqual(before, path.read_bytes())
