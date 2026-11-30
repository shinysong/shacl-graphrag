# Actual approved-catalog aggregate question and saved-result rule review
Independent review only own packet/output, no source edits/other reviews/secrets/gold/tests/paidcalls. Goal fullnativeQA integration stillincomplete. PreviousactualbasecatalogQA succeeded, now actual8approveddescriptions officialimport+embedding/targetedvisibilityreferencepublished reviewed_overlay (2pending preserved). Need actualnaturalquestionusingnewmeaningversion, not claim betteranswers fromonecase. Newaggregatequestion current11rowshop, no SQL/answer/expectedrows supplied. Existingstandingnative10USD/Dec3allocation;144newattempts30chat114embed+39inherited,remaining9.92856560USD,0held/unresolved,globalcaps300incl inherited/chat92/embed169 remain. Operatorhumanquotaexempt butallcostcount. No newbudget/ledgerowner/fallback/autoretry/resources/push. Exactlyone new paid question episode, actual existing nativeworker limits180s/tools8/SQL4/modelretries1; globalcapsboundnotonecall. No temperature0claim: SDKomitsparameter. RetainedfreshprimarypricesfrompreviousQA/import checkedagain maxcontext/outputholds, no fabricated tokenizer. No benchmark; currentoperationalshopnot180rowfrozencommerce.
After saved completedquestion only, optional second *offline* native_question_reasoning API call over saved matched finalconnectorresult with explicit output-column literal mapping (text/exactinteger only, unsupportedcolumns omitted andmanifestretains), Row->Observation subclassaxiom/profileRDFS. This deliberately onlychecks existing boundedRDFS classification/projection/receipt; NOTbusinessSHACL/OWL-specificbenefit/truth/complete-source/answerimprovement. No new business-evidence or model calls by review. Snapshot integrity restoration may read schema/samples; those values are not added to rule input. Mappinglabelsnot inferred physicalSQLlineage; URIordinalfields explicitlyoperatordeclared. Preserve originalquestionbyteequivalence, actualrule/selectedresult/mapping/version/receipt/cost separately. Ifno returnedfinalresult orsupportedcolumns, retainunexecutedreviewreason; neverforcequery/repair. Allrawfailure/HTTPambiguity retainedandinspectsamekey, noautomaticresubmit. Existingnative_question_reasoning gatednative127tests andactualbinaryon authoredbackend, nowactualLLMoutput stillmissing. No UI mutationforreviewyet.
Runregisterednative tests beforemanualonce invocation. Exactrunner:
```python
"""One actual native question through the owned live gateway, never automatic retry."""
from pathlib import Path
import json,urllib.request,http.cookiejar,uuid,sqlite3,hashlib,time
from decimal import Decimal
from apps.factory_lab.extension_gateway import ledger_totals
root=Path.cwd();out=root/'_workspace/auto-ontology-reviewed-question-cycle-20261125'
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

def failure_record(exc,key):
 from urllib.error import HTTPError
 import base64
 record={'error_class':type(exc).__name__,'request_key':key,'retry':'none','instruction':'Inspect same durable key and live worker; never automatically resend'}
 if isinstance(exc,HTTPError):
  raw=exc.read(65537)
  record.update(http_status=exc.code,response_body_base64=base64.b64encode(raw[:65536]).decode(),response_truncated=len(raw)>65536,response_content_type=exc.headers.get('Content-Type'))
 elif isinstance(exc,OSError):record['errno']=exc.errno
 return record

request('/api/shared/login',{'pin':Path(cfg['pin_file']).read_text().strip()})
config=request('/api/config');csrf=config['csrf']
assert config['shared']['auto_ontology']['budget']['ready'] is True
workspace=request('/api/workspace',{'action':'get','id':'3b77e240949a4202f30607c62554a4d1','revision':None})
assert workspace['revision']==3 and not workspace['archived'] and workspace['native_questions']['enabled']
assert workspace['native_questions']['meaning_application']=='reviewed_overlay'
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
       'engine':'auto-ontology','question':'이 자료에 기록된 상품 수와 주문 가능 수량의 총합을 알려주세요.'}
 with (out/'paid-start.json').open('x') as handle:json.dump({'request':body,'workspace_digest':workspace['digest'],'source_sha256':source['snapshot_sha256'],'before':before,'old_operations':old,'scope':'One actual native episode under existing native allocation USD10 / Dec3 deadline. Operator human-quota exempt, costs still count. No new allowance. No SQL/expected answer or posthoc gold sent.','source_access':'complete_registered_snapshot','native_limits':{'wall_seconds':180,'tools':8,'sql_runs':4,'model_retries':1},'meaning_application':'reviewed_overlay','purpose':'One new aggregate question after actual approved-description import, not before-after efficacy. No gold/SQL/expected numbers sent.','remaining_native_allocation_usd':(budget['total_nanodollars']-budget['inherited_reserved_nanodollars']-before['used'])/1e9,'temperature':'pinned OpenAI alias SDK omits temperature; provider default, not verified zero','provider_retry':'none; original request key retained on failure','human_quota_before':config['shared']['quota']},handle,ensure_ascii=False,indent=2)
try:
 result=request('/api/workspace',body,True)
 (out/'paid-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
except Exception as exc:
 (out/'http-failure.json').write_text(json.dumps(failure_record(exc,body['request_key']),indent=2))
 raise
finally:
 (out/'ledger-after.json').write_text(json.dumps(observe(),indent=2))
with sqlite3.connect((directory/'runtime/workspaces.sqlite').as_uri()+'?mode=ro',uri=True) as db:
 for oid,sha in old.items():assert hashlib.sha256(repr(db.execute('SELECT * FROM operations WHERE id=?',(oid,)).fetchone()).encode()).hexdigest()==sha
current=request('/api/workspace',{'action':'get','id':workspace['id'],'revision':None});assert current['digest']==workspace['digest']
print(json.dumps({'operation_id':result['operation']['id'],'state':result['operation']['state'],'request_key':body['request_key']}))

# Optional actual existing rule runner over this saved final connector result only.
import base64,re
operation=result['operation'];native=operation.get('result') or {};answer=native.get('answer') or {}
selected=None
for index,execution in reversed(list(enumerate(native.get('sql_executions',[])))):
 if execution.get('status')=='returned' and isinstance(answer,dict) and re.sub(r'\s+',' ',execution.get('sql','')).strip()==re.sub(r'\s+',' ',answer.get('sql_code','')).strip() and answer.get('sql_response_from_db')==[execution.get('records_json')]:
  selected=(index,execution);break
if operation['state']!='completed' or selected is None:
 (out/'review-not-executed.json').write_text(json.dumps({'reason':'No verified completed final connector result; no fallback or new query'},indent=2))
else:
 index,execution=selected
 values=json.loads(execution['records_json']);columns=execution['result_columns'];mappings=[]
 for n,column in enumerate(columns):
  nonnull=[row[column] for row in values if row[column] is not None]
  if not nonnull:continue
  if all(type(value) is int for value in nonnull):dtype='integer'
  elif all(isinstance(value,str) for value in nonnull):dtype='text'
  else:continue
  mappings.append({'output_name':column,'predicate_iri':'urn:factory-lab:semantics:field'+str(n),'datatype':dtype})
 if not mappings:
  (out/'review-not-executed.json').write_text(json.dumps({'reason':'No supported selected literal columns; no coercion or new query'},indent=2))
 else:
  rule='<urn:factory-lab:semantics:Row> <http://www.w3.org/2000/01/rdf-schema#subClassOf> <urn:factory-lab:semantics:Observation> .'
  spec={'row_class_iri':'urn:factory-lab:semantics:Row','columns':mappings,'null_policy':'omit_with_manifest','subject_policy':'execution_row_ordinal','interpretation':'Explicit query result observations, not physical entity identity or inferred SQL lineage','limitations':['RDFS classification only; no applicable generic business Python/SHACL policy, external truth or answer repair']}
  review={'action':'native_question_reasoning','id':workspace['id'],'revision':3,'request_key':'native-saved-review-'+uuid.uuid4().hex,'question_operation_id':operation['id'],'execution_index':index,'projection_spec':spec,'ontology_base64':base64.b64encode(rule.encode()).decode(),'profile':'rdfs'}
  (out/'review-start.json').write_text(json.dumps(review,ensure_ascii=False,indent=2))
  try:
   reviewed=request('/api/workspace',review,True)
   (out/'review-result.json').write_text(json.dumps(reviewed,ensure_ascii=False,indent=2))
  except Exception as exc:
   (out/'review-http-failure.json').write_text(json.dumps(failure_record(exc,review['request_key'])));raise
  finally:
   after_review=observe();(out/'ledger-after-review.json').write_text(json.dumps(after_review,indent=2))
   before_review=json.loads((out/'ledger-after.json').read_text())
   (out/'review-ledger-comparison.json').write_text(json.dumps({'unchanged':after_review==before_review,'note':'Global ledger equality confirms no new provider attempts if no concurrent operations; mismatch retained, not attributed without inspection'},indent=2))
  unchanged=request('/api/workspace',{'action':'operation','id':workspace['id'],'operation_id':operation['id']})
  assert unchanged==operation,'Original answer must remain unchanged'
  print(json.dumps({'review_operation_id':reviewed['operation']['id'],'state':reviewed['operation']['state'],'new_model_calls':reviewed['operation'].get('result',{}).get('new_model_calls'),'new_business_evidence_queries':reviewed['operation'].get('result',{}).get('new_business_evidence_queries')}))

```

