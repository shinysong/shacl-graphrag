"""Native SDK retries must not become repeated paid provider attempts."""
import sqlite3
from pathlib import Path
import tempfile
import time
import unittest
import threading
import json
import subprocess
from http.client import HTTPConnection
from apps.factory_lab.extension_gateway import Config, Model, Response, Denied
from apps.factory_lab.shared_server import NoRetryGateway


class NativeStopTests(unittest.TestCase):
    def test_module_entrypoint_uses_canonical_gateway_owner_identity(self):
        """Execute actual -m dispatch; intercept startup before any real service."""
        with tempfile.TemporaryDirectory() as temporary:
            probe = '''
import sys,runpy
sys.path.insert(0,sys.argv[1])
from pathlib import Path
import apps.factory_lab.shared_server as canonical
from apps.factory_lab.native_operation_gateway import NativeOperationGateway
def startup_probe():
    owner=object.__new__(canonical.NoRetryGateway)
    scope=NativeOperationGateway(owner,Path(sys.argv[2]))
    assert scope.gateway is owner
    print('canonical owner accepted')
canonical.main=startup_probe
runpy.run_module('apps.factory_lab.shared_server',run_name='__main__')
'''
            import sys
            root=Path(__file__).resolve().parents[1]
            process=subprocess.run([sys.executable,'-I','-c',probe,str(root),temporary],
                cwd=temporary,env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8',
                    'PYTHON_DOTENV_DISABLED':'1'},capture_output=True,text=True,timeout=10)
            self.assertEqual(process.returncode,0,process.stderr)
            self.assertIn('canonical owner accepted',process.stdout)

    def test_native_query_and_passage_embedding_sdk_through_loopback(self):
        """Real pinned SDK HTTP shape; vectors/provider remain authored offline fixtures."""
        root=Path(__file__).resolve().parents[1]
        upstream=root/'_workspace/extensions-20261119/upstream/auto-ontology'
        python=root/'_workspace/extensions-20261119/auto-venv/bin/python'
        if not python.is_file():
            self.skipTest('Pinned optional upstream installation unavailable')
        from apps.factory_lab.auto_ontology_bridge import UPSTREAM_COMMIT
        pin=subprocess.run(['git','-C',str(upstream),'rev-parse','HEAD'],capture_output=True,text=True,check=True)
        self.assertEqual(pin.stdout.strip(),UPSTREAM_COMMIT)
        subprocess.run(['git','-C',str(upstream),'diff','--exit-code','HEAD','--'],capture_output=True,check=True)
        from apps.factory_lab.extension_gateway_http import create_server
        with tempfile.TemporaryDirectory() as temporary:
            calls=[]
            cfg=Config(models=(Model(alias='openai/auto-ontology-embedding',actual_id='offline/embedding',kind='embedding',provider='offline',input_nanodollars_per_token=1,output_nanodollars_per_token=0,max_input_tokens=100,max_output_tokens=0,verification='offline SDK fixture'),),call_cap=10,per_call_nanodollars=100,total_nanodollars=1000,deadline_epoch=time.time()+60,timeout_seconds=1,max_request_bytes=4096,max_response_bytes=65536)
            def transport(route,raw,*args):
                payload=json.loads(raw);calls.append(payload)
                self.assertNotIn('input_type',payload)
                self.assertNotIn('truncate',payload)
                self.assertNotIn('modality',payload)
                self.assertEqual(payload['dimensions'],2048)
                return Response(200,json.dumps({'object':'list','model':'offline/embedding','data':[{'object':'embedding','index':0,'embedding':[.1]*2048}],'usage':{'prompt_tokens':3,'total_tokens':3}}).encode())
            gateway=NoRetryGateway(Path(temporary)/'native.sqlite',cfg,'offline-secret',transport)
            server=create_server(gateway,'offline-dummy-token-123456')
            thread=threading.Thread(target=server.serve_forever);thread.start()
            probe='''
import sys
sys.path.insert(0,sys.argv[1])
import dotenv
dotenv.load_dotenv=lambda *a,**kw:False
from auto_ontology.utils.embedding import EmbedParams,embed_texts
p=EmbedParams(model_name='openai/auto-ontology-embedding',embed_invoke_url=sys.argv[2],api_key='offline-dummy-token-123456',request_timeout_s=5)
for role,text in [('passage','Stored field description'),('query','Find stock')]:
    rows=embed_texts([text],p,role,retries=0)
    assert len(rows)==1 and len(rows[0])==2048
print('native SDK query and passage accepted')
'''
            try:
                env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','PYTHON_DOTENV_DISABLED':'1','PYTHONNOUSERSITE':'1'}
                process=subprocess.run([str(python),'-I','-c',probe,str(upstream),f'http://127.0.0.1:{server.server_port}/v1'],cwd=temporary,env=env,capture_output=True,text=True,timeout=30)
                self.assertEqual(process.returncode,0,process.stderr[-4000:])
                self.assertEqual(len(calls),2)
                self.assertEqual([p['input'] for p in calls],[['Stored field description'],['Find stock']])
                for role in ('document','QUERY',None,[],{}):
                    with self.subTest(role=role),self.assertRaises(Denied):
                        gateway.handle('/v1/embeddings',{'model':'openai/auto-ontology-embedding','input':['invalid'],'input_type':role})
                self.assertEqual(len(calls),2)
            finally:
                server.shutdown();server.server_close();thread.join();gateway.close()

    def test_korean_request_is_cached_separately_from_legacy_english(self):
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Path(temporary)/'native.sqlite';sent=[]
            def transport(route,body,*args):
                sent.append(json.loads(body));return Response(200,b'{"usage":{"cost":0}}')
            cfg=self.config();base=NoRetryGateway(ledger,cfg,'offline-secret',transport)
            original=self.payload();base.handle('/v1/chat/completions',original);base.close()
            korean=NoRetryGateway(ledger,cfg,'offline-secret',transport,description_language='ko')
            korean.handle('/v1/chat/completions',original);korean.handle('/v1/chat/completions',original)
            self.assertEqual(len(sent),2)
            self.assertIn('in Korean',sent[1]['messages'][-1]['content'])
            self.assertEqual(original,self.payload())
            with sqlite3.connect(korean.cache) as db:self.assertEqual(db.execute('select count(*) from requests').fetchone()[0],2)
            korean.close()

    def test_http200_provider_error_never_settles_or_retries(self):
        from dataclasses import replace
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Path(temporary)/'native.sqlite';sent=[]
            gateway=NoRetryGateway(ledger,replace(self.config(),reservation_accounting='settled'),
                'offline-secret',lambda *a:(sent.append(True) or Response(200,b'{"error":{"message":"provider failure"},"usage":{"cost":0.000000001}}')))
            with self.assertRaises(Denied):gateway.handle('/v1/chat/completions',self.payload())
            with self.assertRaises(Denied):gateway.handle('/v1/chat/completions',self.payload())
            self.assertEqual(len(sent),1);self.assertEqual(gateway.readiness()['unconfirmed_hold_usd'],'0.000000200')
            self.assertEqual(gateway.readiness()['reason'],'inspection_required')
            with sqlite3.connect(ledger) as db:self.assertEqual(db.execute('select error from completions').fetchone()[0],'Denied')
            gateway.close()

    def test_settled_native_requests_reuse_capacity_and_unknown_cost_stops(self):
        from dataclasses import replace
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Path(temporary)/'native.sqlite';sent=[]
            cfg=replace(self.config(),reservation_accounting='settled',total_nanodollars=200)
            def transport(*a):
                sent.append(True);return Response(200,b'{"usage":{"cost":0.000000001}}')
            gateway=NoRetryGateway(ledger,cfg,'offline-secret',transport)
            gateway.handle('/v1/chat/completions',self.payload())
            # A different request is still blocked when the next full hold would exceed cap.
            self.assertFalse(gateway.readiness()['ready'])
            self.assertEqual(gateway.readiness()['reserved_usd'],'0.000000001')
            self.assertEqual(gateway.readiness()['unconfirmed_hold_usd'],'0.000000000')
            gateway.close()
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Path(temporary)/'native.sqlite';sent=[]
            gateway=NoRetryGateway(ledger,replace(self.config(),reservation_accounting='settled'),
                'offline-secret',lambda *a:(sent.append(True) or Response(200,b'{"usage":{}}')))
            with self.assertRaises(Denied):gateway.handle('/v1/chat/completions',self.payload())
            with self.assertRaises(Denied):gateway.handle('/v1/chat/completions',self.payload()|{'max_tokens':9})
            self.assertEqual(len(sent),1);self.assertEqual(gateway.readiness()['reason'],'inspection_required')
            gateway.close()

    def test_readiness_reports_reserved_limit_without_spend_or_reset(self):
        from dataclasses import replace
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Path(temporary)/'native.sqlite';calls=[]
            cfg=replace(self.config(),total_nanodollars=200)
            gateway=NoRetryGateway(ledger,cfg,'offline-secret',lambda *a:(calls.append(True) or Response(200,b'{"choices":[],"usage":{"cost":0}}')))
            self.assertTrue(gateway.readiness()['ready'])
            gateway.handle('/v1/chat/completions',self.payload())
            before=ledger.read_bytes()
            for _ in range(2):
                state=gateway.readiness()
                self.assertFalse(state['ready']);self.assertEqual(state['reason'],'reservation_limit')
                self.assertEqual(state['reserved_usd'],'0.000000200')
                self.assertIn('OpenRouter',state['message'])
            self.assertEqual(before,ledger.read_bytes());self.assertEqual(len(calls),1)
            ledger.with_suffix('.paid-stop.json').write_text('{"stopped":true}')
            self.assertEqual(gateway.readiness()['reason'],'reservation_limit')
            gateway.close()

    def test_readiness_separates_stop_and_deadline(self):
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Path(temporary)/'native.sqlite'
            gateway=NoRetryGateway(ledger,self.config(),'offline-secret',lambda *a:self.fail('No transport expected'))
            ledger.with_suffix('.paid-stop.json').write_text('{"stopped":true}')
            self.assertEqual(gateway.readiness()['reason'],'inspection_required')
            gateway.clock=lambda:gateway.config.deadline_epoch
            self.assertEqual(gateway.readiness()['reason'],'deadline')
            gateway.close()

    def test_embedding_batch_reserves_each_genuine_vector_and_replays_without_charge(self):
        with tempfile.TemporaryDirectory() as temporary:
            cfg=Config(models=(Model(alias='openai/auto-ontology-embedding',actual_id='offline/embedding',kind='embedding',provider='offline',input_nanodollars_per_token=1,output_nanodollars_per_token=0,max_input_tokens=100,max_output_tokens=0,verification='offline context bounds'),),call_cap=10,per_call_nanodollars=100,total_nanodollars=1000,deadline_epoch=time.time()+60,timeout_seconds=1,max_request_bytes=4096,max_response_bytes=65536)
            calls=[]
            def transport(route,raw,*args):
                body=json.loads(raw);self.assertEqual(len(body['input']),1);self.assertEqual(body['dimensions'],2048)
                calls.append(body['input'][0]);return Response(200,json.dumps({'model':'offline/embedding','data':[{'index':0,'embedding':[.1]*2048}],'usage':{'prompt_tokens':3}}).encode())
            gateway=NoRetryGateway(Path(temporary)/'native.sqlite',cfg,'offline-secret',transport)
            payload={'model':'openai/auto-ontology-embedding','input':['first','second'],'input_type':'passage','truncate':'END','modality':'text'}
            first=json.loads(gateway.handle('/v1/embeddings',payload).body)
            replay=json.loads(gateway.handle('/v1/embeddings',payload).body)
            self.assertEqual(first,replay);self.assertEqual([d['index'] for d in first['data']],[0,1]);self.assertEqual(len(calls),2)
            with gateway._db() as db:self.assertEqual(db.execute('SELECT count(*),sum(reserved) FROM attempts').fetchone(),(2,200))
            gateway.close()

    @staticmethod
    def config():
        return Config(models=(Model(alias='openai/auto-ontology-reasoning',actual_id='offline/model',kind='chat',provider='offline',input_nanodollars_per_token=1,output_nanodollars_per_token=1,max_input_tokens=100,max_output_tokens=100,verification='offline test bounds'),),call_cap=10,per_call_nanodollars=200,total_nanodollars=2000,deadline_epoch=time.time()+60,timeout_seconds=1,max_request_bytes=4096,max_response_bytes=4096)

    @staticmethod
    def payload():
        return {'model':'openai/auto-ontology-reasoning','messages':[{'role':'user','content':'test'}],'max_tokens':10}

    def test_successful_lost_reply_replayed_across_restart_without_second_transport(self):
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Path(temporary)/'native.sqlite';calls=[];cfg=self.config()
            started=threading.Event()
            def transport(*args):
                calls.append(True)
                started.set()
                time.sleep(.05)
                return Response(200,b'{"choices":[],"usage":{"prompt_tokens":3}}')
            gateway=NoRetryGateway(ledger,cfg,'offline-secret',transport)
            from apps.factory_lab.extension_gateway_http import create_server
            server=create_server(gateway,'offline-dummy-token-123456')
            thread=threading.Thread(target=server.serve_forever);thread.start()
            try:
                conn=HTTPConnection('127.0.0.1',server.server_port,timeout=2)
                conn.request('POST','/v1/chat/completions',json.dumps(self.payload()),{'Authorization':'Bearer offline-dummy-token-123456','Content-Type':'application/json'})
                self.assertTrue(started.wait(2));conn.close()  # Actual lost HTTP peer.
                deadline=time.monotonic()+2
                while time.monotonic()<deadline:
                    with sqlite3.connect(gateway.cache) as db:
                        ready=db.execute("SELECT count(*) FROM requests WHERE state='completed'").fetchone()[0]
                    if ready:break
                    time.sleep(.01)
                self.assertTrue(ready)
            finally:
                server.shutdown();server.server_close();thread.join()
            gateway.close()
            again=NoRetryGateway(ledger,cfg,'offline-secret',transport)
            replay=again.handle('/v1/chat/completions',self.payload())
            self.assertEqual(replay.status,200);self.assertEqual(len(calls),1)
            with sqlite3.connect(ledger) as db:self.assertEqual(db.execute('SELECT count(*) FROM attempts').fetchone()[0],1)
            with sqlite3.connect(again.cache) as db:self.assertEqual(db.execute('SELECT hits FROM requests').fetchone()[0],1)
            again.close()

    def test_interrupted_attempt_blocks_new_request_after_restart(self):
        with tempfile.TemporaryDirectory() as temporary:
            ledger=Path(temporary)/'native.sqlite';cfg=self.config();calls=[]
            gateway=NoRetryGateway(ledger,cfg,'offline-secret',lambda *a:calls.append(True))
            with gateway._db() as db:
                db.execute("INSERT INTO attempts(started,route,alias,model,original,request,sha256,reserved) VALUES(?,?,?,?,?,?,?,?)",(time.time(),'/v1/chat/completions','openai/auto-ontology-reasoning','offline/model','{}','{}','offline',200))
            gateway.close()
            again=NoRetryGateway(ledger,cfg,'offline-secret',lambda *a:calls.append(True))
            with self.assertRaises(Denied):again.handle('/v1/chat/completions',self.payload())
            self.assertEqual(calls,[])
            with sqlite3.connect(ledger) as db:self.assertEqual(db.execute('SELECT count(*) FROM attempts').fetchone()[0],1)
            again.close()

    def test_persistent_stop_blocks_provider_retry_before_another_reservation(self):
        with tempfile.TemporaryDirectory() as temporary:
            ledger = Path(temporary)/'native.sqlite'
            config = Config(models=(Model(alias='openai/auto-ontology-reasoning',actual_id='offline/model',kind='chat',provider='offline',input_nanodollars_per_token=1,output_nanodollars_per_token=1,max_input_tokens=100,max_output_tokens=100,verification='offline test bounds'),),call_cap=10,per_call_nanodollars=200,total_nanodollars=2000,deadline_epoch=time.time()+60,timeout_seconds=1,max_request_bytes=4096,max_response_bytes=4096)
            calls=[]
            def transport(*args):
                calls.append(True)
                return Response(503,b'{"error":"offline failure"}')
            gateway = NoRetryGateway(ledger,config,'offline-secret',transport)
            payload={'model':'openai/auto-ontology-reasoning','messages':[{'role':'user','content':'test'}],'max_tokens':10}
            with self.assertRaises(Denied):gateway.handle('/v1/chat/completions',payload)
            gateway.close()
            again = NoRetryGateway(ledger,config,'offline-secret',transport)
            with self.assertRaises(Denied):again.handle('/v1/chat/completions',payload)
            self.assertEqual(len(calls),1)
            with sqlite3.connect(ledger) as db:self.assertEqual(db.execute('SELECT count(*) FROM attempts').fetchone()[0],1)
            again.close()


