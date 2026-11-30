# Existing native saved-result reasoning UI
Independent methods/implementation review onlyownpacket/output; no sourceedits/otherreviews/secrets/gold/tests/paidcalls. User goal needs separateadvisorylayer notautomaticanswerrepair. Existing native_question_reasoning service gated17?previous16tests andrealbinaryonauthoredbackend, actualLLMoutputreviewstillpending. Current actualpublicQA usedbasecatalog,8approveddescriptions nowactuallyindexed/publishedreviewed_overlay; no new paidcallsbythisUIphase. Latesthumanexplicitlyapproved current shopruntime/UI application andnewURL; approvalpersistsforroutinefix/restartcurrentconfigonly, no extra sources/publicdata/newbudget/deadline/push. Native $10allocation Dec3unchanged andexclusiveownerpreservedonrestart.
Changes: collapsed optionalpanel in savednativequestiondetails. User selectsactualreturnedconnectorquery(defaultfinalpayloadmatch), choosesreturnedcolumns/text-or-integerexplicitmapping/predicateIRIs/rowclass/RDFSaxioms/profile. Default Row subclassObservation ONLYdemonstratesclassification, no businessvalidation/SHACL/OWL-specifictruth. Unsafe/unsupported/allnullvaluecolumns defaultunchecked; backendauthoritativevalidation/nocoercion. No query rerun or hidden source evidence; schema/sampleintegrityrestoration separateandnotruleinput. Results/receipts/rawbindingsvisibleasseparate immutableoperation; originalanswerunchanged. Historicalsource/meaningversions disabledwhenknownmismatch; backendrechecks exactcurrentbindings. OWL-RLprofile inputstillboundedRDFSaxioms, explicitnotice. Existing fixed executorandapproved-queryreasoning remainunchanged. Unavailable reasoner/source/no rows retain explanatory disabled/empty state. Puretext DOMtable unchanged, noHTMLinjection.
Frontend adds native_question_reasoning to reviewedActions,cancellableExecutionKinds; strict recoverypayload fields andprogresslabel; reviewedSubmit resultstaysquestionstab andoriginalchat; noautomaticretry/fallback. Backend withdraw_pending fieldregistry now includes native action so an unstartedrecoveredrequest can be cancelledwithoutchild. New prepared-fixture regression verifiescancelled+replay+no runner+questionunchanged. Existing metadata corrected: remove misleadingnew_source_or_model_calls0; add new_model_calls0,new_business_evidence_queries0,source_integrity_checks='registry restore may read schema and samples; not added to rule evidence'. Actual integrityrestoration includes SQLiteprofile reads; neverclaimzeroDBreads.
Registered native tests/sharedtests/workspaceextensions/UIselector+payloadtests/node/ops tests to runafterreview. Local native-reasoning17+table1passed18total; recoverypayloadnewtestpass; no registeredcheckoractualbrowser resultyetforthisfreeze. LocalsoftwaretestsnotQAeffectiveness. ActualnewaggregatepaidQA+localruleexecution is separateexecutionreview/runner, NOTthischeck. Restart requiredaftergate toloadbackendmetadata/withdraw changes; preservescurrentownedservice/campaign/config/deadline andcurrent11rowshoponly. No secondGateway/resetledger. Allfailureskept.
ExactnewUIhelpers:
```js
function nativeReasoningResult(op){
 const r=op.result||{},card=el('article',undefined,'card native-rule-result');card.dataset.nativeReview=op.id;
 card.append(el('h3','선택한 조회 결과의 규칙 검토'),badge(op.state));
 if(op.summary_only){card.append(button('저장된 규칙 검토 불러오기',()=>task(()=>openSavedOperation(state.current.id,op.id))));return card;}
 if(op.error)card.append(operationError(op.error));
 card.append(kv({'검토 범위':'저장된 SQL 결과 행과 사용자가 선언한 매핑·공리','상태':r.phase||op.state,'원래 답변 수정':r.original_answer_modified===false?'없음':'미확인','프로파일':r.profile||op.request?.profile||'미확인','업무 Python·SHACL':'적용할 공통 업무 정책 없음 · 미검사','독립 증명서 검증':r.certificate_verification||'미실행'}));
 const statements=r.derived_statements||[];if(statements.length)card.append(table(['추가된 문장','용도'],statements.slice(0,100).map(v=>[v.triple,v.classification==='query_row_classification'?'선택 결과 행의 분류':'기타 도출 문장'])));
 card.append(el('p','원본 객체의 사실성·조회 완전성·답변 정확도를 판정하지 않습니다. OWL-RL 프로파일을 선택해도 현재 입력 공리는 제한된 RDFS 범위만 지원합니다.','muted'),detail('입력 매핑·규칙',op.request),detail('선택 결과·원본 지문·검토 영수증',r));return card;
}
function nativeReasoningPanel(op){
 const r=op.result||{},w=state.current,panel=el('details',undefined,'native-rule-panel');panel.dataset.nativeRulePanel=op.id;panel.append(el('summary','선택한 SQL 결과의 규칙 검토 · 선택 사항'));
 panel.append(el('p','원래 답변을 보존하고, 선택한 조회 결과에만 명시한 매핑과 규칙을 적용합니다. 기본 예제는 결과 행을 Observation으로 분류할 뿐 업무 오류를 검사하지 않습니다.','muted'));
 const disabled=!mutable()||op.state!=='completed'||op.revision!==w.revision||!w.native_questions?.enabled||!w.local_reasoning?.enabled||r.meaning_application!==w.native_questions.meaning_application;
 if(disabled)panel.append(el('p','현재 자료·의미 모델과 일치하는 완료 기록 및 로컬 추론기 연결이 필요합니다. 과거 답변은 유지하며 새 조회로 바꾸지 않습니다.','muted'));
 const executions=r.sql_executions||[],available=executions.map((q,i)=>[q,i]).filter(([q])=>q.status==='returned'&&typeof q.records_json==='string'&&Array.isArray(q.result_columns));
 if(!available.length){panel.append(el('p','검토할 반환 결과가 없습니다.','muted'));return panel;}
 const key=reviewedKey()+':native-review:'+op.id;let saved=reviewedUI.forms.get(key);
 if(!saved){
  const final=available.filter(([q])=>r.answer?.sql_response_from_db?.[0]===q.records_json).at(-1)||available[0];
  saved={execution_index:final[1],row_class_iri:'urn:factory-lab:semantics:Row',ontology:'<urn:factory-lab:semantics:Row> <http://www.w3.org/2000/01/rdf-schema#subClassOf> <urn:factory-lab:semantics:Observation> .',profile:'rdfs',columns:{}};reviewedUI.forms.set(key,saved);
 }
 const execution=executions[saved.execution_index],pick=el('select');pick.setAttribute('aria-label','검토할 SQL 조회');for(const [q,i] of available){const option=el('option',`조회 ${i+1} · ${q.row_count}행`);option.value=String(i);pick.append(option);}pick.value=String(saved.execution_index);pick.addEventListener('change',()=>{saved.execution_index=Number(pick.value);render();});panel.append(field('검토할 SQL 조회',pick),detail('선택한 SQL',execution.sql));
 let rows;try{rows=JSON.parse(execution.records_json);}catch{rows=[];}
 const controls=[];for(const [i,name] of execution.result_columns.entries()){
  const values=Array.isArray(rows)?rows.map(row=>row?.[name]).filter(value=>value!==null):[];
  const integer=values.length>0&&values.every(value=>Number.isSafeInteger(value)),text=values.length>0&&values.every(value=>typeof value==='string');
  const ck=saved.execution_index+':'+name;const mapping=saved.columns[ck]||{enabled:integer||text,predicate:'urn:factory-lab:semantics:field'+i,datatype:integer?'integer':'text'};saved.columns[ck]=mapping;
  const use=el('input');use.type='checkbox';use.checked=mapping.enabled;use.setAttribute('aria-label',name+' 검토에 포함');use.addEventListener('change',()=>mapping.enabled=use.checked);
  const type=el('select');type.setAttribute('aria-label',name+' 값 유형');for(const [value,label] of [['text','텍스트'],['integer','정수']]){const option=el('option',label);option.value=value;type.append(option);}type.value=mapping.datatype;type.addEventListener('change',()=>mapping.datatype=type.value);
  const predicate=el('input');predicate.value=mapping.predicate;predicate.setAttribute('aria-label',name+' 검토 속성 URI');predicate.addEventListener('input',()=>mapping.predicate=predicate.value);
  const line=el('div',undefined,'native-rule-column');line.append(el('strong',name),field('검토에 포함',use),field('값 유형',type),field('검토 속성 URI',predicate));panel.append(line);controls.push([name,mapping]);
 }
 const rowClass=el('input');rowClass.value=saved.row_class_iri;rowClass.setAttribute('aria-label','결과 행의 분류 URI');rowClass.addEventListener('input',()=>saved.row_class_iri=rowClass.value);
 const ontology=el('textarea');ontology.value=saved.ontology;ontology.rows=4;ontology.setAttribute('aria-label','선택 결과에 적용할 RDFS 공리');ontology.addEventListener('input',()=>saved.ontology=ontology.value);
 const profile=el('select');profile.setAttribute('aria-label','선택 결과 검토 프로파일');for(const value of ['rdfs','owl-rl']){const option=el('option',value);option.value=value;profile.append(option);}profile.value=saved.profile;profile.addEventListener('change',()=>saved.profile=profile.value);
 panel.append(field('결과 행의 분류 URI',rowClass),field('선택 결과에 적용할 RDFS 공리',ontology),field('프로파일 · 입력 공리 범위는 RDFS',profile));
 const run=button('이 매핑과 규칙으로 별도 검토',()=>task(async()=>{
  const columns=controls.filter(([,mapping])=>mapping.enabled).map(([name,mapping])=>({output_name:name,predicate_iri:mapping.predicate,datatype:mapping.datatype}));if(!columns.length)throw Error('검토할 출력 열을 하나 이상 선택하세요.');
  const spec={row_class_iri:saved.row_class_iri,columns,null_policy:'omit_with_manifest',subject_policy:'execution_row_ordinal',interpretation:'사용자가 선택한 SQL 결과 행의 명시적 매핑. 원본 객체나 SQL 계보를 추정하지 않음',limitations:['선택 결과의 분류 규칙만 적용. 업무 Python·SHACL, 사실성, 완전성 검사 아님']};
  const encoded=btoa(Array.from(new TextEncoder().encode(saved.ontology),byte=>String.fromCharCode(byte)).join(''));
  await reviewedSubmit('native_question_reasoning',{question_operation_id:op.id,execution_index:saved.execution_index,projection_spec:spec,ontology_base64:encoded,profile:saved.profile});
 }));submissionControl(run,disabled);panel.append(run);
 for(const review of w.operations.filter(v=>v.kind==='native_question_reasoning'&&v.request?.question_operation_id===op.id))panel.append(nativeReasoningResult(review));return panel;
}

```
Exactnewrecoveryvalidation:
```js
 if(action==='native_question_reasoning'){
  const fields=['question_operation_id','execution_index','projection_spec','ontology_base64','profile'];
  return payload&&typeof payload==='object'&&!Array.isArray(payload)&&Object.keys(payload).length===fields.length&&fields.every(k=>Object.hasOwn(payload,k))&&typeof payload.question_operation_id==='string'&&/^[a-f0-9]{32}$/.test(payload.question_operation_id)&&Number.isInteger(payload.execution_index)&&payload.execution_index>=0&&payload.projection_spec&&typeof payload.projection_spec==='object'&&!Array.isArray(payload.projection_spec)&&typeof payload.ontology_base64==='string'&&payload.ontology_base64.length<=400000&&['rdfs','owl-rl'].includes(payload.profile);
 }

```
Other exact frontend changes: add native_question_reasoning string to cancellableExecutionKinds and reviewedActions sets; add actionto questionstab selection in reviewedSubmit; add cancellable progress text identifying selectedsavedSQL rulecheck andno newanswer; nativeQuestionResult appends nativeReasoningPanel beforelimitations; operationContent firstdispatchesnativekindto nativeReasoningResult. No changes to API transport/auth/engine/defaultselector. Backend exactchanges:
```python
fields.update({name:required-{'id','revision','request_key'} for name,required in {**DOCUMENT_ACTIONS,**QUERY_ACTIONS,**REASONING_ACTIONS,**SCOPE_ACTIONS,NATIVE_REASONING:NATIVE_REASONING_FIELDS}.items() if 'request_key' in required})
# native_question_reasoning result dictionary only
'original_answer_modified': False, 'new_model_calls': 0,
'new_business_evidence_queries': 0,
'source_integrity_checks': 'registry restore may read schema and samples; not added to rule evidence',

```
Exactnewbackendregression:
```python
def test_unstarted_review_can_be_withdrawn_without_rule_execution(prepared):
    service, row, question, request, backend, calls = prepared
    payload={k:v for k,v in request.items() if k not in ('action','id','revision','request_key')}
    withdrawn=service.handle({'action':'withdraw_pending','id':row['id'],'revision':row['revision'],
        'request_key':request['request_key'],'kind':'native_question_reasoning','request':payload})
    assert withdrawn['operation']['state']=='cancelled'
    replay=service.handle(request)
    assert replay['reused'] and replay['operation']==withdrawn['operation']
    assert not calls
    assert service.store.operation(row['id'],question['id'])==question

```
Metadata assertions added after original_answer_modifiedFalse in existingparameterizedreplaytest: new_model_calls==0,new_business_evidence_queries==0, source_integrity_checks contains schema and samples.
Exactnewfrontendtest:
```python
def test_native_review_recovery_payload_preserves_exact_request_shape():
    code=Path('apps/factory_lab/public_static/workspace.js').read_text()
    helper=code[code.index('function validReviewedPayload('):code.index('function markReviewedDirty(')]
    checks=r'''
const assert=require('node:assert/strict');
const payload={question_operation_id:'a'.repeat(32),execution_index:2,projection_spec:{columns:[]},ontology_base64:'YWJj',profile:'rdfs'};
const check=p=>validReviewedPayload('native_question_reasoning',p);
assert.equal(check(payload),true);
assert.equal(check({...payload,profile:'owl-rl'}),true);
for(const changed of [{...payload,extra:true},{...payload,question_operation_id:'other'},{...payload,execution_index:-1},{...payload,execution_index:1.5},{...payload,projection_spec:[]},{...payload,profile:'unknown'},{...payload,ontology_base64:'x'.repeat(400001)}])assert.equal(Boolean(check(changed)),false);
'''
    result=subprocess.run(['node','-e',helper+checks],text=True,capture_output=True)
    assert result.returncode==0,result.stderr

```
