"""Read-only display sampling does not alter review or execution authority."""
from copy import deepcopy
import hashlib
import json
import sqlite3

import pytest

from apps.factory_lab.workspace_database import SQLiteSources
from apps.factory_lab.workspace_service import WorkspaceService


@pytest.fixture
def preview_workspace(tmp_path):
    path = tmp_path / 'source.sqlite'
    with sqlite3.connect(path) as con:
        con.executescript('CREATE TABLE "many rows" (id INTEGER, text TEXT, optional TEXT, payload BLOB);'
                          'CREATE TABLE small (id INTEGER); CREATE TABLE empty (id INTEGER);')
        con.executemany('INSERT INTO "many rows" VALUES (?,?,?,?)',
                        [(i, 'x' * 2100, None, b'\x00\xff') for i in range(17)])
        con.executemany('INSERT INTO small VALUES (?)', [(1,), (2,), (3,)])
    registry = SQLiteSources(tmp_path / 'registry')
    registered = registry.register(path)
    service = WorkspaceService(tmp_path / 'workspace.sqlite', database_registry=registry)
    row = service.handle({'action': 'create_database', 'title': 'Preview',
                          'source_id': registered['source_id'], 'metadata': {}, 'domain': 'generic'})
    return service, row, registry, path


def preview(service, row, table='many rows', **extra):
    return service.handle({'action': 'database_preview', 'id': row['id'],
                           'revision': row['revision'], 'table': table, **extra})


def test_ten_row_sample_preserves_saved_draft_and_authority(preview_workspace):
    service, row, registry, path = preview_workspace
    before = deepcopy(service.store.get(row['id']))
    history = service.store.operation_page(row['id'])
    snapshots = {p.name: p.read_bytes() for p in registry.root.iterdir()}
    original_source = path.read_bytes()
    result = preview(service, row)
    assert result['sample_limit'] == 10 and len(result['sample']) == 10
    assert result['row_count'] == 17
    assert result['source_id'] == row['draft']['database']['source_id']
    assert result['snapshot_sha256'] == row['draft']['database']['snapshot_sha256']
    assert result['table'] == 'many rows'
    assert result['columns'] == row['draft']['sources'][1]['columns']
    value = result['sample'][0]
    assert value['optional'] is None
    assert value['text'] == {'type': 'text', 'prefix': 'x' * 2000,
                             'characters': 2100, 'truncated': True}
    assert value['payload'] == {'type': 'blob', 'bytes': 2,
                                'sha256': hashlib.sha256(b'\x00\xff').hexdigest()}
    assert service.store.get(row['id']) == before
    assert service.store.operation_page(row['id']) == history
    assert {p.name: p.read_bytes() for p in registry.root.iterdir()} == snapshots
    assert path.read_bytes() == original_source
    saved = next(s for s in before['draft']['sources'] if s['name'] == 'many rows')
    assert len(saved['sample']) == saved['sample_limit'] == 5
    assert all(e['status'] == 'pending' for e in before['draft']['entries'])
    assert service.database_adapter.row_catalog(before['draft']) == []
    assert 'source.sqlite' not in json.dumps(result)


@pytest.mark.parametrize(('table', 'count'), [('small', 3), ('empty', 0)])
def test_small_and_empty_tables(preview_workspace, table, count):
    service, row, _, _ = preview_workspace
    result = preview(service, row, table)
    assert result['row_count'] == len(result['sample']) == count
    assert result['sample_limit'] == 10


@pytest.mark.parametrize('table', [None, [], 1, '', 'missing', 'many rows"; DROP TABLE small; --'])
def test_unknown_or_invalid_table_rejected(preview_workspace, table):
    service, row, _, _ = preview_workspace
    with pytest.raises(ValueError, match='registered workspace table'):
        preview(service, row, table)


@pytest.mark.parametrize('extra', [{'sql': 'SELECT 1'}, {'path': '/tmp/x'},
                                   {'source_id': 'x'}, {'limit': 100}, {'sample_limit': 1}])
def test_extra_browser_fields_rejected(preview_workspace, extra):
    service, row, _, _ = preview_workspace
    with pytest.raises(ValueError, match='action or fields'):
        preview(service, row, **extra)


@pytest.mark.parametrize('revision', [True, None, 0, '1', -1])
def test_invalid_revisions_rejected(preview_workspace, revision):
    service, row, _, _ = preview_workspace
    with pytest.raises(ValueError, match='Invalid revision'):
        preview(service, {**row, 'revision': revision})


