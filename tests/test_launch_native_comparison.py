"""Injected offline launcher seams: no real Docker, upstream, cloud or provider."""
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time

import pytest

from scripts import launch_native_comparison as launch
from apps.factory_lab.auto_ontology_bridge import BridgeLimits
from apps.factory_lab.auto_ontology_semantic_cli import CHAT, EMBED
from apps.factory_lab.extension_gateway import Config, Model, Response
from tests.test_native_comparison_campaign import inputs  # Authored SQLite only.


def put(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value));path.chmod(0o600)


class FakeDocker:
    """No subprocess execution; retains explicit injected command outcomes."""
    def __init__(self,fail=None):
        self.calls=[];self.cid='c'*64;self.exists=False;self.fail=fail
    def __call__(self,argv,**kwargs):
        assert argv[:3]==['docker','--host','unix:///var/run/docker.sock']
        assert set(kwargs['env'])=={'PATH','LANG'}
        argv=['docker',*argv[3:]]
        self.calls.append(argv)
        output=b'';rc=0
        if argv[:2]==['docker','run']:
            self.name=argv[argv.index('--name')+1]
            self.label=argv[argv.index('--label')+1].split('=',1)[1]
            self.exists=True
            if self.fail=='run_timeout':raise subprocess.TimeoutExpired(argv,1,stderr=b'offline creation timeout')
            output=self.cid.encode()
        elif argv[:2]==['docker','inspect']:
            output=(('/'+self.name) if argv[3]=='{{.Name}}' else self.label).encode()
        elif argv[:3]==['docker','ps','-aq']:
            wanted=argv[-1]
            if self.exists and (wanted.startswith('label=') or wanted.startswith('id=')):
                output=self.cid.encode()
        elif argv[:2]==['docker','logs'] and self.fail=='logs':
            rc=1
        elif argv[:2]==['docker','rm']:self.exists=False
        return subprocess.CompletedProcess(argv,rc,output,b'OFFLINE command fixture')


class FakeFactory:
    """No actual index or QA. Verifies shared real offline owner wiring only."""
    instances=[]
    fail=False
    def __init__(self,output,owner,**kwargs):
        self.output,self.owner,self.kwargs=output,owner,kwargs
        self.index_calls=self.run_calls=0
        self.instances.append(self)
    def index(self):
        self.index_calls+=1
        if self.fail:raise RuntimeError('Injected index failure; zero real upstream work')
    def run(self):
        self.run_calls+=1
        return {'status':'finished_attempts','handler_calls':0,'test_scope':'FAKE no actual questions'}


@pytest.fixture
def configured(inputs,tmp_path,monkeypatch):
    prep,work,catalogs,out=inputs
    private=tmp_path/'campaigns'
    monkeypatch.setattr(launch,'PRIVATE',private);monkeypatch.setattr(launch,'CATALOG',catalogs)
    pg={'host':'127.0.0.1','port':55439,'user':'offline','password':'offline-not-real','database':'offline'}
    put(catalogs/'catalog-operator.json',{'postgres':pg})
    env=catalogs/'postgres.env';env.write_text('POSTGRES_USER=offline\nPOSTGRES_DB=offline\nPOSTGRES_PASSWORD=offline-not-real\n');env.chmod(0o600)
    data=catalogs/'data';data.mkdir(mode=0o700);(data/'PG_VERSION').write_text('17')
    cred=private/'credentials/offline-token';cred.parent.mkdir(parents=True);cred.write_text('offline-test-not-real');cred.chmod(0o600)
    now=time.time();deadline=int(now)+180
    models=(Model(CHAT,'google/gemini-3.8-flash','chat','google-ai-studio',1,1,100,20,'offline verified fixture',1000,100),
            Model(EMBED,'openai/text-embedding-3-large','embedding','openai',1,0,100,0,'offline verified fixture',1000,0))
    cfg=Config(models,10,1000,100000,deadline,1,10000,100000,chat_attempt_cap=6,
               embedding_attempt_cap=4,reservation_accounting='settled',required_temperature=0)
    budget={'format':'auto-ontology-semantic-budget-3','config':asdict(cfg),
            'wall_timeout_seconds':180,'bridge_limits':asdict(BridgeLimits(timeout_seconds=90))}
    budget['config']['models']=[asdict(m) for m in models]
    binding={'preparation_sha256':launch.sha(prep/'preparation.json'),
        'workspaces_sha256':launch.sha(work/'workspaces.json'),
        'catalog_result_sha256':launch.sha(catalogs/'result.json'),
        'catalog_config_sha256':launch.sha(catalogs/'catalog-operator.json'),
        'postgres_env_sha256':launch.sha(env),'upstream_identity':{'test_scope':'FAKE pinned upstream'}}
    scope='native-comparison-'+'a'*32
    approved={'format':'native-comparison-approval-1','scope_id':scope,
        'expires':datetime.fromtimestamp(deadline,timezone.utc).isoformat(),'retry':'none',
        'code_sha256':launch.code_identity(),'review_job':str(tmp_path/'FAKE-review'),
        'required_checks':sorted(launch.REQUIRED_CHECKS),'inputs':binding,'budget':budget,
        'episode_policy':{'chat_calls':3,'chat_output_tokens':30,'embedding_texts':3,'request_bytes':10000,'wall_seconds':10},
        'chat_max_tokens':10,'question_limits':asdict(launch.QuestionLimits())}
    auth=tmp_path/'OFFLINE-TEST-approval.json';put(auth,approved)
    docker=FakeDocker();sent=[]
    def transport(route,body,*args):
        sent.append(route)
        return Response(200,b'{"choices":[],"usage":{"cost":0}}')
    FakeFactory.instances=[];FakeFactory.fail=False
    kwargs=dict(approval_file=auth,confirmed_scope=scope,prepared_dir=prep,workspace_root=work,
        upstream_root=tmp_path/'FAKE-upstream',python_executable=Path('/usr/bin/python3'),credential_file=cred,
        command_runner=docker,transport=transport,factory_class=FakeFactory,
        gate_validator=lambda *args:{'job_id':'FAKE independent gate','packet_sha256':'b'*64},
        upstream_validator=lambda *args:binding['upstream_identity'],port_probe=lambda:None)
    return kwargs,approved,docker,sent,private/scope


