"""Explicit private campaign launcher. An approval file is not permission by itself.

The operator must supply a separately authorized, new scope and matching review
job. No approval, credential, allowance, image pull, migration, reset or source
reingestion is created here. A claim is consumed even when later setup fails.
Tests inject container/factory/transport seams; they are not actual executions.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import socket
import stat
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import native_comparison_campaign as factory
from scripts import research_ops
from apps.factory_lab.auto_ontology_bridge import child_environment
from apps.factory_lab.auto_ontology_semantic_cli import budget_config, private_file, read_json, save, upstream_identity
from apps.factory_lab.auto_ontology_question_process import QuestionLimits
from apps.factory_lab.comparison_campaign import EpisodePolicy
from apps.factory_lab.extension_gateway_http import openrouter_transport
from apps.factory_lab.shared_server import NoRetryGateway

PRIVATE = ROOT/'_workspace/native-comparison-campaigns'
CATALOG = ROOT/'_workspace/auto-ontology-private-catalog-20261125/actual-v1'
IMAGE = 'pgvector/pgvector@sha256:b513c48566e4777cd3370451400000c78eda6a08131d68f4c31d4a76f27bd8fd'
LABEL = 'factory.native-comparison-owner'
CHECK = 'native-comparison-launch-tests'
REQUIRED_CHECKS = {CHECK,'native-comparison-factory-tests','auto-ontology-question-tests',
                   'comparison-campaign-tests','research-ops-tests'}
MODELS = {'chat':('google/gemini-3.8-flash','google-ai-studio'),
          'embedding':('openai/text-embedding-3-large','openai')}


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(factory.checked(path).read_bytes()).hexdigest()


def code_identity():
    """Strict shared implementation snapshot; unrelated app edits invalidate it."""
    paths = [ROOT/'scripts'/name for name in ('launch_native_comparison.py',
        'native_comparison_campaign.py','run_native_comparison.py','prepare_native_comparison.py')]
    paths += sorted((ROOT/'apps/factory_lab').glob('*.py')) + [ROOT/'uv.lock']
    payload = {p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()


def gate(directory, expected_code, required_checks, expected_envelope):
    directory = factory.tree(directory)
    state, packet = research_ops.frozen(directory)
    research_ops.evidence_for(state, 'analysis', packet)
    ids = [state['steps'][r].get('agent_id') for r in ('methods','implementation')]
    require(all(isinstance(x,str) and x for x in ids) and len(set(ids))==2 and
        state.get('coordinator_agent_id') not in ids, 'Independent review identities required')
    require(REQUIRED_CHECKS <= set(required_checks) <= set(packet['task']['checks']),
            'Reviewed launcher checks required')
    marker = 'native-comparison-code-sha256='+expected_code
    require(any(marker in text.splitlines() for text in packet['contexts'].values()),
            'Review packet does not bind current implementation')
    envelope_marker='native-comparison-envelope-sha256='+expected_envelope
    require(any(envelope_marker in text.splitlines() for text in packet['contexts'].values()),
            'Review packet does not bind requested budget and inputs')
    return {'job_id':state['job_id'],'packet_sha256':state['packet_sha256']}


def approval(path, confirmed_scope, now):
    path = factory.checked(private_file(factory.checked(path)))
    value = read_json(path)
    required = {'format','scope_id','expires','retry','code_sha256','review_job','required_checks',
        'inputs','budget','episode_policy','chat_max_tokens','question_limits'}
    require(set(value)==required and value['format']=='native-comparison-approval-1',
            'Exact explicit comparison approval required')
    scope=value['scope_id']
    require(isinstance(scope,str) and re.fullmatch('native-comparison-[a-f0-9]{32}',scope) and
            confirmed_scope==scope, 'Explicit matching new operator scope required')
    require(value['retry']=='none', 'No retries authorized')
    expiry=datetime.fromisoformat(value['expires'].replace('Z','+00:00'))
    require(expiry.tzinfo is not None, 'Absolute timezone-aware expiry required')
    expires=expiry.timestamp()
    cfg,bridge_limits=budget_config(value['budget'])
    require(value['budget']['format']=='auto-ontology-semantic-budget-3' and
        cfg.required_temperature==0 and cfg.reservation_accounting=='settled' and
        not any((cfg.inherited_attempts,cfg.inherited_reserved_nanodollars,cfg.prior_ledger_path,
                 cfg.prior_ledger_sha256,cfg.campaign_lock_path)), 'Fresh temperature-zero budget required')
    require(now+cfg.timeout_seconds < expires <= now+7200 and abs(cfg.deadline_epoch-expires)<=0.000001,
            'Budget and approval must share a current bounded absolute expiry')
    require(cfg.call_cap<=800 and cfg.chat_attempt_cap<=216 and cfg.embedding_attempt_cap<=584 and
        cfg.total_nanodollars<=2_000_000_000, 'Approval exceeds bounded campaign ceiling')
    require(all((m.actual_id,m.provider)==MODELS[m.kind] for m in cfg.models),
            'Frozen model and provider selection required')
    require(all(m.reservation_nanodollars>0 for m in cfg.models) and
        all(m.billing_output_tokens>0 for m in cfg.models if m.kind=='chat'),
        'Explicit full-billing output ceilings and per-model reservations required')
    policy=EpisodePolicy(**value['episode_policy'])
    require(all(v<=ceiling for v,ceiling in zip(asdict(policy).values(),(8,65536,8,524288,180))),
            'Episode policy exceeds reviewed comparison ceilings')
    limits=QuestionLimits(**value['question_limits']);limits.validate()
    chat=next(m for m in cfg.models if m.kind=='chat')
    require(type(value['chat_max_tokens']) is int and 0<value['chat_max_tokens']<=min(8192,chat.max_output_tokens),
        'Bounded explicit chat output required')
    require(type(value['required_checks']) is list and REQUIRED_CHECKS <= set(value['required_checks']),
            'Explicit launcher verification gate required')
    require(value['code_sha256']==code_identity(), 'Approval implementation changed')
    return value,cfg,policy,limits,bridge_limits


def catalog_config():
    root=factory.checked(CATALOG)
    config_path=factory.checked(private_file(root/'catalog-operator.json'))
    env_path=factory.checked(private_file(root/'postgres.env'))
    config=read_json(config_path)
    require(set(config)=={'postgres'}, 'Retained catalog configuration only')
    child_environment(config,'catalog')
    pg=config['postgres']
    require(pg['host']=='127.0.0.1' and pg['port']==55439, 'Exact retained loopback catalog required')
    values={}
    for line in env_path.read_text().splitlines():
        key,sep,value=line.partition('=')
        require(sep and key not in values, 'Invalid retained PostgreSQL environment')
        values[key]=value
    require(values=={'POSTGRES_USER':pg['user'],'POSTGRES_DB':pg['database'],
                     'POSTGRES_PASSWORD':pg['password']}, 'Retained catalog credentials disagree')
    data=factory.checked(root/'data')
    info=data.stat()  # Parent traversal only; retained data may be owned by PostgreSQL.
    require(stat.S_ISDIR(info.st_mode) and info.st_uid>0 and info.st_gid>0 and
            info.st_mode & 0o077==0, 'Private retained data directory with non-root owner required')
    # Do not traverse/chown/chmod the server-owned directory. Direct postgres
    # startup below fails on uninitialized data instead of invoking image initdb.
    return config,env_path,data,{'uid':info.st_uid,'gid':info.st_gid}



def postgres_restore_argv(name, label, data, data_owner):
    """Direct server startup; the image initialization wrapper is never executed."""
    return ['docker','run','-d','--pull=never','--name',name,
        '--label',LABEL+'='+label,'--publish','127.0.0.1:55439:5432',
        '--memory','256m','--cpus','1','--entrypoint','postgres',
        '--user',str(data_owner['uid'])+':'+str(data_owner['gid']),
        '--mount','type=bind,src='+str(data)+',dst=/var/lib/postgresql/data',IMAGE,
        '-D','/var/lib/postgresql/data','-c','listen_addresses=*','-c','port=5432']

def probe_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',55439))


class Commands:
    """Private raw command evidence; argv never contains provider/PG credentials."""
    def __init__(self, output, runner=subprocess.run):
        self.output,self.runner,self.number=output,runner,0
        self.errors=[]

    def record(self, prefix, details, stdout, stderr):
        # Observability failure must never prevent ownership cleanup commands.
        for suffix,raw in (('.stdout',stdout),('.stderr',stderr)):
            try:prefix.with_suffix(suffix).write_bytes(raw or b'')
            except OSError as exc:self.errors.append(type(exc).__name__)
        try:save(prefix.with_suffix('.json'),details)
        except OSError as exc:self.errors.append(type(exc).__name__)

    def __call__(self,argv,timeout=30,check=True):
        require(argv and argv[0]=='docker','Only local owned Docker commands supported')
        argv=['docker','--host','unix:///var/run/docker.sock',*argv[1:]]
        self.number+=1; prefix=self.output/f'command-{self.number:03}'
        try:
            result=self.runner(argv,timeout=timeout,capture_output=True,check=False,
                env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        except BaseException as exc:
            self.record(prefix,{'argv':argv,'error_class':type(exc).__name__},
                        getattr(exc,'stdout',None),getattr(exc,'stderr',None))
            raise
        self.record(prefix,{'argv':argv,'returncode':result.returncode},result.stdout,result.stderr)
        if check:result.check_returncode()
        return result


def cleanup(command,cid,label,name,output):
    result={'state':'no_container_created','errors':[],'retained_data':str(CATALOG/'data')}
    if not cid:return result
    try:
        require(re.fullmatch('[a-f0-9]{64}',cid), 'Exact container identity required')
        owner=command(['docker','inspect','--format','{{index .Config.Labels "'+LABEL+'"}}',cid]).stdout.decode().strip()
        actual=command(['docker','inspect','--format','{{.Name}}',cid]).stdout.decode().strip()
        require(owner==label and actual=='/'+name,'Container ownership differs')
    except BaseException as exc:
        result.update(state='ownership_unverified_no_mutation',errors=[{'phase':'ownership','error_class':type(exc).__name__}])
        return result
    for phase,argv,timeout in (
        ('logs',['docker','logs',cid],15),('stop',['docker','stop','--time','10',cid],20),
        ('remove',['docker','rm','--force',cid],20)):
        try:
            response=command(argv,timeout=timeout)
            if phase=='logs':(output/'postgres.log').write_bytes(response.stdout+response.stderr)
        except BaseException as exc:
            result['errors'].append({'phase':phase,'error_class':type(exc).__name__})
    try:
        remaining=command(['docker','ps','-aq','--no-trunc','--filter','id='+cid]).stdout.strip()
        result['state']='owned_container_remains' if remaining else 'owned_container_removed_data_retained'
    except BaseException as exc:
        result.update(state='removal_unverified')
        result['errors'].append({'phase':'verify_removed','error_class':type(exc).__name__})
    return result


def launch(*, approval_file, confirmed_scope, prepared_dir, workspace_root, upstream_root,
           python_executable, credential_file, command_runner=subprocess.run,
           transport=openrouter_transport, factory_class=factory.ComparisonFactory,
           gate_validator=gate, upstream_validator=upstream_identity, port_probe=probe_port,
           clock=time.time, sleeper=time.sleep):
    """Operator callable. Injection parameters are trusted offline-test seams only."""
    os.umask(0o077)
    approved,cfg,policy,limits,bridge_limits=approval(approval_file,confirmed_scope,clock())
    config,env_path,data,data_owner=catalog_config()
    require(type(approved['inputs']) is dict and set(approved['inputs'])=={
        'preparation_sha256','workspaces_sha256','catalog_result_sha256',
        'catalog_config_sha256','postgres_env_sha256','upstream_identity'},'Exact frozen input binding required')
    observed={'preparation_sha256':sha(Path(prepared_dir)/'preparation.json'),
        'workspaces_sha256':sha(Path(workspace_root)/'workspaces.json'),
        'catalog_result_sha256':sha(CATALOG/'result.json'),
        'catalog_config_sha256':sha(CATALOG/'catalog-operator.json'),
        'postgres_env_sha256':sha(env_path),
        'upstream_identity':upstream_validator(upstream_root,python_executable)}
    require(observed==approved['inputs'],'Approved input/configuration changed')
    envelope={k:v for k,v in approved.items() if k!='review_job'}
    envelope_sha=hashlib.sha256(json.dumps(envelope,sort_keys=True).encode()).hexdigest()
    review=gate_validator(factory.checked(approved['review_job']),approved['code_sha256'],
                          approved['required_checks'],envelope_sha)
    credential=private_file(factory.checked(credential_file))
    require(credential.name!='.env' and credential.is_relative_to(factory.checked(PRIVATE/'credentials')),
            'Separate private campaign credential directory required')
    secret=credential.read_text().strip()
    require(secret and '\n' not in secret and len(secret)<=1000,'Single private provider credential required')
    private=factory.checked(PRIVATE);private.mkdir(parents=True,mode=0o700,exist_ok=True)
    scope=approved['scope_id'];output=private/scope
    output.mkdir(mode=0o700,exist_ok=False)
    claims=private/'claims';claims.mkdir(mode=0o700,exist_ok=True)
    # O_EXCL enforces one claim across alternate outputs/processes; failures consume it.
    fd=os.open(factory.checked(claims/(scope+'.json')),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as stream:
        json.dump({'scope_id':scope,'output':str(output),'approval_sha256':sha(approval_file)},stream)
        stream.flush();os.fsync(stream.fileno())
    state={'format':'native-comparison-launch-1','scope_id':scope,'status':'preflight',
        'approval_sha256':sha(approval_file),'code_sha256':approved['code_sha256'],'review':review,
        'planned_episodes':36,'handler_calls':0,'retry':'none','errors':[],
        'limits':{'bridge':asdict(bridge_limits),'provider_admission_deadline_epoch':cfg.deadline_epoch,
            'wall_scope':'per-worker supervision and provider admission cutoff; no launcher process deadline'},
        'retained_data_owner':data_owner}
    save(output/'launch.json',state)
    command=Commands(output,command_runner);cid=None;owner=None
    label=secrets.token_hex(16);name='native-comparison-'+label
    try:
        # Offline full schedule/source/catalog checks precede services and owner creation.
        prepared=factory.prepare(prepared_dir,workspace_root,CATALOG,output/'factory')
        require(all(d['binding']['source']['snapshot_bytes']<=min(limits.max_source_bytes,
                    bridge_limits.max_source_bytes) for d in prepared['domains']),
                'Approved worker source byte limits do not cover prepared inputs')
        require(clock()+cfg.timeout_seconds<cfg.deadline_epoch,'Approval expired during preflight')
        port_probe()
        require(not command(['docker','ps','-aq','--filter','name=^/'+name+'$']).stdout.strip(),
                'Owned container name already exists')
        command(['docker','image','inspect',IMAGE])  # Cached pinned image only.
        latest=data.stat()
        require((latest.st_uid,latest.st_gid)==(data_owner['uid'],data_owner['gid']),
                'Retained data owner changed during preflight')
        state['container_creation_attempted']=True
        save(output/'ownership.json',{'container_id':None,'label':label,'name':name,'image':IMAGE})
        try:
            response=command(postgres_restore_argv(name,label,data,data_owner))
            cid=response.stdout.decode().strip()
            require(re.fullmatch('[a-f0-9]{64}',cid),'Invalid created container identity')
        finally:
            found=command(['docker','ps','-aq','--no-trunc','--filter','label='+LABEL+'='+label]).stdout.decode().strip()
            if found:
                require(re.fullmatch('[a-f0-9]{64}',found),'Ambiguous owned container discovery')
                require(cid is None or cid==found,'Created/discovered container differs')
                cid=found
                save(output/'ownership.json',{'container_id':cid,'label':label,'name':name,'image':IMAGE})
        require(cid is not None,'Owned container creation unconfirmed')
        until=time.monotonic()+30
        while True:
            ready=command(['docker','exec',cid,'pg_isready','-U',config['postgres']['user'],
                '-d',config['postgres']['database']],timeout=5,check=False)
            if ready.returncode==0:break
            if time.monotonic()>=until:raise TimeoutError('Owned PostgreSQL readiness deadline')
            sleeper(.25)
        require(clock()+cfg.timeout_seconds<cfg.deadline_epoch,'Approval expired before paid owner')
        require(not (output/'campaign.sqlite').exists(),'Fresh private owner ledger required')
        owner=NoRetryGateway(output/'campaign.sqlite',cfg,secret,transport)
        instance=factory_class(output/'factory',owner,operator_config=config,upstream_root=upstream_root,
            python_executable=python_executable,episode_policy=policy,
            chat_max_tokens=approved['chat_max_tokens'],question_limits=limits,
            importer=partial(factory.invoke_reviewed,limits=bridge_limits))
        state['status']='indexing';save(output/'launch.json',state)
        instance.index()
        state['status']='questions';save(output/'launch.json',state)
        paired=instance.run()
        state.update(status=paired['status'],handler_calls=paired['handler_calls'])
    except BaseException as exc:
        state.update(status='failed',error_class=type(exc).__name__)
        partial_report=output/'factory/paired-run/run.json'
        if partial_report.is_file():
            try:state['handler_calls']=read_json(partial_report)['handler_calls']
            except (OSError,ValueError,KeyError):pass
        raise
    finally:
        if owner is not None:
            try:owner.close()
            except BaseException as exc:
                state['errors'].append({'phase':'close_owner','error_class':type(exc).__name__})
        # Independent cleanup remains reachable even when owner close/logging fails.
        result=cleanup(command,cid,label,name,output)
        if cid is None and state.get('container_creation_attempted'):
            result['state']='creation_unconfirmed_inspect_saved_owned_label'
        if result['state'] not in ('no_container_created','owned_container_removed_data_retained'):
            state['status']='cleanup_failed'
        state['command_log_errors']=command.errors
        save(output/'cleanup.json',result)
        save(output/'launch.json',state)
    return state


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ('approval-file','execute-approved-scope','prepared-dir','workspace-root',
                 'upstream-root','python-executable','credential-file'):
        parser.add_argument('--'+flag,required=True)
    args=vars(parser.parse_args(argv));args['confirmed_scope']=args.pop('execute_approved_scope')
    result=launch(**args)
    print(json.dumps({'status':result['status'],'planned_episodes':36,
                      'handler_calls':result['handler_calls']}))
    return 0 if result['status']=='finished_attempts' else 1


if __name__=='__main__':
    raise SystemExit(main())
