"""Authored SQLite and injected offline importer; no actual upstream/model claim."""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import uuid

import pytest
import yaml

from scripts import native_comparison_campaign as factory
from scripts.prepare_native_comparison import ARMS, KINDS, source_context
from apps.factory_lab.comparison_campaign import EpisodePolicy
from apps.factory_lab.auto_ontology_question_process import QuestionLimits
from apps.factory_lab.workspace_database import SQLiteSources
from apps.factory_lab.workspace_service import WorkspaceService
from tests.test_comparison_campaign import owner  # isolated offline owner fixture


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


@pytest.fixture
def inputs(tmp_path):
    work = tmp_path/'work'; catalogs = tmp_path/'catalog'; prep = tmp_path/'prepared'
    registry = SQLiteSources(work/'registry')
    rows=[]; receipt_rows=[]; slots=[]
    for i in range(3):
        domain = f'domain-{i}'; folder=work/domain; folder.mkdir()
        source = tmp_path/domain/'source.sqlite'; source.parent.mkdir()
        with sqlite3.connect(source) as con:
            con.execute('CREATE TABLE records(id INTEGER PRIMARY KEY, quantity INTEGER)')
            con.execute('INSERT INTO records VALUES(1,7)')
        registered = registry.register(source)
        service = WorkspaceService(folder/'workspace.sqlite', database_registry=registry)
        row = service.handle({'action':'create_database','source_id':registered['source_id'],
            'title':domain,'domain':'generic','metadata':{}})
        row = service.handle({'action':'change','id':row['id'],'revision':row['revision'],
            'decisions':[{'entry_id':e['id'],'status':'approved','target':'source_only',
                'note':'Authored test review','interpretation':'Recorded '+e['source']['column']}
                for e in row['draft']['entries']]})
        (folder/'documents').mkdir()
        put(folder/'workspace-row.json',row)
        rows.append({'domain':domain,'status':'prepared','workspace_id':row['id'],
            'revision':row['revision'],'draft_digest':row['digest'],'source':registered})
        context=source_context(source.parent,{'source_sha256':factory.paired.sha(source.read_bytes()),
            'tables':{'records':1},'foreign_key_violations':0,'documents':[], 'origin':'authored offline fixture'})
        context['domain']=domain; context['source_sha256']=registered['snapshot_sha256']
        frozen=tmp_path/'registered-freeze'/domain/'source.sqlite';frozen.parent.mkdir(parents=True)
        frozen.write_bytes((registry.root/(registered['source_id']+'.sqlite')).read_bytes())
        context['source_file']=str(frozen)
        for j,kind in enumerate(sorted(KINDS)):
            qid=f'{domain}-{j}'; packet={'question':'Describe records.','shared_source_context':context}
            put(prep/'packets'/f'{qid}.json',packet)
            for arm in ARMS:
                slots.append({'episode_id':qid+'--'+arm,'question_id':qid,'domain':domain,'kind':kind,
                    'arm':arm,'runtime_packet':f'packets/{qid}.json',
                    'runtime_packet_sha256':factory.paired.sha((prep/'packets'/f'{qid}.json').read_bytes()),
                    'status':'unexecuted','attempts':[],'answer':None})
        ident=uuid.uuid4().hex; dbid=str(uuid.uuid4())
        model={'data_layer':{'databases':[{'id':dbid,'dialect':'sqlite','schemas':[
            {'id':'schema','name':'main','database_name':ident,'tables':[{'id':'table','name':'records',
                'columns':[{'id':'column-id','name':'id'},{'id':'column-quantity','name':'quantity'}]}]}]}]}}
        model['semantic_layer']={}
        raw=yaml.safe_dump(model).encode(); invocation=catalogs/domain/ident; invocation.mkdir(parents=True)
        (invocation/'native-export.yaml').write_bytes(raw)
        receipt={'format':'auto-ontology-invocation-1','invocation_id':ident,
            'source_id':registered['source_id'],'source_sha256':registered['snapshot_sha256'],
            'upstream_commit':factory.UPSTREAM_COMMIT,'mode':'catalog','status':'returned_requires_review',
            'connector_binding':{'database_name':ident,'resolver':'official_get_connectors',
                'snapshot_sha256':registered['snapshot_sha256']},
            'stages':[{'stage':'official_catalog_ingest_without_embeddings','status':'returned',
                       'result':{'tables':1,'columns':2}},
                {'stage':'official_scoped_native_export','status':'returned','result':{
                    'sha256':factory.paired.sha(raw),'bytes':len(raw),'catalog_ids':[dbid]}}]}
        put(invocation/'receipt.json',receipt)
        receipt_rows.append({'domain':domain,'status':'returned_requires_review','source':registered,
                             'source_unchanged':True,'receipt':receipt})
    put(work/'workspaces.json',{'status':'prepared','domains':rows})
    put(catalogs/'result.json',{'status':'catalog_returned','domains':receipt_rows})
    put(prep/'preparation.json',{'format':'native-comparison-preparation-1','episodes':slots,
        'planned_episodes':36,'executed_episodes':0,'rubric_opened':False,'runtime_questions_sha256':'c'*64})
    return prep,work,catalogs,tmp_path/'out'