def test_explicit_fake_execution_shares_one_private_owner_and_cleans(configured):
    kwargs,approved,docker,sent,out=configured
    result=launch.launch(**kwargs)
    assert result['status']=='finished_attempts' and result['handler_calls']==0
    instance=FakeFactory.instances[0]
    assert instance.owner.ledger==out/'campaign.sqlite'
    assert instance.index_calls==instance.run_calls==1 and sent==[]
    assert instance.kwargs['importer'].func is launch.factory.invoke_reviewed
    assert asdict(instance.kwargs['importer'].keywords['limits'])==approved['budget']['bridge_limits']
    assert not docker.exists
    run=next(a for a in docker.calls if a[:2]==['docker','run'])
    assert '--pull=never' in run and launch.IMAGE in run
    assert run[run.index('--entrypoint')+1]=='postgres'
    assert run[run.index('--user')+1]==str((launch.CATALOG/'data').stat().st_uid)+':'+str((launch.CATALOG/'data').stat().st_gid)
    assert run[run.index(launch.IMAGE)+1:]==['-D','/var/lib/postgresql/data','-c','listen_addresses=*','-c','port=5432']
    assert '--env-file' not in run
    assert run[run.index('--publish')+1]=='127.0.0.1:55439:5432'
    assert run[run.index('--memory')+1]=='256m' and run[run.index('--cpus')+1]=='1'
    assert not any('migrate' in x or 'alembic' in x or 'CREATE' in x for a in docker.calls for x in a)
    for p in out.glob('*.json'):
        assert 'offline-not-real' not in p.read_text() and 'offline-test-not-real' not in p.read_text()
    with pytest.raises(FileExistsError):launch.launch(**kwargs)
    assert len(FakeFactory.instances)==1


@pytest.mark.parametrize('change',['cap','chat','embedding','usd','temperature','expiry','retry','code','billing','input'])
def test_invalid_scope_declines_before_commands_or_owner(configured,change):
    kwargs,approved,docker,sent,out=configured
    cfg=approved['budget']['config']
    if change=='cap':cfg['call_cap']=801
    elif change=='chat':cfg['chat_attempt_cap']=217;cfg['call_cap']=300
    elif change=='embedding':cfg['embedding_attempt_cap']=585;cfg['call_cap']=600
    elif change=='usd':cfg['total_nanodollars']=2_000_000_001
    elif change=='temperature':cfg['required_temperature']=1
    elif change=='expiry':approved['expires']='2000-01-01T00:00:00Z'
    elif change=='retry':approved['retry']='automatic'
    elif change=='code':approved['code_sha256']='0'*64
    elif change=='billing':cfg['models'][0]['billing_output_tokens']=0
    else:approved['inputs']['preparation_sha256']='0'*64
    put(kwargs['approval_file'],approved)
    with pytest.raises(ValueError):launch.launch(**kwargs)
    assert docker.calls==[] and sent==[] and not out.exists()


def test_gate_refusal_before_preflight_owner_or_services(configured):
    kwargs,approved,docker,sent,out=configured
    def denied(*args):raise ValueError('Injected independent review blocker')
    kwargs['gate_validator']=denied
    with pytest.raises(ValueError):launch.launch(**kwargs)
    assert docker.calls==[] and not out.exists()


