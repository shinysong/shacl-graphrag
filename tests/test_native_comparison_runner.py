"""Paired runner over actual durable services with scripted model/native seams.

No actual NVIDIA worker, provider request, paid ledger or QA-effect measurement.
"""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import sqlite3

import pytest

from scripts.run_native_comparison import AdmissionDenied, load_schedule, run, sha
from scripts.prepare_native_comparison import ARMS, KINDS
from apps.factory_lab.auto_ontology_bridge import UPSTREAM_COMMIT
from apps.factory_lab.question_source_context import fingerprint
from apps.factory_lab.workspace_database import SQLiteSources
from apps.factory_lab.workspace_service import WorkspaceService


class ScriptedGateway:
    config = {'model': 'scripted-not-a-provider', 'provider': 'offline'}
    def __init__(self): self.inputs=[]
    def call(self, operation_id, messages):
        self.inputs.append(deepcopy(messages))
        if messages[0]['content'].startswith('Answer using only'):
            result={'answer':'Scripted source overview', 'citations':['e1'], 'unresolved':[]}
        else:
            result={'calls':[{'tool':'explore_repository','arguments':{'action':'overview'}}], 'unresolved':[]}
        return {'content':json.dumps(result)}


class ScriptedNative:
    def __init__(self): self.inputs=[]; self.fail=False
    def prepare(self,row):
        return {'binding':{'workspace_id':row['id'],'revision':row['revision'], 'draft_digest':row['digest'],
            'source_sha256':row['draft']['database']['snapshot_sha256'], 'semantic_sha256':'a'*64,
            'access_scope_sha256':'b'*64},'meaning_application':'native_catalog_only','limitations':['Scripted backend only']}
    def run(self,**kw):
        self.inputs.append(deepcopy({k:v for k,v in kw.items() if k in ('question','shared_context')}))
        if self.fail: raise RuntimeError('Private fake upstream failure')
        return {'status':'returned','invocation_id':'scripted','returncode':0,
            'result':{'format':'auto-ontology-native-question-1','binding':kw['context']['binding'],
                'upstream_commit':UPSTREAM_COMMIT,'status':'accepted_not_run',
                'answer':{'response':'Accepted only; not executed'},'sql_executions':[],
                'shared_source_context_sha256':fingerprint(kw['shared_context'])}}


@pytest.fixture
def scenario(tmp_path):
    reg=SQLiteSources(tmp_path/'registry')
    services={}; bindings={};slots=[]
    prepared=tmp_path/'prepared'; (prepared/'packets').mkdir(parents=True)
    for i in range(3):
        domain=f'domain-{i}'
        source=tmp_path/f'source-{i}.sqlite'
        with sqlite3.connect(source) as con:
            con.execute('CREATE TABLE records(id INTEGER PRIMARY KEY, quantity INTEGER)')
            con.execute('INSERT INTO records VALUES(1,7)')
        registered=reg.register(source)
        context={'domain':domain,'source_sha256':registered['snapshot_sha256'],'source_file':'private fixture',
            'origin':'authored test only','tables':[],'documents':[],'scope':'shared fixture'}
        service=WorkspaceService(tmp_path/f'workspace-{i}.sqlite',database_registry=reg,
            question_gateway=ScriptedGateway(),native_questions=ScriptedNative(),
            question_source_context=lambda row, c=deepcopy(context):deepcopy(c))
        row=service.handle({'action':'create_database','source_id':registered['source_id'],
            'title':domain,'domain':'generic','metadata':{}})
        bindings[domain]={'workspace_id':row['id'],'revision':row['revision'],'draft_digest':row['digest'],'source':registered}
        services[domain]=service
        for j,kind in enumerate(sorted(KINDS)):
            qid=f'{domain}-q{j}'
            packet={'question':'Describe this source.','shared_source_context':context}
            raw=json.dumps(packet).encode(); (prepared/'packets'/f'{qid}.json').write_bytes(raw)
            for arm in ARMS:
                slots.append({'episode_id':qid+'--'+arm,'question_id':qid,'domain':domain,'kind':kind,
                    'arm':arm,'runtime_packet':f'packets/{qid}.json','runtime_packet_sha256':sha(raw),
                    'status':'unexecuted','attempts':[],'answer':None})
    (prepared/'preparation.json').write_text(json.dumps({'format':'native-comparison-preparation-1',
        'planned_episodes':36,'executed_episodes':0,'rubric_opened':False,'episodes':slots,'runtime_questions_sha256':'c'*64}))
    # If runtime tries to load this as JSON, it fails. Never passed to services.
    (prepared/'posthoc-rubric.json').write_text('DO_NOT_READ_GOLD_CANARY')
    @contextmanager
    def scope(key,engine):
        assert len(key)==64 and engine in ('fixed','auto-ontology')
        yield {'scope':'scripted software fixture; no actual model cost'}
    return prepared,bindings,services,tmp_path/'out',scope