def test_operation_attribution_is_atomic_and_cross_operation_cache_is_free(tmp_path):
    from dataclasses import replace
    ledger = tmp_path/'native.sqlite'; observed = []
    def transport(*args):
        with sqlite3.connect(ledger) as db:
            observed.extend(db.execute('SELECT operation FROM attempt_operations').fetchall())
        return Response(200, b'{"usage":{"cost":0.000000001,"prompt_tokens":3}}')
    cfg = replace(NativeStopTests.config(), reservation_accounting='settled')
    gateway = NoRetryGateway(ledger, cfg, 'offline-secret', transport)
    try:
        gateway.handle('/v1/chat/completions', NativeStopTests.payload(), operation_id='a'*32)
        gateway.handle('/v1/chat/completions', NativeStopTests.payload(), operation_id='b'*32)
        assert observed == [('a'*32,)]  # linked before transport, not inferred by time window
        a, b = gateway.operation_usage('a'*32), gateway.operation_usage('b'*32)
        assert (a['attempts'], a['used'], a['reported'], a['held']) == (1, 1, 1, 0)
        assert a['provider_attempts'][0]['usage']['prompt_tokens'] == 3
        assert (b['attempts'], b['used'], b['reported']) == (0, 0, 0)
        assert len(b['cache_uses']) == 1 and b['provider_attempts'] == []
        with sqlite3.connect(ledger) as db:
            import pytest
            with pytest.raises(sqlite3.IntegrityError):
                db.execute("UPDATE attempt_operations SET operation=?", ('c'*32,))
    finally:
        gateway.close()