def create(inputs, owner, **options):
    prep,work,catalogs,out=inputs
    factory.prepare(prep,work,catalogs,out)
    return factory.ComparisonFactory(out, owner, operator_config={'postgres':{'host':'127.0.0.1','port':54321,'user':'offline',
        'password':'offline-not-real','database':'offline'}},
        upstream_root=out/'not-real-upstream',python_executable=Path('/usr/bin/python3'),
        episode_policy=EpisodePolicy(3,30,3,10000,10),chat_max_tokens=10,
        question_limits=QuestionLimits(),**options)


def test_real_clone_preserves_original_and_no_overwrite(inputs):
    prep,work,catalogs,out=inputs
    before={p: p.read_bytes() for p in work.rglob('*') if p.is_file()}
    report=factory.prepare(*inputs)
    assert report['status']=='prepared' and len(report['episodes'])==36
    assert all(d['status']=='prepared' for d in report['domains'])
    assert all(e['status']=='unexecuted' for e in report['episodes'])
    for p,raw in before.items(): assert p.read_bytes()==raw
    with sqlite3.connect(out/'domain-0/workspace.sqlite') as con:
        con.execute("UPDATE workspaces SET title='Clone only'")
    assert (work/'domain-0/workspace.sqlite').read_bytes()==before[work/'domain-0/workspace.sqlite']
    with pytest.raises(ValueError,match='already exists'): factory.prepare(*inputs)


@pytest.mark.parametrize('drift',['context','row','export','source','symlink'])
def test_preflight_drift_retains_denominator(inputs,drift):
    prep,work,catalogs,out=inputs
    if drift=='context':
        manifest=factory.read(prep/'preparation.json')
        for p in (prep/'packets').glob('domain-0-*.json'):
            value=factory.read(p);value['shared_source_context']['tables'][0]['samples'][0]['quantity']=99
            put(p,value)
            for slot in manifest['episodes']:
                if slot['runtime_packet']=='packets/'+p.name:
                    slot['runtime_packet_sha256']=factory.paired.sha(p.read_bytes())
        put(prep/'preparation.json',manifest)
    elif drift=='row':
        row=factory.read(work/'domain-0/workspace-row.json');row['revision']+=1;put(work/'domain-0/workspace-row.json',row)
    elif drift=='export': next((catalogs/'domain-0').glob('*/native-export.yaml')).write_bytes(b'changed')
    elif drift=='source':
        path=next((work/'registry').glob('*.sqlite'));path.chmod(0o600);path.write_bytes(b'changed')
    else:
        path=work/'domain-0/documents/link';path.symlink_to(work/'domain-1/documents',target_is_directory=True)
    with pytest.raises((ValueError,KeyError)): factory.prepare(*inputs)
    saved=factory.read(out/'preflight.json')
    assert saved['status']=='failed' and len(saved['episodes'])==36
    assert saved['executed_episodes']==0


