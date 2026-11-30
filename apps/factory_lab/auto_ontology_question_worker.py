"""Disposable native API worker, launched only by the operator supervisor.

No provider credentials are loaded here. The parent constructs an environment
pointing at a loopback reservation gateway and one operator-owned native catalog.
"""
import dataclasses
import json
import os
from pathlib import Path
import sqlite3
import sys
import threading
import time


def readonly_connection(path):
    """Hard read-only SQLite handle; disallow attachments and writable pragmas."""
    connection = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro&immutable=1', uri=True)
    connection.row_factory = sqlite3.Row
    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_RECURSIVE}
    pragmas = {'table_info', 'table_xinfo', 'table_list', 'foreign_key_list',
               'index_list', 'index_info', 'index_xinfo', 'database_list'}
    def authorize(action, first, second, database, trigger):
        if action in allowed:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION:
            return sqlite3.SQLITE_DENY if str(second).lower() in {
                'load_extension', 'readfile', 'writefile'} else sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_PRAGMA and str(first).lower() in pragmas:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    connection.set_authorizer(authorize)
    return connection


def _plain(value):
    if hasattr(value, 'model_dump'):
        return value.model_dump(mode='json')
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    if hasattr(value, 'isoformat'):
        return value.isoformat()
    raise TypeError('Unsupported native state value: ' + type(value).__name__)


def frame_trace(frame, normalize_columns):
    """Retain duplicate raw column names while using native result-name rules."""
    normalized = normalize_columns(frame)
    return {'row_count': len(frame), 'columns': [str(c) for c in frame.columns],
            'result_columns': [str(c) for c in normalized.columns],
            'records_json': normalized.to_json(orient='records', date_format='iso', default_handler=str)}