@pytest.mark.parametrize('failure',['index','logs','run_timeout','log_write','close_owner'])
def test_failure_paths_close_owner_and_remove_exact_owned_container(configured,monkeypatch,failure):
    kwargs,approved,docker,sent,out=configured
    if failure=='index':FakeFactory.fail=True
    if failure in ('logs','run_timeout'):docker.fail=failure
    closed=[];original_close=launch.NoRetryGateway.close
    def close(owner):
        closed.append(owner.ledger);original_close(owner)
        if failure=='close_owner':raise OSError('Injected owner close log failure')
    monkeypatch.setattr(launch.NoRetryGateway,'close',close)
    if failure=='log_write':
        write=Path.write_bytes
        def failing(path,*args,**kw):
            if path.name.startswith('command-'):raise OSError('Injected log filesystem failure')
            return write(path,*args,**kw)
        monkeypatch.setattr(Path,'write_bytes',failing)
    if failure in ('index','run_timeout'):
        with pytest.raises((RuntimeError,subprocess.TimeoutExpired)):launch.launch(**kwargs)
    else:launch.launch(**kwargs)
    assert not docker.exists and sent==[]
    mutations=[a for a in docker.calls if a[:2] in (['docker','stop'],['docker','rm'])]
    assert len(mutations)==2 and all(a[-1]==docker.cid for a in mutations)
    assert (out/'cleanup.json').exists()
    assert (launch.CATALOG/'data/PG_VERSION').read_text()=='17'
    if failure!='run_timeout':assert closed and closed[0]==out/'campaign.sqlite'
    if failure=='index':assert FakeFactory.instances[0].run_calls==0
    if failure=='log_write':assert launch.read_json(out/'launch.json')['command_log_errors']


def test_gate_checks_independence_and_exact_code_marker(tmp_path,monkeypatch):
    state={'job_id':'FAKE','packet_sha256':'b'*64,'coordinator_agent_id':'main',
           'steps':{'methods':{'agent_id':'review-1'},'implementation':{'agent_id':'review-2'}}}
    packet={'task':{'checks':sorted(launch.REQUIRED_CHECKS)},'contexts':{'fixture':'native-comparison-code-sha256='+'a'*64+'\nnative-comparison-envelope-sha256='+'d'*64}}
    monkeypatch.setattr(launch.research_ops,'frozen',lambda *a:(state,packet))
    monkeypatch.setattr(launch.research_ops,'evidence_for',lambda *a:None)
    assert launch.gate(tmp_path,'a'*64,sorted(launch.REQUIRED_CHECKS),'d'*64)['job_id']=='FAKE'
    state['steps']['implementation']['agent_id']='review-1'
    with pytest.raises(ValueError,match='Independent'):launch.gate(tmp_path,'a'*64,sorted(launch.REQUIRED_CHECKS),'d'*64)
    state['steps']['implementation']['agent_id']='review-2'
    with pytest.raises(ValueError,match='does not bind'):launch.gate(tmp_path,'c'*64,sorted(launch.REQUIRED_CHECKS),'d'*64)


@pytest.mark.parametrize('change',['two_hours','model','provider','policy','output','checks'])
def test_reviewed_selection_and_episode_ceilings(configured,change):
    kwargs,approved,docker,sent,out=configured
    if change=='two_hours':
        deadline=int(time.time())+7201
        approved['expires']=datetime.fromtimestamp(deadline,timezone.utc).isoformat()
        approved['budget']['config']['deadline_epoch']=deadline
    elif change=='model':approved['budget']['config']['models'][0]['actual_id']='other/model'
    elif change=='provider':approved['budget']['config']['models'][0]['provider']='other-provider'
    elif change=='policy':approved['episode_policy']['chat_calls']=9
    elif change=='output':approved['chat_max_tokens']=8193
    else:approved['required_checks']=[launch.CHECK]
    put(kwargs['approval_file'],approved)
    with pytest.raises(ValueError):launch.launch(**kwargs)
    assert not docker.calls and not out.exists()


def test_cleanup_refuses_unverified_container_ownership(configured):
    kwargs,approved,docker,sent,out=configured
    original=docker.__call__
    def mismatched(argv,**kw):
        reply=original(argv,**kw)
        normalized=['docker',*argv[3:]]
        if normalized[:2]==['docker','inspect'] and '.Config.Labels' in normalized[3]:
            return subprocess.CompletedProcess(argv,0,b'OTHER-owner',b'')
        return reply
    kwargs['command_runner']=mismatched
    assert launch.launch(**kwargs)['status']=='cleanup_failed'
    assert docker.exists  # Injected fake only: no real container was created.
    assert not any(a[:2] in (['docker','stop'],['docker','rm']) for a in docker.calls)
    assert launch.read_json(out/'cleanup.json')['state']=='ownership_unverified_no_mutation'


