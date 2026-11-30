# Native embedding query role compatibility
Read only own packet, write only own result. No source edits, other reviews, gold, secrets or paid calls.
Full objective actual upstream QA incomplete. This scoped change fixes a source-confirmed blocker: pinned NVIDIA auto-ontology ee42eff638ebd136c1c4fe4ab290785f912bb4bc Apache-2.0 uses utils.embedding.embed_texts(...input_type=query) for Retriever._embed_query; ingestion uses passage. Previous adapter rejected query before transport. Both query/passage now explicitly accepted; NVIDIA input_type removed for existing configured OpenAI text-embedding-3-large 2048 symmetric endpoint. This is endpoint compatibility, not asymmetric NVIDIA model equivalence, effectiveness or natural retrieval correctness. No prefix invented, vector dimensions and values not padded/truncated. Unknown roles denied. Source pin source tree unchanged.
Gateway preserves original raw request in existing ledger and only removes accepted options from forwarded body; no budget/lock/model/pricing/cache changes. Existing NoRetryGateway owns campaign and caches raw requests; tests use isolated fakeprovider, no liveledger/service activation.
Direct new regression executed real pinned Python/SDK embed_texts over actual loopbackHTTP into existing gateway; authored fake vectors, 0 genuine provider calls. Test passed (1 test 2.451s). New API-model production calls remain unexecuted. Surrounding existing accounting/cache/transport source omitted; independently reviewed earlier but do not infer completeness from it. Full gate runs shared-workspace-tests, workspace-extension-pytest, auto-ontology-question-tests. SDK success doesn't prove semanticsearch or modelQA.
## Exact adaptation boundary
```python
        if embedding:
            allowed = {"model", "input", "dimensions", "encoding_format", "input_type", "truncate", "modality"}
            inputs = body.get("input")
            if isinstance(inputs, str):
                inputs = [inputs]
            if not isinstance(inputs, list) or len(inputs) != 1 or not all(isinstance(x, str) and x for x in inputs):
                raise Denied("embedding requires exactly one nonempty text")
            if "input_type" in body and body["input_type"] not in ("query", "passage"):
                raise Denied("unsupported NVIDIA embedding setting")
            body.pop("input_type", None)
            for key, expected in (("truncate", "END"), ("modality", "text")):
                if key in body and body[key] != expected:
                    raise Denied("unsupported NVIDIA embedding setting")
                body.pop(key, None)
            if body.get("dimensions", 2048) != 2048 or body.get("encoding_format", "float") != "float":
                raise Denied("2048 float embeddings required")
            body.update(dimensions=2048, encoding_format="float")
            output = 0
```
## Exact new SDK regression (imports included)
```python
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

```
## Actual pinned source call
retriever.Retriever._embed_query calls embed_texts([text], self.embed_params, "query", timeout=_QUERY_TIMEOUT_S, retries=0)[0]. embed_texts calls OpenAI.embeddings.create(model=params.model_name,input=[prefix+stripped[i] for i in indices],encoding_format="float",extra_body={"input_type":input_type,"truncate":"END","modality":params.embed_modality},timeout=...,extra_headers=...). Actual SDK probe verifies this request shape using installed pinned source; actual provider is fake.
