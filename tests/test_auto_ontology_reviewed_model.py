"""Offline reviewed projection and optional installed native schema validation.

No model import into a catalog, embedding request, or semantic search is run.
"""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import subprocess

import pytest
import yaml

from apps.factory_lab.auto_ontology_reviewed_model import build
from apps.factory_lab.auto_ontology_bridge import _verify_upstream
from apps.factory_lab.preparation import digest
from apps.factory_lab.workspace_database import SQLiteSources
from apps.factory_lab.workspace_service import WorkspaceService


@pytest.fixture
def reviewed(tmp_path):
    source = tmp_path/'source.sqlite'
    with sqlite3.connect(source) as db:
        db.executescript('CREATE TABLE products(sku TEXT PRIMARY KEY, quantity INTEGER);'
                         'CREATE TABLE items(id INTEGER PRIMARY KEY, sku TEXT REFERENCES products(sku));'
                         "INSERT INTO products VALUES('S1',2); INSERT INTO items VALUES(1,'S1');")
    registry = SQLiteSources(tmp_path/'registry'); pack = registry.register(source)
    service = WorkspaceService(tmp_path/'workspace.sqlite', database_registry=registry)
    row = service.handle({'action': 'create_database', 'title': 'Test', 'source_id': pack['source_id'],
                          'domain': 'generic', 'metadata': {}})
    entry = next(e for e in row['draft']['entries'] if e['source']['column'] == 'quantity')
    row = service.handle({'action': 'change', 'id': row['id'], 'revision': row['revision'],
        'decisions': [{'entry_id': entry['id'], 'status': 'approved', 'target': 'source_only',
                      'note': '검토한 설명', 'interpretation': '원본에 기록된 수량이며 실제 주문 가능 재고를 보증하지 않음'}]})
    doc = {'data_layer': {'databases': [{'id': 'old-db', 'dialect': 'sqlite', 'schemas': [{
        'id': 'old-schema', 'name': 'main', 'database_name': 'old-native-database',
        'tables': [{'id': 'old-products', 'name': 'products', 'description': 'unreviewed table claim', 'pk': ['sku'],
                    'columns': [{'id': 'old-sku', 'name': 'sku', 'description': 'unreviewed sku'},
                                {'id': 'old-quantity', 'name': 'quantity', 'description': 'unreviewed quantity'}]},
                   {'id': 'old-items', 'name': 'items', 'columns': [{'id': 'old-item-id', 'name': 'id'},
                                                                {'id': 'old-item-sku', 'name': 'sku'}]}]}]}],
        'foreign_keys': [{'source_column_id': 'old-item-sku', 'target_column_id': 'old-sku'}],
        'joins': [{'source_table_id': 'old-items', 'target_table_id': 'old-products', 'join_columns': []}]},
        'semantic_layer': {'terms': [{'id': 'old-term', 'name': 'Inventory', 'represents': ['old-products'],
            'columns_attributes': [{'id': 'old-attr', 'name': 'Available stock', 'column_id': 'old-quantity',
                                   'description': 'Unreviewed availability assertion'}]}],
            'sql_attributes': {'manual': [{'id': 'old-calculation', 'sql': 'SELECT 1'}]}},
        'zones': [{'name': 'certified upstream'}]}
    raw = yaml.safe_dump(doc, sort_keys=False).encode()
    return row, raw, pack['snapshot_sha256']


def test_separate_version_only_applies_reviewed_meaning_and_retains_exclusions(reviewed):
    row, raw, sha = reviewed
    original = deepcopy(row)
    result = build(row, raw, reference_source_sha256=sha)
    assert row == original
    assert result == build(row, raw, reference_source_sha256=sha)
    receipt = result['receipt']; doc = yaml.safe_load(result['model_yaml'])
    assert receipt['status'] == 'built_not_imported_or_embedded'
    assert len(receipt['projected_field_descriptions']) == 1
    assert len(receipt['unapplied_fields']) == 3
    tables = doc['data_layer']['databases'][0]['schemas'][0]['tables']
    products = next(t for t in tables if t['name'] == 'products')
    assert products['id'] != 'old-products' and products['pk'] == ['sku']
    columns = {c['name']: c for c in products['columns']}
    assert columns['sku']['description'] == ''
    text = receipt['projected_field_descriptions'][0]['interpretation']
    assert columns['quantity']['description'] == text
    attribute = doc['semantic_layer']['terms'][0]['columns_attributes'][0]
    assert attribute['description'] == text and attribute['column_id'] == columns['quantity']['id']
    assert doc['semantic_layer']['sql_attributes']['manual'] == []
    assert doc['data_layer']['joins'] == [] and len(doc['data_layer']['foreign_keys']) == 1
    assert 'old-calculation' in json.dumps(receipt['excluded_semantics'])
    assert 'old-calculation' not in result['model_yaml'].decode()
    assert 'certified upstream' in json.dumps(receipt['excluded_semantics'])


