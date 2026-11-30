# One actual live native QA probe
Independent methods/implementation review only own packet/output; no source edits, other reviews, gold/secrets or paid calls. This is execution review, not authorizationrequest. Existinguser shared20USDscope allocatednative10/workspace10 throughDec3 authorizes experimentalQA; latesthumanexplicitlyapproved actualsharedruntime refresh. Service active, earliernativequestion backend/worker/currentbinding/accounting andUI gatepassed. DoNOTconstructanotherGateway orresetledger. Onlyoperator authenticatedHTTP toownedexistingapp; bypass human10/day butcostsallcount. No duplicateactivework, no automaticretry. Rawprivatefields/credentials loadedatruntime, neverprinted.
Plan: one exactstockquestion same current11rowshoprev3 (not frozen180rowcommerce comparison). Existingnativecatalog notapprovedfieldoverlay; labelnative_catalog_only. Do notforce answer/SQL. Actual currentpublicOpenRouter endpoints fetched200, hashesretained. Google AIStudio standardcontext1048576/billingmax65536,prices0.75/3.75perM belowgate0.825/4.125; chatfullceiling1.135542272USD <=1.20hold. OpenAIembeddingcontext8192,0.13perM,fullceiling0.00106496<=0.0011hold,actual2048productionresponses enforced. Providerfixed/no fallback/max_price. Tokens output8192SDKrequest, gateallow16384 andbilling65536 conservative. UpstreamOpenAIalias SDK omitstemperature; NOTtemp0 efficacybenchmark. Questionwall180s/tool8/SQL4/retries1, followup sameepisode normal tool turns aren't providerretry. Loopup to8tools+lastturn andnudges; doNOTclaim10callcap or isolated$1subbudget. Entirecampaignremaining9.94161023 isbound,notexpectedcost. Nativecaps300incl39inherited,chat92/embed169,prior103attempts24chat79embed; allsettled. Readinessonlyfirstchatnotwholeepisode affordability; reachingcampaigncap preservesincompleteepisode. Globalbudgetcannotexceedexisting$10. No new funds.
Script freezes actualruntimequestion/startmarker beforeonepaidPOST, refusesreusemarker. HTTPtimeout330s preventsresubmission; durablekey retainedifambiguous inspect/pollreads only. Source/artifact/operationhashes verified, modelpricingdata andexpectations notsent. Posthocaccuracy/citation review separate; no evaluationgoldruntime. Registeredchecksarelocalsoftware ONLY, neverexecpaid script. Manualrunaftergates. PrimarypriceAPIavailabilitynotmodelqualityproof. Scope no actualreviewedimport/18questionrun, those remainmissing. Sourcefilesunchangedbythisphase.
## Exact runner
```python
"""One actual native question through the owned live gateway, never automatic retry."""
from pathlib import Path
import json,urllib.request,http.cookiejar,uuid,sqlite3,hashlib,time
from decimal import Decimal
from apps.factory_lab.extension_gateway import ledger_totals
root=Path.cwd();out=root/'_workspace/auto-ontology-native-paid-probe-20261125'
base=root/'_workspace/cloudflare-live-20261123';cfg=json.loads((base/'service/config.json').read_text());directory=Path(cfg['data_dir']);origin=json.loads((base/'current.json').read_text())['url']
budget=json.loads(Path(cfg['upstream']['budget']).read_text())['config']
assert not (out/'paid-start.json').exists(),'Existing attempt retained; manual inspection required, no relaunch'
assert budget['total_nanodollars']==10_000_000_000 and budget['deadline_epoch']==1796309999.0
assert budget['deadline_epoch']>time.time()+360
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
 with client.open(urllib.request.Request(origin+path,data=raw,headers=headers),timeout=330) as response:return json.load(response)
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
with sqlite3.connect((directory/'runtime/workspaces.sqlite').as_uri()+'?mode=ro',uri=True) as db:
 assert db.execute("SELECT count(*) FROM operations WHERE state='running'").fetchone()[0]==0
 old={r[0]:hashlib.sha256(repr(r).encode()).hexdigest() for r in db.execute('SELECT * FROM operations WHERE workspace=?',(workspace['id'],))}
 body={'action':'ask','id':workspace['id'],'revision':3,'request_key':'native-actual-'+uuid.uuid4().hex,
       'engine':'auto-ontology','question':'주문 가능한 수량이 남은 상품을 알려주세요'}
 with (out/'paid-start.json').open('x') as handle:json.dump({'request':body,'workspace_digest':workspace['digest'],'source_sha256':source['snapshot_sha256'],'before':before,'old_operations':old,'scope':'One actual native episode under existing native allocation USD10 / Dec3 deadline. Operator human-quota exempt, costs still count. No new allowance. No SQL/expected answer or posthoc gold sent.','source_access':'complete_registered_snapshot','native_limits':{'wall_seconds':180,'tools':8,'sql_runs':4,'model_retries':1},'remaining_native_allocation_usd':(budget['total_nanodollars']-budget['inherited_reserved_nanodollars']-before['used'])/1e9,'temperature':'pinned OpenAI alias SDK omits temperature; provider default, not verified zero','provider_retry':'none; original request key retained on failure','human_quota_before':config['shared']['quota']},handle,ensure_ascii=False,indent=2)
try:
 result=request('/api/workspace',body,True)
 (out/'paid-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
except Exception as exc:
 (out/'http-failure.json').write_text(json.dumps({'error_class':type(exc).__name__,'request_key':body['request_key'],'retry':'none','instruction':'inspect same durable key; never resend automatically'},indent=2))
 raise
finally:
 (out/'ledger-after.json').write_text(json.dumps(observe(),indent=2))
with sqlite3.connect((directory/'runtime/workspaces.sqlite').as_uri()+'?mode=ro',uri=True) as db:
 for oid,sha in old.items():assert hashlib.sha256(repr(db.execute('SELECT * FROM operations WHERE id=?',(oid,)).fetchone()).encode()).hexdigest()==sha
current=request('/api/workspace',{'action':'get','id':workspace['id'],'revision':None});assert current['digest']==workspace['digest']
print(json.dumps({'operation_id':result['operation']['id'],'state':result['operation']['state'],'request_key':body['request_key']}))
```