def test_same_owner_separate_indexing_and_context_bound(inputs,owner):
    campaign=create(inputs,owner)
    assert campaign.fixed.campaign.owner is campaign.questions.gateway is campaign.indexing.gateway is owner
    assert campaign.questions.request_handler==campaign.campaign.handle
    assert campaign.indexing.request_handler is None
    assert all(s.question_gateway is campaign.fixed for s in campaign.services.values())
    service=campaign.services['domain-0'];row=service.store.get(campaign.bindings['domain-0']['workspace_id'])
    changed=deepcopy(row);changed['revision']+=1
    with pytest.raises(ValueError): service.question_source_context(changed)
    with pytest.raises(ValueError,match='All three'):campaign.run()
    assert owner.sent==[] and owner.readiness()['ready']


def test_injected_import_failure_is_retained_and_later_unstarted(inputs,owner):
    calls=[]
    def fail(reg,row,raw,**kwargs):
        calls.append(kwargs['current_review']())
        assert set(calls[-1])=={'workspace_id','revision','draft_digest','source_sha256'}
        assert kwargs['operator_config']['request_id']==kwargs['operator_config']['reservation_id']
        raise RuntimeError('Injected offline failure; no upstream')
    campaign=create(inputs,owner,importer=fail)
    with pytest.raises(RuntimeError):campaign.index()
    saved=factory.read(campaign.root/'setup.json')
    assert saved['status']=='failed' and saved['domains'][0]['status']=='failed'
    assert all(d['status']=='not_started' for d in saved['domains'][1:])
    assert len(calls)==1 and len(factory.read(campaign.root/'preflight.json')['episodes'])==36
    assert list((campaign.root/'indexing-gateway').glob('*/gateway-state.json'))
    with pytest.raises(ValueError):campaign.index()
    with pytest.raises(ValueError):campaign.run()
    assert not (campaign.root/'paired-run').exists() and owner.readiness()['ready']


def test_catalog_receipt_return_is_not_ready_qa(inputs,owner):
    """Injected importer copies catalog-only evidence; real validator must refuse."""
    def catalog_only(reg,row,raw,**kwargs):
        base=next((inputs[2]/'domain-0').glob('*/receipt.json'))
        receipt=factory.read(base); ident=receipt['invocation_id']
        folder=kwargs['output_root']/ident;folder.mkdir(parents=True)
        (folder/'native-export.yaml').write_bytes(raw)
        put(folder/'receipt.json',receipt)
        return receipt
    campaign=create(inputs,owner,importer=catalog_only)
    with pytest.raises(ValueError,match='Unsupported native reference mode'):campaign.index()
    assert campaign.setup['status']=='failed' and not campaign.references
    assert (campaign.root/'domain-0/import-return.json').exists()
    assert (campaign.root/'domain-0/indexing-accounting.json').exists()
    assert not (campaign.root/'paired-run').exists() and owner.sent==[]


def test_explicit_fake_validator_seam_demonstrates_all_three_before_run(inputs,owner,monkeypatch):
    """Wiring only: validator and runner are explicitly fake, no efficacy claim."""
    imported=[]; validated=[]
    def injected_import(reg,row,raw,**kwargs):
        imported.append(row['id']);kwargs['current_review']()
        ident=uuid.uuid4().hex; folder=kwargs['output_root']/ident;folder.mkdir(parents=True)
        (folder/'native-export.yaml').write_bytes(raw)
        return {'invocation_id':ident,'status':'fake_not_upstream_evidence'}
    def fake_validation(backend,row):
        spec=backend.resolve(row)
        assert spec['workspace_id']==row['id']
        assert spec['reference'].startswith('domain-') and not Path(spec['reference']).is_absolute()
        validated.append(row['id'])
        return {'meaning_application':'reviewed_overlay','test_scope':'FAKE validator wiring only'}
    campaign=create(inputs,owner,importer=injected_import)
    monkeypatch.setattr(factory.NativeQuestionBackend,'prepare',fake_validation)
    assert campaign.index()['status']=='ready'
    assert len(imported)==len(validated)==3
    def fake_runner(prepared,bindings,services,output,**kwargs):
        assert len(validated)==6  # all three revalidated before paired dispatch
        assert all(s.native_questions.operation_gateway is campaign.questions for s in services.values())
        assert kwargs['episode_scope'].__self__ is campaign
        assert factory.paired.load_schedule(prepared)['manifest_sha256']==campaign.report['manifest_sha256']
        return {'test_scope':'FAKE paired dispatch; zero actual question handlers'}
    monkeypatch.setattr(factory.paired,'run',fake_runner)
    assert campaign.run()['test_scope'].startswith('FAKE')
    assert owner.sent==[]