@pytest.mark.parametrize('change', ['source', 'digest', 'unknown', 'reference', 'columns', 'composite'])
def test_ambiguous_or_changed_inputs_are_rejected(reviewed, change):
    row, raw, sha = reviewed
    doc = yaml.safe_load(raw)
    if change == 'source': sha = 'f'*64
    elif change == 'digest': row['draft']['metadata']['changed'] = True
    elif change == 'unknown': doc['data_layer']['databases'][0]['certified'] = True
    elif change == 'reference': doc['data_layer']['foreign_keys'][0]['target_column_id'] = 'missing'
    elif change == 'columns': doc['data_layer']['databases'][0]['schemas'][0]['tables'][0]['columns'].pop()
    else:
        row['draft']['sources'][0]['foreign_keys'] = [{'seq': 1}]
        row['digest'] = digest(row['draft'])
    with pytest.raises(ValueError):
        build(row, yaml.safe_dump(doc).encode(), reference_source_sha256=sha)


def test_review_change_creates_a_different_native_identity(reviewed):
    row, raw, sha = reviewed
    before = build(row, raw, reference_source_sha256=sha)
    entry = next(e for e in row['draft']['entries'] if e['status'] == 'approved')
    entry['interpretation'] = '수정된 필드 의미'
    row['revision'] += 1; row['digest'] = digest(row['draft'])
    after = build(row, raw, reference_source_sha256=sha)
    assert before['receipt']['database_name'] != after['receipt']['database_name']
    assert before['receipt']['model_sha256'] != after['receipt']['model_sha256']


def test_generated_document_validates_with_actual_installed_native_schema(reviewed, tmp_path):
    root = Path(__file__).resolve().parents[1]
    upstream = root/'_workspace/extensions-20261119/upstream/auto-ontology'
    python = root/'_workspace/extensions-20261119/auto-venv/bin/python'
    if not python.is_file(): pytest.skip('Optional pinned native installation unavailable')
    _verify_upstream(upstream)
    row, raw, sha = reviewed
    result = build(row, raw, reference_source_sha256=sha)
    model = tmp_path/'model.yaml'; model.write_bytes(result['model_yaml'])
    program = '''import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
def deny(event,args):
 if event=='socket.connect': raise PermissionError('Offline schema probe forbids network')
sys.addaudithook(deny)
import yaml
from auto_ontology.server.model_interchange.schemas import AutoOntologyModelDocument
doc=AutoOntologyModelDocument.model_validate(yaml.safe_load(Path(sys.argv[2]).read_text()))
assert len(doc.data_layer.databases)==1
assert len(doc.semantic_layer.terms)==1
assert len(doc.semantic_layer.terms[0].columns_attributes)==1
print(json.dumps({'native_schema_validated':True,'catalog_imported':False,'embeddings':False}))
'''
    completed = subprocess.run([str(python), '-I', '-c', program, str(upstream), str(model)],
        env={'PATH': '/usr/bin:/bin', 'PYTHON_DOTENV_DISABLED': '1', 'PYTHONNOUSERSITE': '1'},
        capture_output=True, text=True, timeout=30)
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout)['native_schema_validated']


def test_blank_approved_description_remains_blank_in_native_projection(reviewed):
    row, raw, sha = reviewed
    entry = next(e for e in row['draft']['entries'] if e['status'] == 'approved')
    entry['interpretation'] = ''
    row['digest'] = digest(row['draft'])
    result = build(row, raw, reference_source_sha256=sha)
    doc = yaml.safe_load(result['model_yaml'])
    columns = doc['data_layer']['databases'][0]['schemas'][0]['tables']
    quantity = next(c for t in columns for c in t['columns'] if c['name'] == 'quantity')
    assert quantity['description'] == ''
    assert doc['semantic_layer']['terms'][0]['columns_attributes'][0]['description'] == ''