def test_failed_attempt_keeps_operation_hold_and_retry_never_spends_again(tmp_path):
    from dataclasses import replace
    import pytest
    sent = []
    gateway = NoRetryGateway(tmp_path/'native.sqlite',
        replace(NativeStopTests.config(), reservation_accounting='settled'), 'offline-secret',
        lambda *a: (sent.append(True) or Response(500, b'{"error":"offline"}')))
    try:
        with pytest.raises(Denied):
            gateway.handle('/v1/chat/completions', NativeStopTests.payload(), operation_id='a'*32)
        with pytest.raises(Denied):
            gateway.handle('/v1/chat/completions', NativeStopTests.payload(), operation_id='b'*32)
        assert len(sent) == 1
        a, b = gateway.operation_usage('a'*32), gateway.operation_usage('b'*32)
        assert (a['attempts'], a['held'], a['used']) == (1, 200, 200)
        assert a['provider_attempts'][0]['error'] == 'Denied'
        assert b['attempts'] == 0
    finally:
        gateway.close()


def test_invalid_operation_cannot_reuse_cache_or_spend(tmp_path):
    import pytest
    sent = []
    gateway = NoRetryGateway(tmp_path/'native.sqlite', NativeStopTests.config(), 'offline-secret',
        lambda *a:(sent.append(True) or Response(200,b'{"usage":{"cost":0}}')))
    try:
        gateway.handle('/v1/chat/completions', NativeStopTests.payload())  # legacy unattributed
        for operation in ('../escape', 'a'*31, True, '', 'A'*32):
            with pytest.raises(Denied):
                gateway.handle('/v1/chat/completions', NativeStopTests.payload(), operation_id=operation)
        assert len(sent) == 1
        assert gateway.operation_usage('a'*32)['attempts'] == 0
    finally:
        gateway.close()