def test_pre_scope_owner_denial_stops_before_episode(inputs,owner,monkeypatch):
    campaign=create(inputs,owner)
    monkeypatch.setattr(owner,'readiness',lambda:{'ready':False,'reason':'deadline'})
    with pytest.raises(factory.paired.AdmissionDenied):
        with campaign.episode_scope('a'*64,'fixed'):
            pytest.fail('Must not admit work')
    assert not (campaign.root/'episodes').exists() and owner.sent==[]


@pytest.mark.parametrize('drift',[None,'context_bytes','unshared_registered'])
def test_registered_freeze_lineage_and_context_document_superset(inputs,drift):
    """v2 freezes registered bytes; source_path preserves physically different v1."""
    prep,work,catalogs,out=inputs
    item=factory.read(work/'workspaces.json')['domains'][0]
    reg=SQLiteSources(work/'registry')
    record=reg._record(item['source']['source_id'])
    assert factory.paired.sha(Path(record['source_path']).read_bytes()) != item['source']['snapshot_sha256']
    packets=list((prep/'packets').glob('domain-0-*.json'))
    source_file=Path(factory.read(packets[0])['shared_source_context']['source_file'])
    docs=[]
    for name in ('registered-policy.txt','extra-context.txt'):
        path=source_file.parent/name;path.write_text('Authored offline '+name)
        docs.append({'name':name,'sha256':factory.paired.sha(path.read_bytes()),'text':path.read_text()})
    registered=factory.DocumentSources(work/'domain-0/documents',reg)
    registered.register(source_file.parent/'registered-policy.txt',
        source_id=item['source']['source_id'],snapshot_sha256=item['source']['snapshot_sha256'])
    manifest=factory.read(prep/'preparation.json')
    for path in packets:
        value=factory.read(path);value['shared_source_context']['documents']=docs;put(path,value)
        for slot in manifest['episodes']:
            if slot['runtime_packet']=='packets/'+path.name:
                slot['runtime_packet_sha256']=factory.paired.sha(path.read_bytes())
    put(prep/'preparation.json',manifest)
    if drift=='context_bytes': (source_file.parent/'extra-context.txt').write_text('Changed')
    if drift=='unshared_registered':
        extra=source_file.parent/'not-shared.txt';extra.write_text('Not in common context')
        registered.register(extra,source_id=item['source']['source_id'],snapshot_sha256=item['source']['snapshot_sha256'])
    if drift:
        with pytest.raises(ValueError):factory.prepare(*inputs)
        assert factory.read(out/'preflight.json')['executed_episodes']==0
    else:
        assert factory.prepare(*inputs)['status']=='prepared'


@pytest.mark.parametrize('bad',['limits','config'])
def test_invalid_operator_inputs_rejected_before_indexing(inputs,owner,bad):
    factory.prepare(*inputs)
    config={'postgres':{'host':'127.0.0.1','port':54321,'user':'offline',
        'password':'offline-not-real','database':'offline'}}
    limits=QuestionLimits(timeout_seconds=0) if bad=='limits' else QuestionLimits()
    if bad=='config':config['postgres']['host']='external.invalid'
    with pytest.raises(ValueError):
        factory.ComparisonFactory(inputs[3],owner,operator_config=config,
            upstream_root=inputs[3]/'not-real',python_executable=Path('/usr/bin/python3'),
            episode_policy=EpisodePolicy(3,30,3,10000,10),chat_max_tokens=10,question_limits=limits)
    assert not (inputs[3]/'setup.json').exists() and owner.sent==[]
