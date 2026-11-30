"""Reviewed bridge lifecycle uses a fake child, never a paid native import."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import pytest

from test_auto_ontology_reviewed_model import reviewed
from apps.factory_lab import auto_ontology_bridge as bridge
from apps.factory_lab.workspace_database import SQLiteSources


@pytest.fixture
def configured(reviewed, tmp_path, monkeypatch):
    row, raw, sha = reviewed
    registry = SQLiteSources(tmp_path/'registry')
    expected = {'workspace_id': row['id'], 'revision': row['revision'],
                'draft_digest': row['digest'], 'source_sha256': sha}
    current = deepcopy(expected)
    child = tmp_path/'fake-import.py'
    child.write_text('''import json,sys
from pathlib import Path
r=json.load(sys.stdin);p=Path(r['folder']);receipt=json.loads((p/'receipt.json').read_text())
plan=json.loads((p/'reviewed-plan.json').read_text())
assert r['mode']=='reviewed'
assert Path(r['snapshot']).stem==plan['database_name']
(p/'fake-started').write_text('fake child, not native import')
(p/'native-export.yaml').write_bytes((p/'reviewed-model.yaml').read_bytes())
receipt['stages']=[{'stage':'fake_native_import_for_software_test','status':'returned'}]
(p/'receipt.json').write_text(json.dumps(receipt))
''')
    real = subprocess.Popen
    def spawn(command, **kwargs):
        return real([sys.executable, str(child)], **kwargs)
    monkeypatch.setattr(bridge.subprocess, 'Popen', spawn)
    monkeypatch.setattr(bridge, '_verify_upstream', lambda root: None)
    options = {'output_root': tmp_path/'runs', 'upstream_root': tmp_path,
        'python_executable': sys.executable, 'current_review': lambda: deepcopy(current),
        'operator_config': {'postgres': {'host': '127.0.0.1', 'port': 5432, 'user': 'test',
                                       'password': 'not-public-secret', 'database': 'test'},
            'gateway': {'endpoint': 'http://127.0.0.1:12345/v1', 'token': 'not-public-token',
                        'chat_model': 'test', 'embedding_model': 'test'},
            'request_id': 'test', 'reservation_id': 'test'}}
    return row, raw, registry, current, options, child


def test_actual_reviewed_supervisor_with_fake_child_preserves_version_and_base(configured):
    row, raw, registry, current, options, child = configured
    receipt = bridge.invoke_reviewed(registry, row, raw, **options)
    assert receipt['status'] == 'returned_requires_review', receipt
    assert receipt['format'] == 'auto-ontology-reviewed-invocation-1'
    assert receipt['mode'] == 'reviewed'
    assert receipt['review_binding'] == current
    assert receipt['local_preflight']['cell_values_materialized'] is False
    assert receipt['upstream_profiling']['status'] == 'not_requested'
    folder = options['output_root']/receipt['invocation_id']
    assert (folder/'base-native-export.yaml').read_bytes() == raw
    assert (folder/'fake-started').is_file()
    assert len(list(folder.glob('*.sqlite'))) == 1
    assert 'not-public' not in json.dumps(receipt)
    # A successful fake subprocess is explicitly not a native readiness proof.
    assert receipt['semantic_status'] == 'not_imported'
    assert receipt['stages'][0]['stage'] == 'fake_native_import_for_software_test'


@pytest.mark.parametrize('mode', ['cancelled', 'changed', 'timed_out'])
def test_reviewed_import_supervisor_cancels_changed_and_timed_out_children(configured, mode):
    row, raw, registry, current, options, child = configured
    child.write_text('import json,sys,time\nfrom pathlib import Path\nr=json.load(sys.stdin)\nPath(r["folder"],"fake-started").write_text("yes")\ntime.sleep(20)\n')
    def started(): return bool(list(options['output_root'].glob('*/fake-started')))
    if mode == 'cancelled': options['cancel'] = started
    elif mode == 'changed':
        def read_current():
            value = deepcopy(current)
            if started(): value['revision'] += 1
            return value
        options['current_review'] = read_current
    else: options['limits'] = bridge.BridgeLimits(timeout_seconds=1)
    receipt = bridge.invoke_reviewed(registry, row, raw, **options)
    assert receipt['status'] == {'cancelled': 'cancelled', 'changed': 'review_changed',
                                 'timed_out': 'timed_out'}[mode]
    assert receipt['returncode'] != 0
    assert receipt['semantic_status'] == 'not_imported'


def test_prelaunch_stale_review_never_starts_child(configured):
    row, raw, registry, current, options, child = configured
    current['revision'] += 1
    receipt = bridge.invoke_reviewed(registry, row, raw, **options)
    assert receipt['status'] == 'rejected_or_launch_failed'
    assert not list(options['output_root'].glob('*/fake-started'))


def test_installed_visibility_code_with_fake_native_retriever(reviewed, tmp_path):
    """Actual native schema and adapter with fake retrieval, socket denied."""
    from apps.factory_lab.auto_ontology_reviewed_model import build
    row, raw, sha = reviewed
    root = Path(__file__).resolve().parents[1]
    native = root/'_workspace/extensions-20261119/upstream/auto-ontology'
    python = root/'_workspace/extensions-20261119/auto-venv/bin/python'
    if not python.is_file(): pytest.skip('Optional pinned native installation unavailable')
    bridge._verify_upstream(native)
    built = build(row, raw, reference_source_sha256=sha)
    folder = tmp_path/'visibility';folder.mkdir()
    (folder/'reviewed-plan.json').write_text(json.dumps(built['receipt']))
    (folder/'native-export.yaml').write_bytes(built['model_yaml'])
    program = '''import sys,json
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,sys.argv[1]);sys.path.insert(0,sys.argv[2])
def deny(event,args):
 if event=='socket.connect':raise PermissionError('Offline visibility probe forbids network')
sys.addaudithook(deny)
import dotenv
dotenv.load_dotenv=lambda *a,**kw:False
import auto_ontology.utils.retriever as native
mode='ok'
class FakeRetriever:
 vdb=SimpleNamespace(metadata_filter_format='dict')
 def query(self,text,top_k,vdb_kwargs):
  assert top_k==1
  if mode=='empty':return []
  metadata=dict(vdb_kwargs['where'])
  if mode=='wrong_id':metadata['id']='wrong'
  return [{'text': 'wrong text' if mode=='wrong_text' else text,'metadata':metadata,'_distance':0.0}]
native.get_semantic_objects_retriever=lambda:FakeRetriever()
native.close_retrievers=lambda:None
from apps.factory_lab.auto_ontology_reviewed_visibility import verify
r=verify(Path(sys.argv[3]));assert r['checked_fields']==1
for mode in ['empty','wrong_id','wrong_text']:
 try:verify(Path(sys.argv[3]))
 except ValueError:pass
 else:raise AssertionError('Invalid visibility accepted')
 assert json.loads(Path(sys.argv[3],'reviewed-visibility.json').read_text())['status']=='failed'
print(json.dumps(r))
'''
    completed = subprocess.run([str(python), '-I', '-c', program, str(root), str(native), str(folder)],
        env={'PATH': '/usr/bin:/bin', 'PYTHON_DOTENV_DISABLED': '1', 'PYTHONNOUSERSITE': '1'},
        capture_output=True, text=True, timeout=30)
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout)['status'] == 'verified'