def _scope_gateway(tmp_path, transport):
    from dataclasses import replace
    embedding = Model('openai/auto-ontology-embedding', 'offline/embed', 'embedding', 'offline',
                      1, 0, 100, 0, 'offline fixture', reservation_nanodollars=100)
    cfg = replace(NativeStopTests.config(), models=(*NativeStopTests.config().models, embedding),
                  max_response_bytes=1000000, reservation_accounting='settled')
    return NoRetryGateway(tmp_path/'native.sqlite', cfg, 'offline-secret', transport)


def _scope_post(config, payload):
    from urllib.parse import urlsplit
    parsed = urlsplit(config['endpoint'])
    conn = HTTPConnection(parsed.hostname, parsed.port, timeout=3)
    try:
        conn.request('POST', '/v1/chat/completions', json.dumps(payload),
            {'Content-Type':'application/json', 'Authorization':'Bearer '+config['token']})
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def test_borrowed_scope_http_uses_owned_budget_and_retains_private_cost(tmp_path):
    from apps.factory_lab.native_operation_gateway import NativeOperationGateway
    import pytest
    sent = []
    gateway = _scope_gateway(tmp_path, lambda *a:(sent.append(True) or Response(200,b'{"usage":{"cost":0.000000001}}')))
    scopes = NativeOperationGateway(gateway, tmp_path/'operations')
    try:
        with scopes.open('a'*32) as config:
            assert _scope_post(config, NativeStopTests.payload())[0] == 200
            # Browser/SDK payload cannot select an attributed operation ID.
            assert _scope_post(config, NativeStopTests.payload() | {'operation_id':'b'*32})[0] == 400
        receipt = scopes.receipt('a'*32)
        assert receipt['status'] == 'closed'
        assert receipt['usage']['attempts'] == 1 and receipt['usage']['reported'] == 1
        assert 'offline-secret' not in json.dumps(receipt) and config['token'] not in json.dumps(receipt)
        with pytest.raises(FileExistsError):
            with scopes.open('a'*32): pass
        with scopes.open('b'*32) as config:
            assert _scope_post(config, NativeStopTests.payload())[0] == 200
        assert scopes.receipt('b'*32)['usage']['attempts'] == 0
        assert len(scopes.receipt('b'*32)['usage']['cache_uses']) == 1
        assert len(sent) == 1  # borrowed scope did not reset campaign or close owner
    finally:
        gateway.close()