def test_all36_use_real_durable_handlers_and_same_context(scenario):
    prepared,bindings,services,out,scope=scenario
    result=run(prepared,bindings,services,out,episode_scope=scope)
    assert result['status']=='finished_attempts'
    assert result['handler_calls']==36
    assert all(e['status']=='completed' for e in result['episodes'])
    assert len({a['attempts'][0]['request_key'] for a in result['episodes']})==36
    native=[e for e in result['episodes'] if e['arm']=='auto-ontology-native']
    assert all(e['native_status']=='accepted_not_run' for e in native)
    assert all(e['answer']=={'response':'Accepted only; not executed'} for e in native)
    for domain,service in services.items():
        assert len(service.native_questions.inputs)==6
        assert len(service.question_gateway.inputs)==12
        expected=service.question_source_context(None)
        assert all(x['shared_context']==expected for x in service.native_questions.inputs)
        for messages in service.question_gateway.inputs:
            packet=json.loads(messages[-1]['content'])
            assert packet['shared_source_context']==expected
            assert 'kind' not in packet and 'question_id' not in packet
            assert 'DO_NOT_READ_GOLD_CANARY' not in json.dumps(messages)
    assert [e['arm'] for e in result['episodes'][:4]]==[ARMS[0],ARMS[1],ARMS[1],ARMS[0]]
    with pytest.raises(FileExistsError): run(prepared,bindings,services,out,episode_scope=scope)


def test_bad_packet_refused_before_any_scope_or_handler(scenario):
    prepared,bindings,services,out,scope=scenario
    packet=next((prepared/'packets').glob('*.json'));packet.write_text('{}')
    with pytest.raises(ValueError,match='bytes changed'):run(prepared,bindings,services,out,episode_scope=scope)
    assert not out.exists()
    assert not any(s.question_gateway.inputs or s.native_questions.inputs for s in services.values())


def test_wrong_bound_context_stops_before_calls_and_preserves_allslots(scenario):
    prepared,bindings,services,out,scope=scenario
    services['domain-0'].question_source_context=lambda row:None
    with pytest.raises(ValueError,match='version mismatch'):run(prepared,bindings,services,out,episode_scope=scope)
    result=json.loads((out/'run.json').read_text())
    assert result['handler_calls']==0 and len(result['episodes'])==36
    assert all(e['status']=='not_started' for e in result['episodes'])


def test_failure_remains_in_denominator_and_no_retry(scenario):
    prepared,bindings,services,out,scope=scenario
    services['domain-0'].native_questions.fail=True
    result=run(prepared,bindings,services,out,episode_scope=scope)
    assert len(result['episodes'])==36 and result['handler_calls']==36
    failed=[e for e in result['episodes'] if e['status']=='failed']
    assert len(failed)==6
    assert len(services['domain-0'].native_questions.inputs)==6
    assert all(len(e['attempts'])==1 for e in result['episodes'])
    assert all((out/e['episode_id']/'response.json').exists() for e in failed)


def test_stop_preserves_unstarted_slots(scenario):
    prepared,bindings,services,out,scope=scenario
    checks=[]
    def stop(): checks.append(1);return len(checks)>2
    result=run(prepared,bindings,services,out,episode_scope=scope,stop=stop)
    assert result['status']=='stopped' and result['handler_calls']==2
    assert sum(e['status']=='not_started' for e in result['episodes'])==34


def test_scope_denial_is_not_an_answer_or_call(scenario):
    prepared,bindings,services,out,scope=scenario
    @contextmanager
    def denied(key,engine): raise AdmissionDenied('Budget denied');yield
    result=run(prepared,bindings,services,out,episode_scope=denied)
    assert result['handler_calls']==0
    assert len(result['episodes'])==36 and result['status']=='admission_stopped'
    assert result['episodes'][0]['status']=='not_admitted'
    assert sum(e['status']=='not_started' for e in result['episodes'])==35
    assert not any(s.question_gateway.inputs or s.native_questions.inputs for s in services.values())


def test_scope_exit_denial_preserves_returned_operation_and_stops(scenario):
    prepared,bindings,services,out,scope=scenario
    @contextmanager
    def exit_denied(key,engine):
        yield {'fixture':'no provider'}
        raise AdmissionDenied('Stop after handler')
    result=run(prepared,bindings,services,out,episode_scope=exit_denied)
    first=result['episodes'][0]
    assert result['handler_calls']==1 and result['status']=='admission_stopped'
    assert first['status']=='failed_after_handler' and first['operation_state']=='completed'
    assert first['operation_id'] and (out/first['episode_id']/'response.json').exists()
    assert sum(e['status']=='not_started' for e in result['episodes'])==35


def test_handler_denial_is_post_admission_and_stops(scenario):
    prepared,bindings,services,out,scope=scenario
    from unittest.mock import patch
    with patch.object(services['domain-0'],'handle',side_effect=AdmissionDenied('Denied inside handler')):
        result=run(prepared,bindings,services,out,episode_scope=scope)
    assert result['handler_calls']==1 and result['status']=='admission_stopped'
    assert result['episodes'][0]['status']=='failed_after_handler'
    assert sum(e['status']=='not_started' for e in result['episodes'])==35


def test_cancel_before_context_is_retained_with_unconfirmed_delivery(scenario):
    prepared,bindings,services,out,scope=scenario
    from unittest.mock import patch
    original=services['domain-0'].handle
    def cancelled(body):
        if body.get('action')=='ask':
            return {'reused':False,'operation':{'id':'cancelled-fixture','state':'cancelled','result':{}}}
        return original(body)
    with patch.object(services['domain-0'],'handle',side_effect=cancelled):
        result=run(prepared,bindings,services,out,episode_scope=scope)
    cancelled=[e for e in result['episodes'] if e['domain']=='domain-0']
    assert len(cancelled)==12 and all(e['status']=='cancelled' for e in cancelled)
    assert all(e['context_delivery']=='unconfirmed' for e in cancelled)