def test_budget_envelope_is_bound_in_gate_and_missing_checks_refused(tmp_path,monkeypatch):
    state={'job_id':'FAKE','packet_sha256':'b'*64,'coordinator_agent_id':'main',
        'steps':{'methods':{'agent_id':'review-1'},'implementation':{'agent_id':'review-2'}}}
    packet={'task':{'checks':sorted(launch.REQUIRED_CHECKS)},'contexts':{'fixture':
        'native-comparison-code-sha256='+'a'*64+'\nnative-comparison-envelope-sha256='+'d'*64}}
    monkeypatch.setattr(launch.research_ops,'frozen',lambda *a:(state,packet))
    monkeypatch.setattr(launch.research_ops,'evidence_for',lambda *a:None)
    with pytest.raises(ValueError,match='budget and inputs'):
        launch.gate(tmp_path,'a'*64,sorted(launch.REQUIRED_CHECKS),'e'*64)
    packet['task']['checks']=[launch.CHECK]
    with pytest.raises(ValueError,match='launcher checks'):
        launch.gate(tmp_path,'a'*64,sorted(launch.REQUIRED_CHECKS),'d'*64)


def test_unconfirmed_creation_keeps_label_without_false_cleanup_claim(configured):
    kwargs,approved,docker,sent,out=configured
    original=docker.__call__
    def unconfirmed(argv,**kw):
        if argv[3:5]==['run','-d']:
            raise subprocess.TimeoutExpired(argv,1,stderr=b'OFFLINE unknown creation')
        return original(argv,**kw)
    kwargs['command_runner']=unconfirmed
    with pytest.raises(subprocess.TimeoutExpired):launch.launch(**kwargs)
    ownership=launch.read_json(out/'ownership.json')
    assert ownership['container_id'] is None and ownership['label']
    assert launch.read_json(out/'cleanup.json')['state']=='creation_unconfirmed_inspect_saved_owned_label'
    assert launch.read_json(out/'launch.json')['status']=='cleanup_failed'
    assert not FakeFactory.instances and sent==[]


def test_host_cannot_traverse_pg_version_direct_server_uses_inode_owner(configured,monkeypatch):
    """Server-owned inode stat succeeds while every PG_VERSION access is denied."""
    kwargs,approved,docker,sent,out=configured
    data=launch.CATALOG/'data';version=data/'PG_VERSION'
    original_stat=Path.stat
    def stat_without_traversal(path,*args,**kw):
        if path==version:raise PermissionError('OFFLINE server-owned directory')
        result=original_stat(path,*args,**kw)
        if path==data:
            fields=list(result);fields[4]=999;fields[5]=1000
            return type(result)(fields)
        return result
    monkeypatch.setattr(Path,'stat',stat_without_traversal)
    assert launch.launch(**kwargs)['status']=='finished_attempts'
    run=next(a for a in docker.calls if a[:2]==['docker','run'])
    assert run[run.index('--entrypoint')+1]=='postgres' and run[run.index('--user')+1]=='999:1000'
    assert '-D' in run and not any('initdb' in x or 'entrypoint.sh' in x for x in run)
    assert sent==[] and not docker.exists


def test_uninitialized_data_is_not_host_initialized_by_launcher(configured):
    """Injected Docker readiness cannot certify PG; command must bypass initdb."""
    kwargs,approved,docker,sent,out=configured
    (launch.CATALOG/'data/PG_VERSION').unlink()
    # Fake process error represents direct postgres refusing missing PG_VERSION.
    original=docker.__call__
    def direct_failure(argv,**kw):
        if argv[3:5]==['exec',docker.cid]:
            raise subprocess.CalledProcessError(1,argv,stderr=b'OFFLINE direct postgres data invalid')
        return original(argv,**kw)
    kwargs['command_runner']=direct_failure
    with pytest.raises(subprocess.CalledProcessError):launch.launch(**kwargs)
    run=next(a for a in docker.calls if a[:2]==['docker','run'])
    assert run[run.index('--entrypoint')+1]=='postgres'
    assert not (launch.CATALOG/'data/PG_VERSION').exists()
    assert not (out/'campaign.sqlite').exists() and not FakeFactory.instances and not docker.exists


@pytest.mark.parametrize('field',[4,5])
def test_zero_data_owner_refused_without_service_or_mutation(configured,monkeypatch,field):
    kwargs,approved,docker,sent,out=configured
    data=launch.CATALOG/'data';original_stat=Path.stat
    def invalid_owner(path,*args,**kw):
        result=original_stat(path,*args,**kw)
        if path==data:
            fields=list(result);fields[field]=0
            return type(result)(fields)
        return result
    monkeypatch.setattr(Path,'stat',invalid_owner)
    with pytest.raises(ValueError,match='non-root owner'):launch.launch(**kwargs)
    assert docker.calls==[] and not out.exists() and sent==[]