Revision: first independent implementation review c6cb79 REVISE because both HTTP error handlers discarded status/body; original retained, no calls launched. New failure_record saves HTTP status/contenttype/bounded64KiB raw bodybase64/truncation and sanitized errno/class, never headers/credentials; originaldurablekeys/noautomaticretry unchanged. Review ledger before/after separatelycompared; no-evidence/empty/null-onlycolumns skiptypedmapping rather thanunsupported vacuousintegerclaim.
Also corrected native_question_reasoning result metadata (source change): original_answer_modifiedFalse kept, removed misleading new_source_or_model_calls0. New fields new_model_calls0,new_business_evidence_queries0,source_integrity_checks='registry restore may read schema and samples; not added to rule evidence'. Existing _prepare restores registered source through adapter.create/schema/sample inspection, so doNOTclaim zero source reads. Actual rule input still exclusively selected saved rows/mapping/axioms. New three assertions in test_review_is_separate_durable_advice_and_replays_without_backend require these metadata fields. Existing profile/source/cancel/receipt implementation otherwise unchanged; allnative127tests registered for freshgate. This corrects claim boundaries, not new policy/lookup/answer repair. Full function source unchanged except displayed result fields above; provided dependencies remain unverified by abbreviated packet.

Execution prerequisite: optional native rule UI/backend source revision is independently reviewed under job3a7374 and registeredgatesarecurrentlyrunning. Actualpaidrunonlyafterthatgatecompleted andapprovedownedcurrent-shopservice restart loadsnewmetadata/withdrawcode, absoluteexpiry/budgets unchanged; originloadedfromactualcurrentURL atlaunch. Allcurrentcodefrozenbeforethisfresh executionreview. Prior0cd init consumedno role requests/checks/calls; supersededbythisfreshfreezeafterUI code. No extra publicsources/workspaces.