def run():
    import resource
    folder = Path.cwd()
    request = json.loads((folder / 'request.json').read_text())
    if request.get('format') != 'native-question-worker-1':
        raise ValueError('Unsupported native question request')
    resource.setrlimit(resource.RLIMIT_FSIZE, (request['limits']['max_output_bytes'],) * 2)
    # The native connector can still materialize full results. This process cap
    # protects the host, not a promise of scalable query performance.
    resource.setrlimit(resource.RLIMIT_AS, (3 * 1024 ** 3,) * 2)
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root))
    from apps.factory_lab.auto_ontology_bridge import (
        UPSTREAM_COMMIT, _bound_connector, _endpoint, _save, _verify_upstream)
    from apps.factory_lab.auto_ontology_question_process import access_digest, digest
    from apps.factory_lab.auto_ontology_question_result import _binding
    from apps.factory_lab.question_source_context import normalize, fingerprint, native_input
    upstream = Path(request['upstream_root'])
    _verify_upstream(upstream)
    expected = _binding(request['binding'])
    context = normalize(request.get('shared_source_context'), source_sha256=expected['source_sha256'])
    model_question = native_input(request['question'], context)
    if access_digest(request['access_grant']) != expected['access_scope_sha256']:
        raise ValueError('Worker access binding mismatch')
    snapshot = folder / (request['database_name'] + '.sqlite')
    if digest(snapshot.read_bytes()) != expected['source_sha256']:
        raise ValueError('Worker source binding mismatch')
    allowed = {(os.environ['POSTGRES_HOST'], int(os.environ['POSTGRES_PORT'])),
               _endpoint(os.environ['REASONING_ENDPOINT'])}
    def audit(event, args):
        if event == 'socket.connect':
            address = args[1]
            if not isinstance(address, tuple) or tuple(address[:2]) not in allowed:
                raise PermissionError('Native question network destination denied')
    sys.addaudithook(audit)
    import dotenv
    dotenv.load_dotenv = lambda *a, **kw: False
    import auto_ontology
    if Path(auto_ontology.__file__).resolve().parent != upstream / 'auto_ontology':
        raise ValueError('Native imported module differs from pin location')
    from auto_ontology.connectors.registry import get_connectors
    from auto_ontology.connectors.sqlite import SQLiteDatabase
    from auto_ontology.dal.connections import list_connections
    from auto_ontology.server.model_interchange.schemas import ExportRequest
    from auto_ontology.server.model_interchange.service import export_model
    from auto_ontology.retrieval.text_to_sql.pipeline import create_steps, run_steps
    from auto_ontology.retrieval.text_to_sql.agents.sql_execution import (
        _sanitize_sql_for_dialect, _deduplicate_result_columns)
    from auto_ontology.utils.llm_invoke import get_llm_client, get_non_reasoning_llm_client
    from auto_ontology.utils.retriever import (
        get_data_objects_retriever, get_semantic_objects_retriever, close_retrievers)
    from langchain_core.messages import HumanMessage
    raw_connector = _bound_connector(snapshot, list_connections, get_connectors)

    def check_semantics():
        exported = export_model(ExportRequest(databases=request['catalog_ids']))
        if digest(exported.encode()) != expected['semantic_sha256']:
            raise ValueError('Native catalog semantic version changed')
    check_semantics()
    sql_trace, retrieval_trace = [], []
    write_lock = threading.Lock()
    def persist_trace(name, value):
        with write_lock:
            _save(folder / name, value)

    class QuestionSQLite(SQLiteDatabase):
        @property
        def _conn(self):
            connection = getattr(self._local, 'conn', None)
            if connection is None:
                connection = readonly_connection(self._db_path)
                self._local.conn = connection
                with self._conns_lock:
                    self._all_conns.append(connection)
            return connection

        def execute(self, sql, parameters=None, *, timeout_s=None):
            record = {'sql': sql, 'parameters': parameters, 'status': 'started'}
            sql_trace.append(record)
            persist_trace('sql-trace.json', sql_trace)
            start = time.monotonic()
            try:
                # Native execution, timeout and DataFrame conversion are reused.
                frame = super().execute(sql, parameters, timeout_s=timeout_s)
                record.update(status='returned', **frame_trace(frame, _deduplicate_result_columns))
                return frame
            except BaseException as exc:
                record.update(status='failed', error_class=type(exc).__name__)
                raise
            finally:
                record['elapsed_seconds'] = time.monotonic() - start
                persist_trace('sql-trace.json', sql_trace)

    class ObservedRetriever:
        def __init__(self, wrapped, name):
            self.wrapped, self.name = wrapped, name
        def __getattr__(self, name):
            return getattr(self.wrapped, name)
        def query(self, *args, **kwargs):
            record = {'retriever': self.name, 'args': args, 'kwargs': kwargs, 'status': 'started'}
            retrieval_trace.append(record)
            persist_trace('retrieval-trace.json', retrieval_trace)
            try:
                result = self.wrapped.query(*args, **kwargs)
                record.update(status='returned', hits=result)
                return result
            except BaseException as exc:
                record.update(status='failed', error_class=type(exc).__name__)
                raise
            finally:
                persist_trace('retrieval-trace.json', retrieval_trace)

    connector = QuestionSQLite(str(snapshot))
    state = {'llm': get_non_reasoning_llm_client(), 'reasoning_llm': get_llm_client(),
             'initial_question': model_question, 'messages': [HumanMessage(content=model_question)],
             'decision': '', 'connectors': [connector], 'prediction_override': False,
             'calculation_only': False, 'numeric_type_alignment': False,
             'path_state': {'target_db': request['database_name']},
             'data_retriever': ObservedRetriever(get_data_objects_retriever(), 'data'),
             'semantic_retriever': ObservedRetriever(get_semantic_objects_retriever(), 'semantic')}
    try:
        for phase, name, output in run_steps(state, create_steps()):
            event = {'phase': phase, 'node': name, 'output': output}
            with (folder / 'events.jsonl').open('a') as stream:
                stream.write(json.dumps(event, ensure_ascii=False, default=_plain, allow_nan=False) + '\n')
        check_semantics()
        path = state.get('path_state') or {}
        answer = path.get('final_response')
        payload = path.get('sql_response_from_db')
        sql = path.get('sql_code') or ''
        status = 'unfinished'
        if state.get('decision') == 'information_answer' and not sql:
            status = 'catalog_answer'
        elif sql and payload == []:
            status = 'accepted_not_run'
        elif sql and isinstance(payload, list) and len(payload) == 1 and isinstance(payload[0], str):
            decoded = json.loads(payload[0])
            # Bind final result to an observed native connector execution. Do
            # not count a draft or merely generated SQL as an executed answer.
            actual = _sanitize_sql_for_dialect(sql, 'sqlite')
            matching = [q for q in sql_trace if q['status'] == 'returned' and q['sql'] == actual
                        and q['records_json'] == payload[0]]
            if matching and isinstance(decoded, list):
                status = 'executed_rows' if decoded else 'executed_empty'
            else:
                status = 'execution_unverified'
        result = {'format': 'auto-ontology-native-question-1', 'binding': expected,
                  'upstream_commit': UPSTREAM_COMMIT, 'upstream_license': 'Apache-2.0',
                  'api': 'pipeline.create_steps/run_steps', 'status': status,
                  'answer': answer, 'native_decision': state.get('decision'),
                  'path_state': path, 'messages': state.get('messages'),
                  'sql_executions': sql_trace, 'retrieval': retrieval_trace,
                  'cost_status': 'unreconciled_gateway_ledger_required',
                  'limitations': ['Entire registered source access only; partial grants refused.',
                                  'Native formatter formats the submitted explanation; it is not another model call.',
                                  'Catalog certification is not human execution approval.',
                                  'Native helper metadata queries use the isolated snapshot as well.',
                                  'Gateway must prohibit duplicate provider attempts and enforce the campaign cap.']}
        if context is not None:
            result['shared_source_context_sha256'] = fingerprint(context)
            result['original_question'] = request['question']
            result['upstream_question_input'] = model_question
        encoded = json.loads(json.dumps(result, ensure_ascii=False, default=_plain, allow_nan=False))
        _save(folder / 'native-question.json', encoded)
    finally:
        connector.close()
        raw_connector.close()
        close_retrievers()


if __name__ == '__main__':
    run()