def test_embedding_batch_partial_failure_attributed_per_text(tmp_path):
    import pytest
    sent = []
    def transport(*a):
        sent.append(True)
        if len(sent) == 2: return Response(500, b'{"error":"offline"}')
        return Response(200, json.dumps({'data':[{'index':0,'embedding':[0.0]*2048}],
                                       'usage':{'cost':0.000000001}}).encode())
    gateway = _scope_gateway(tmp_path, transport)
    try:
        with pytest.raises(Denied):
            gateway.handle('/v1/embeddings', {'model':'openai/auto-ontology-embedding',
                'input':['first','second','third']}, operation_id='a'*32)
        usage = gateway.operation_usage('a'*32)
        assert len(sent) == 2 and usage['attempts'] == 2
        assert usage['reported'] == 1 and usage['held'] == 100 and usage['used'] == 101
        assert usage['unresolved_attempts'] == 0
    finally:
        gateway.close()


def test_operation_usage_keeps_inflight_reservation(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    started, release = threading.Event(), threading.Event()
    def transport(*a):
        started.set(); assert release.wait(3)
        return Response(200,b'{"usage":{"cost":0.000000001}}')
    gateway = _scope_gateway(tmp_path, transport)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(gateway.handle, '/v1/chat/completions', NativeStopTests.payload(), operation_id='a'*32)
            assert started.wait(2)
            usage = gateway.operation_usage('a'*32)
            assert usage['unresolved_attempts'] == 1 and usage['held'] == 200
            release.set(); future.result(timeout=3)
        assert gateway.operation_usage('a'*32)['unresolved_attempts'] == 0
    finally:
        release.set(); gateway.close()


def test_closing_signal_rejects_queued_request_before_inflight_drain(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from apps.factory_lab.native_operation_gateway import _Borrowed
    import pytest
    started, release = threading.Event(), threading.Event(); sent = []
    def transport(*a):
        sent.append(True); started.set(); assert release.wait(3)
        return Response(200,b'{"usage":{"cost":0.000000001}}')
    gateway = _scope_gateway(tmp_path, transport)
    borrowed = _Borrowed(gateway)
    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            running = pool.submit(borrowed.handle, '/v1/chat/completions', NativeStopTests.payload(), operation_id='a'*32)
            assert started.wait(2)
            queued = pool.submit(borrowed.handle, '/v1/chat/completions',
                NativeStopTests.payload() | {'max_tokens':9}, operation_id='a'*32)
            closing = pool.submit(borrowed.close)
            assert borrowed.closed.wait(2)  # closure signalled while first still blocked
            assert not closing.done()
            release.set(); running.result(timeout=3); closing.result(timeout=3)
            with pytest.raises(Denied): queued.result(timeout=3)
        assert len(sent) == 1
        assert gateway.operation_usage('a'*32)['attempts'] == 1
    finally:
        release.set(); gateway.close()
