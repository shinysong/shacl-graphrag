# One actual approved-description native import
Independent methods/implementation review only own packet/output, no source edits/other reviews/secrets/gold/paid calls. Existing current user-approved live service uses base native catalog; one actual stock QA completed with9newcalls, settledUSD0.01279672, source/currentworkspace/prioroperationsunchanged. This phase completes the missing actual approved-mapping->native import/embedding verification, not answer efficacy or new approval. Current shop example rev3 has8approved/2pending fields. Existing native allocationUSD10 throughDec3T14:59:59Z; usedincl inheritedUSD0.07118649, remaining9.92881351;112newattempts(30chat82embedding)+39inherited. Existing globalcaps300totalinclinherited/chat92/embed169 remain. Human10/day quota operator-exempt but monetary costs count. No new allowance and no new resources/push.
Exact service native_apply path was independently gated under runtime/reviewed-import/reference jobs: current immutable field review/source grants, pure reviewedmodel with isolated nativeIDs, official import_model(replace=False,embed=True), export/hash/targetedattributevisibility verifies descriptions, private pointer bound only after validated receipt, resolver requires completedoperation; cancellation/drift/failure retainspartialcatalogandblocksbrokenbinding instead ofsilentfallback. Import cannot approve pending fields/relations/calculations/SQL/access. Plainphysicalschema remainsvisible under separate whole-source grant. Whole approval8descriptions only, no newedit/approval. Current workspace and prior answers neverrewritten. Runtime API does not impose one-new-provider-call cap; existingglobalcampaigncaps arebound. Import600s, HTTP750s; ambiguityread-onlypollsamekey, neverresend. Existing modelprices/fullcontext conservativeholds samefreshprimary artifacts as just-completedactualQA, recheckedbyrunner. GenuineOpenAI2048 symmetricembedding; no claim NVIDIA asymmetricequivalence. May usemultipleembeddingsfortargetedvisibility. Failure partial catalogimport notrollbackortruth.
Current goal and latest explicit apply approval authorize actual mapping reuse. Only existing owned gateway viaauthenticatedoperatorPOST, nosecondNoRetryGateway. Successful pointer changes future questions toreviewed_overlay; oldnative_catalog_only answer keepsoriginalsemanticSHA. No paid question/followup automaticallyexecuted. No efficacy/benchmarkclaim. Runregisteredauto-ontology-question-tests beforemanualonePOST; no checkexecutesrunner.
Exact one-use runner:
```python
"""One actual native question through the owned live gateway, never automatic retry."""
from pathlib import Path
import json,urllib.request,http.cookiejar,uuid,sqlite3,hashlib,time
from decimal import Decimal
from apps.factory_lab.extension_gateway import ledger_totals
root=Path.cwd();out=root/'_workspace/auto-ontology-native-reviewed-paid-apply-20261125'
base=root/'_workspace/cloudflare-live-20261123';cfg=json.loads((base/'service/config.json').read_text());directory=Path(cfg['data_dir']);origin=json.loads((base/'current.json').read_text())['url']
budget=json.loads(Path(cfg['upstream']['budget']).read_text())['config']
assert not (out/'paid-start.json').exists(),'Existing attempt retained; manual inspection required, no relaunch'
assert budget['total_nanodollars']==10_000_000_000 and budget['deadline_epoch']==1796309999.0
assert budget['deadline_epoch']>time.time()+780
assert not (directory/'native-campaign.paid-stop.json').exists()
# Public primary-source prices retained separately, never sent to the model.
for model in budget['models']:
 data=json.loads((out/('chat-endpoints.json' if model['kind']=='chat' else 'embedding-endpoints.json')).read_text())['data']
 providers=[e for e in data['endpoints'] if e['tag']==model['provider']]
 assert len(providers)==1
 endpoint=providers[0];prices=endpoint['pricing']
 assert Decimal(prices['prompt'])*1_000_000_000<=model['input_nanodollars_per_token']
 assert Decimal(prices['completion'])*1_000_000_000<=model['output_nanodollars_per_token']
 assert endpoint['context_length']<=model['max_input_tokens']
 if model['kind']=='chat':
  assert endpoint['max_completion_tokens']<=model['billing_output_tokens']
  assert {'tools','tool_choice','max_tokens'}<=set(endpoint['supported_parameters'])
 reservation=model['reservation_nanodollars']
 ceiling=model['max_input_tokens']*model['input_nanodollars_per_token']+model['billing_output_tokens']*model['output_nanodollars_per_token']
 assert ceiling<=reservation

class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
client=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()));csrf=None

def request(path,body=None,operator=False):
 headers={'Origin':origin,'Content-Type':'application/json'}
 if csrf:headers['X-CSRF-Token']=csrf
 if operator:headers['X-Factory-Operator-Key']=(directory/'operator-test.key').read_text().strip()
 raw=None if body is None else json.dumps(body,ensure_ascii=False).encode()
 with client.open(urllib.request.Request(origin+path,data=raw,headers=headers),timeout=750) as response:return json.load(response)
request('/api/shared/login',{'pin':Path(cfg['pin_file']).read_text().strip()})
config=request('/api/config');csrf=config['csrf']
assert config['shared']['auto_ontology']['budget']['ready'] is True
workspace=request('/api/workspace',{'action':'get','id':'3b77e240949a4202f30607c62554a4d1','revision':None})
assert workspace['revision']==3 and not workspace['archived'] and workspace['native_questions']['enabled']
source=workspace['draft']['database'];assert cfg['upstream']['questions']['source_grants'][source['source_id']]==source['snapshot_sha256']

def observe():
 with sqlite3.connect((directory/'native-campaign.sqlite').as_uri()+'?mode=ro',uri=True) as db:
  totals=ledger_totals(db,budget['reservation_accounting'])
  totals['routes']=dict(db.execute('SELECT route,count(*) FROM attempts GROUP BY route'))
  totals['unresolved']=db.execute('SELECT count(*) FROM attempts a LEFT JOIN completions c ON c.attempt=a.id WHERE c.attempt IS NULL').fetchone()[0]
  return totals
before=observe();assert before['unresolved']==0
assert workspace['native_questions']['apply_enabled'] is True
with sqlite3.connect((directory/'runtime/workspaces.sqlite').as_uri()+'?mode=ro',uri=True) as db:
 assert db.execute("SELECT count(*) FROM operations WHERE state='running'").fetchone()[0]==0
 old={r[0]:hashlib.sha256(repr(r).encode()).hexdigest() for r in db.execute('SELECT * FROM operations WHERE workspace=?',(workspace['id'],))}
body={'action':'native_apply','id':workspace['id'],'revision':workspace['revision'],'request_key':'native-approved-apply-'+uuid.uuid4().hex}
with (out/'paid-start.json').open('x') as handle:json.dump({'request':body,'before':before,'workspace_digest':workspace['digest'],'source_sha256':source['snapshot_sha256'],'old_operations':old,'scope':'Existing USD10 native allocation/Dec3 deadline. Apply only current already-approved field descriptions using official import on isolated IDs, embedding and targeted visibility verification; no new field/relation/query approvals. Public activation approved by human. Do not modify prior native result. No question, gold, SQL or expected answer sent.','failure_policy':'no automatic retry, partial catalog commits retained, failed publication never silent fallback','quota_before':config['shared']['quota']},handle,ensure_ascii=False,indent=2)
try:
 result=request('/api/workspace',body,True)
 (out/'paid-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
except Exception as exc:
 (out/'http-failure.json').write_text(json.dumps({'error_class':type(exc).__name__,'request_key':body['request_key'],'instruction':'Inspect same durable key and live worker; never automatically resubmit'},indent=2))
 raise
finally:
 (out/'ledger-after.json').write_text(json.dumps(observe(),indent=2))
with sqlite3.connect((directory/'runtime/workspaces.sqlite').as_uri()+'?mode=ro',uri=True) as db:
 for oid,sha in old.items():assert hashlib.sha256(repr(db.execute('SELECT * FROM operations WHERE id=?',(oid,)).fetchone()).encode()).hexdigest()==sha
current=request('/api/workspace',{'action':'get','id':workspace['id'],'revision':None});assert current['digest']==workspace['digest']
(out/'workspace-after.json').write_text(json.dumps(current,ensure_ascii=False,indent=2))
print(json.dumps({'operation_id':result['operation']['id'],'state':result['operation']['state'],'request_key':body['request_key'],'native_questions':current['native_questions']}))

```