def test_historical_and_archived_read_semantics(preview_workspace):
    service, row, _, _ = preview_workspace
    entry = row['draft']['entries'][0]
    changed = service.handle({'action': 'change', 'id': row['id'], 'revision': 1,
                              'decisions': [{'entry_id': entry['id'], 'status': 'approved',
                                             'target': 'source_only', 'note': '',
                                             'interpretation': 'Reviewed source field'}]})
    assert changed['revision'] == 2
    expected = preview(service, row)
    assert preview(service, changed) == expected
    service.store.archive(row['id'])
    assert preview(service, row) == expected
    assert preview(service, changed) == expected
    with pytest.raises(ValueError, match='Unknown workspace revision'):
        preview(service, {**row, 'revision': 99})


def test_changed_snapshot_and_rebound_metadata_fail(preview_workspace):
    service, row, registry, _ = preview_workspace
    source_id = row['draft']['database']['source_id']
    manifest = registry.root / (source_id + '.json')
    original = manifest.read_text()
    record = json.loads(original)
    record['snapshot_sha256'] = '0' * 64
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match='integrity mismatch'):
        preview(service, row)
    manifest.write_text(original)
    tampered = deepcopy(row['draft'])
    tampered['sources'][1]['row_count'] += 1
    service.store.save(row['id'], tampered, 1)
    # The store retains the revision; the adapter rejects its changed binding.
    with pytest.raises(ValueError, match='binding or schema changed'):
        preview(service, service.store.get(row['id']))


def test_source_drift_does_not_replace_registered_snapshot(preview_workspace):
    service, row, _, path = preview_workspace
    with sqlite3.connect(path) as con:
        con.execute('DELETE FROM "many rows"')
    assert preview(service, row)['row_count'] == 17


def test_corrupted_registered_bytes_fail(preview_workspace):
    service, row, registry, _ = preview_workspace
    snapshot = registry.root / (row['draft']['database']['source_id'] + '.sqlite')
    snapshot.chmod(0o600)
    snapshot.write_bytes(snapshot.read_bytes() + b'changed')
    with pytest.raises(ValueError, match='integrity mismatch'):
        preview(service, row)


def test_missing_table_field_rejected(preview_workspace):
    service, row, _, _ = preview_workspace
    with pytest.raises(ValueError, match='action or fields'):
        service.handle({'action': 'database_preview', 'id': row['id'], 'revision': 1})


def test_csv_workspace_and_disabled_registry_fail(tmp_path):
    service = WorkspaceService(tmp_path / 'workspace.sqlite')
    row = service.handle({'action': 'example', 'domain': 'commerce'})
    with pytest.raises(ValueError, match='not configured'):
        preview(service, row)
    service = WorkspaceService(tmp_path / 'other.sqlite',
                               database_registry=SQLiteSources(tmp_path / 'registry'))
    row = service.handle({'action': 'example', 'domain': 'commerce'})
    with pytest.raises(ValueError, match='Unsupported database workspace draft'):
        preview(service, row)


def test_http_preview_is_read_only_during_execution_and_keeps_origin_checks(tmp_path):
    from http.client import HTTPConnection
    from threading import Thread
    from apps.factory_lab.public_runtime import Demo
    from apps.factory_lab.public_server import make_server
    registry_root = tmp_path / 'registry'
    registry_root.mkdir()
    demo = Demo(tmp_path / 'demo')
    server = make_server(demo, 0, workspace_database_registry=registry_root)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        row = server.workspace.handle({'action': 'example_database'})
        body = {'action': 'database_preview', 'id': row['id'], 'revision': 1, 'table': 'products'}
        def request(payload, *, token=server.token, origin=None):
            connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            headers = {'Content-Type': 'application/json', 'X-CSRF-Token': token}
            if origin is not None:
                headers['Origin'] = origin
            connection.request('POST', '/api/workspace', json.dumps(payload), headers)
            response = connection.getresponse()
            status, result = response.status, json.loads(response.read())
            connection.close()
            return status, result
        with demo.lock:
            status, result = request(body)
            assert status == 200 and len(result['sample']) == 6
            assert request({'action': 'get', 'id': row['id'], 'revision': 1})[0] != 200
            assert request(body, token='invalid')[0] == 403
            assert request(body, origin='https://untrusted.example')[0] == 403
        assert server.workspace.store.get(row['id'])['revision'] == 1
        assert server.workspace.store.operation_page(row['id'])['operations'] == []
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
