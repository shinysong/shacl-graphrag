# Native chat UI and recovery
Independentproduct/methods andimplementationreview: ownpacket/outputonly, no sourceedits/otherreviews/secrets/gold/paidcalls. Fullgoal incomplete. No publicactivation/modelcalls. Existingtrustedruntime/backendreviewedseparately; this is samechatengine UI, readable response object handling, SQL/cost/version/review details, recoveryenginepreservation and cancelled-publication regression. No upstreamcodecopied.
Existing runtime exactsource grants areoperator-only, nativecatalogwhole-sourceaccess separatefieldmeaningreviews; native_apply schema{action,id,revision,request_key}, operationkindnative_meaning_application request{draft_digest}, currentrev+source/cancel/version checks andcompleted-applied pointer. Basecatalog uses native_catalog_only; applycopiesapprovedfielddescriptions withrealimport/embedding/targetedvisibility before reviewed_overlay. Newbackend optionalNativeOperationGateway sameownedcampaign withactualattempt/cacheseparatecosts. None ofthat realnativeexecution hasrun. Existingglobal publicbudget$20 splitnative10/workspace10 throughDec3, humanquota10/day, operatorqueriesnotdailyquota butallcostsincap. No newapproval fromgoal.
UI always visiblychooses fixed orauto-ontology, defaultfixed, nativeoptiondisabledifservercapabilityfalse. Doesnotautomaticallyswitchenginewhenunavailable. Choice storedperworkspace in-memorymap; pendingrequest preservesnativeengine acrossreload/resend/withdraw. Serverrequest omitsengineforlegacyfixedexactrequest compatibility. Native_apply explicitembeddingcostconfirm, durablependingrootdraft_digest+emptyHTTPpayload; recoverykindmapsnative_apply→native_meaning_application andpayload→{draft_digest}; APIstillno browserpath/grant/config.
Actualsourceinspected nativefinal_response isdict{response,sql_code,sql_columns,sql_response_from_db}; nativeAnswerText uses response text without changingstoredanswer. rawunknownobject prettyJSON ratherthan[objectObject]. SQLexecutions actualstatus (accepted_not_run/executed_empty etc), costreportedvsheld in nanodollars→USD, no additionalreviewexecuted shownexplicitly. Rawcredentials/context never addedtoUI. answerNode usesexistingMarkdownparser+DOMPurify withHTMLescaping; unchanged omitted. Nativecontract/SQLconformance nottruth.
Direct actual localChromium159browser at1440/390 withactualAPI→controller→borrowedgateway→supervisor butAUTHOREDimportfixture+fakeNativeWorker, providerattempts0. Both enginechoice/ShiftEnternewline/Enterask/cleardraft/responseobjecttext/SQLcostdetails/nooverflow, reloadnoexecution; deliberatelyabortonePOST, manualrecoverpreservesnativeengine(noauto reissue), disableextensionthenreloadnoexecution. Screenshotvisualchecked, engine fontinitiallyinheritedfontsize0 (fixedCSS); footerupdatedtowhole-sourcegrant. Browserfailurespreserved: initialsys.pathmissingapps; selector matchedhiddenduplicateanswer too (test .first fixed). These observationsnotactualLLM/semanticretrieval orperformanceclaims.
Privatebrowser.py/hash/results below: notregisteredruntimecheck, originaltestimports/sharedfixtures omittedunverified. Registeredchecks planned workspace-ui-syntax(node--check),auto-ontology-question-tests,shared-workspace-tests,workspace-extension-pytest,research-ops-tests. Addedstaticcheckallowlist+exacttestnames assertion; no shell/dynamicagentcommands. New backendtest monkeypatches_save to requestcancelAFTERpointerwrite; cancelledopretainsfilebutcapabilityfalse, nofallback/newimport orquestion success. Nativecurrent sharedliveconfigunchanged.

## composer exact source
```javascript
function questionForm(){
 const box=el('article',undefined,'card question-composer'),info=state.current.model_questions||{},native=state.current.native_questions||{};
 state.questionEngines??=new Map();const engine=select([['fixed','기존 조회 도구'],['auto-ontology','NVIDIA · 의미 검색과 SQL']],state.questionEngines.get(state.current.id)||'fixed');engine.setAttribute('aria-label','질문 실행기');engine.querySelector('[value=auto-ontology]').disabled=!native.enabled;engine.disabled=!mutable();engine.addEventListener('change',()=>{state.questionEngines.set(state.current.id,engine.value);render();});const enabled=engine.value==='auto-ontology'?native.enabled:info.enabled;box.dataset.composerWorkspace=state.current.id;
 box.setAttribute('aria-label','메시지 작성');if(!enabled)box.append(el('p','선택한 실행기가 비활성 상태입니다. 저장된 대화와 직접 조회 도구를 확인할 수 있습니다.','muted'));
 const question=el('textarea');question.maxLength=6000;question.rows=2;question.placeholder='이 저장소에 어떤 자료가 있나요? 또는 확인할 대상과 조건을 적어주세요';question.setAttribute('aria-label','자료에 대한 질문');
 const draftKey='operations-question-draft-'+state.current.id;question.value=state.chatPending?.workspace===state.current.id?'':recalled(draftKey)||'';
 const cursor=state.questionCursors?.get(state.current.id);if(cursor?.value===question.value){question.setSelectionRange(cursor.start,cursor.end,cursor.direction);question.scrollTop=cursor.scroll;}
 question.addEventListener('input',()=>remember(draftKey,question.value));
 const run=button('질문 보내기',()=>{
  if(!question.value.trim())return;
  if(window.confirm(engine.value==='auto-ontology'?'등록한 DB 스냅샷 전체의 스키마·검색 근거와 질문을 외부 모델에 보냅니다. NVIDIA가 SQL을 생성·검사하고 읽기 전용으로 조회합니다. 여러 번 호출할 수 있으며 기존 캠페인 한도를 사용합니다. 자동 재시도·실행기 전환은 하지 않습니다. 진행할까요?':'질문과 조회에 필요한 식별자·근거를 외부 모델에 보냅니다. 공유 예산에서 질문에 따라 최대 4회 호출하며 자동 재시도하지 않습니다. 진행할까요?'))askQuestion(question.value,crypto.randomUUID(),state.current.revision,engine.value);
 },'primary');submissionControl(run,!mutable()||!enabled);question.disabled=!mutable();
 question.addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();if(!run.disabled)run.click();}});
 const engineField=field('질문 실행기',engine);engineField.className='chat-engine-control';box.append(engineField);if(isDatabaseWorkspace()){const note=el('details',undefined,'question-scope');note.append(el('summary','NVIDIA 의미 모델 연결 상태'),el('p',native.notice||'NVIDIA 질문 실행기가 연결되지 않았습니다.','muted'));if(native.apply_enabled){const apply=button('승인한 필드 설명을 검색에 반영',()=>{if(window.confirm('현재 버전에서 승인한 필드 설명만 새 의미 모델에 반영하고 임베딩합니다. 유료 호출이 생길 수 있습니다. 관계·계산식·조회 권한을 승인하는 작업은 아닙니다. 진행할까요?'))task(()=>reviewedSubmit('native_apply',{}));});submissionControl(apply,!mutable());note.append(apply);}box.append(note);}box.append(field('메시지',question));
 const examples=el('div',undefined,'question-examples');examples.setAttribute('aria-label','질문 예시 · 입력만 합니다');
 for(const [title,text] of [['자료 개요','이 저장소에 어떤 자료가 있는지 구조와 샘플을 살펴보고 설명해 주세요.'],['가능한 질문','이 저장소에서 지금 답할 수 있는 질문과 추가 검토가 필요한 질문을 알려 주세요.'],['검토 대기','아직 검토하거나 승인해야 할 항목과 그 이유를 알려 주세요.']]){
  const example=button(title,()=>{if(question.value.trim()&&question.value!==text&&!window.confirm('작성 중인 질문을 이 예시로 바꿀까요?'))return;question.value=text;remember(draftKey,text);question.focus();question.setSelectionRange(text.length,text.length);});example.disabled=!mutable();examples.append(example);
 }
 const composerActions=el('div',undefined,'chat-composer-actions');composerActions.append(el('span','Enter 전송 · Shift+Enter 줄바꿈','muted'),run);box.prepend(examples);box.append(composerActions,el('p',`질문마다 독립 실행 · 이전 대화는 모델에 자동 전달되지 않습니다.${engine.value==='auto-ontology'?' · NVIDIA 실제 질문 경로':info.enabled?' · '+info.model:''}`,'chat-composer-note'));const scope=el('details',undefined,'question-scope');scope.append(el('summary','자료 탐색과 업무 조회의 범위'),el('p','자료 구조·샘플·검토 상태는 승인 전에도 탐색할 수 있습니다. 탐색 결과가 업무 조회의 승인이나 원본의 사실성·완전성 확인을 뜻하지는 않습니다.','muted'),el('p',isDatabaseWorkspace()?(engine.value==='auto-ontology'?'질문마다 의미 검색과 SQL 생성·검사·읽기 전용 조회를 실행합니다. SQL 실행은 질문 해석이나 답변의 정확성을 보증하지 않습니다.':'모델이 한 번에 최대 4개, 전체 최대 8개의 탐색·승인한 열의 조건 조회·승인된 질의를 선택합니다. SQL이나 새 질의를 만들지 않습니다. 질문 해석과 답변의 정확성은 별도 검토가 필요합니다.'):'승인한 필드로 원본을 조회하거나 지원하는 고정 검토를 실행합니다. 주문·환불 등의 업무 처리는 수행하지 않습니다.','muted'));box.append(scope);if(!isDatabaseWorkspace())box.append(taskPreparationGuide());return box;
}

```

## request exact source
```javascript
async function askQuestion(question,requestKey,revision=state.current.revision,engine='fixed'){
 if(!canLeave())return;
 state.chatPending={workspace:state.current.id,question,revision,requestKey};render();
 await task(async()=>{
  const key='operations-request-'+state.current.id,pending=recalled(key);
  assertRequestAllowed(key,requestKey);
  if(!pending)remember(key,JSON.stringify({question,request_key:requestKey,revision,...(engine==='auto-ontology'?{engine}:{})}));
  collectRecovery(state.current.id);renderRecovery();
  $('notice').textContent='질문을 처리하고 있습니다. 완료 전에는 자동으로 다시 보내지 않습니다.';
  const stopProgress=watchQuestionProgress(state.current.id,requestKey);
  try{
   const result=await api({action:'ask',id:state.current.id,revision,request_key:requestKey,question,...(engine==='auto-ontology'?{engine}:{})});
   stopProgress();
   resolveSubmitted(key,requestKey,result.operation);
   const draftKey='operations-question-draft-'+state.current.id;
   if(recalled(draftKey)===question)remember(draftKey,null);
   state.chatPending=null;
   await showExecution(result.operation);
   document.querySelector('.chat-turn:last-child')?.scrollIntoView({block:'start',behavior:'smooth'});
   $('notice').textContent=result.operation.state==='completed'?'답변과 근거를 저장했습니다.':'현재 실행 상태와 남은 근거를 확인하세요.';
  }catch(error){state.chatPending=null;render();throw error;}finally{stopProgress();}
 });
 if(state.chatPending?.requestKey===requestKey){state.chatPending=null;render();}
}

```

## native result exact source
```javascript
function nativeAnswerText(answer){return typeof answer==='string'?answer:typeof answer?.response==='string'?answer.response:JSON.stringify(answer,null,2);}
function nativeQuestionResult(op){
 const r=op.result||{},card=el('article',undefined,'card question-answer');card.append(el('h3',op.request?.question||'저장된 NVIDIA 질문'),badge(op.state));
 if(r.answer)card.append(answerNode(nativeAnswerText(r.answer)));if(op.error)card.append(operationError(op.error));
 const labels={executed_rows:'DB 조회 결과 있음',executed_empty:'DB 조회 완료 · 조건에 맞는 결과 없음',accepted_not_run:'SQL은 생성했으나 DB에서 실행하지 않음',catalog_answer:'의미 모델 설명 · DB 행 조회 없음',unfinished:'미완료',execution_unverified:'실제 조회 결과와의 연결 미확인'};
 card.append(kv({'실행기':'NVIDIA auto-ontology','자료 버전':op.revision,'실행 상태':labels[r.native_status]||r.native_status||op.state,'의미 모델':r.meaning_application==='reviewed_overlay'?'승인한 필드 설명 반영':'기존 NVIDIA 의미 모델','검토':r.review?.status==='not_run'?'추가 Python·SHACL·OWL 검토 미실행':r.review?.status||'미확인'}));
 const cost=r.native_attempt?.gateway_cost;if(cost){const usd=v=>typeof v==='number'?'$'+(v/1e9).toFixed(8):'미확인';card.append(kv({'새 유료 시도':cost.attempts,'캐시 재사용':cost.cache_uses,'보고 비용':usd(cost.reported),'미확정·미환급 예약':usd(cost.held),'비용 상태':r.cost_status}));}else card.append(el('p','이 실행의 비용은 아직 원장과 대조되지 않았습니다.','muted'));
 for(const q of r.sql_executions||[]){const block=el('details');block.append(el('summary','SQL · '+q.status),detail('생성·실행한 SQL',q.sql||''));if(q.records_json!==undefined)block.append(detail('반환한 행',q.records_json));if(q.error)block.append(detail('조회 오류',q.error));card.append(block);}
 for(const note of r.limitations||[])card.append(el('p',note,'muted'));card.append(detail('자료·의미 모델 지문',r.binding||{}),el('p','SQL 실행이나 인덱스 확인은 질문 해석·답변의 정확성·원본 사실성을 보증하지 않습니다. 이 답변에 추가 SHACL 검토를 수행한 것으로 표시하지 않습니다.','muted'));return card;
}


```

## Recovery changed exact one-line functions
```javascript
function recoveryKind(record){const r=record.request;if(r?.action==='native_apply')return 'native_meaning_application';return r?.action|| (record.generation?'model_suggestions':r?.question!==undefined?'question':r?.selection?'source_lookup':r?.proposal?'replacement_proposal':'fixed_case');}
function recoveryPayload(record){const r=record.request;if(r.action==='native_apply')return {draft_digest:r.draft_digest};return r.action?r.payload:record.generation?{draft_digest:record.originalDigest||r.draft_digest}:r.question!==undefined?{question:r.question,...(r.engine==='auto-ontology'?{engine:r.engine}:{})}:r.selection?{selection:r.selection}:r.proposal?{proposal:r.proposal}:{case_id:r.case_id};}
```

## Other integration snippets (surrounding bodies omitted/unverified)
collectRecovery rejects questionengine otherthan undefined/auto-ontology; fornative_apply action requiresworkspace_id=id, validpayload{}, rootdraft_digest64hex.
reviewedActions includesnative_apply, validReviewedPayload(native_apply) requiresobjectwith0keys. reviewedSubmit savedpendingrecord{action,workspace_id,revision,request_key,payload,...native_apply?{draft_digest:state.current.digest}:{}}; sendsHTTPbody{action,id,revision,request_key,...payload}; oncompletednative_apply reloadscurrentworkspace view, returnsquestionstab. No automaticapproval/launch.
cancellableExecutionKinds includesnative_apply,native_meaning_application; phaseprogress native_pipeline/indexing_reviewed_meanings text. Close existingRequestCancelAPI withdurablekey, no browserabortclaimofproviderrefund.
recoveryEligibility originalquestion requires native_questions.enabled forr.engineauto-ontology, oldmodel_questions.enabled otherwise; sameactiveworkspaceversionrequired. sendRecovery confirmationfornativequestion saysmultiplepaidcalls/SQL/read-only/nofallback; native_apply sayspaidembedding; manualresend askQuestion(...r.engine||fixed), neverautomatic. withdrawal uses original stored engine/draftdigest. Other recoveryunchanged.
chatTurn: native answerNode(nativeAnswerText(result.answer)); metadata addsNVIDIA; detailscollapsedsummary SQLqueryattemptcount +cost/version/review; trace usesnativeQuestionResult viaquestionResult specialmode. Fixedanswerpath unchanged. Existing role textNodes/DOMpurify unchanged.
Repository header andfooter distinguish nativewholesnapshotgrant fromlegacyapprovedcolumns, notallquerieslimitedapprovedfields. Nativeenginechoice label/readablecss below.

## CSS addition
```css
/* Engine controls remain readable beside the label-free message textarea. */
.chat-shell .question-composer>label.chat-engine-control{font-size:11px;display:flex;align-items:center;gap:10px;margin:4px 0;color:var(--muted)}
.chat-engine-control select{font-size:12px;flex:1;width:auto;min-width:0;min-height:34px;padding:5px 8px;color:var(--ink)}

```
SHA256 apps/factory_lab/public_static/workspace.js 5de1ab56655d772aeb367761ce14c25e5be5cb3cb62e27b5dc722883ccbf929a
SHA256 tests/test_auto_ontology_question_backend.py 1d19136305191cea0f3838aefe775274646c233aabe492da6d917f3c31091ea2
SHA256 _workspace/auto-ontology-native-ui-20261125/browser.py a72829a60824eefe70e079168dbc9c91d09575260690baa87c61a7ebcd061080
SHA256 _workspace/auto-ontology-native-ui-20261125/browser-results.json 9a95a6ba6ad2622673537b1192cd428859d6ed0da74746208793a036a203f495

## Recovery eligibility complete
```javascript
function recoveryEligibility(record){
 const w=state.current;
 if(!w||w.id!==record.id)return '원래 자료실을 먼저 불러오세요.';
 if(!mutable()||w.revision!==record.request.revision)return '원래 버전에서 새 실행을 시작할 수 없습니다. 현재 활성 버전과 요청 당시 버전이 같아야 합니다.';
 if(record.generation&&(!w.model_proposals?.enabled||w.draft.adapter!=='commerce-csv-1')||record.request.question!==undefined&&!(record.request.engine==='auto-ontology'?w.native_questions?.enabled:w.model_questions?.enabled))return '외부 모델이 비활성화되어 원래 요청을 보낼 수 없습니다.';
 if([...recoveries.values()].some(other=>other!==record&&!other.resolved&&recalled(other.storage)===other.raw&&(other.malformed||['unknown','running'].includes(other.status.state))))return '다른 원래 요청의 서버 상태를 먼저 확인하세요. 실행 중이면 완료 후에 보낼 수 있습니다.';
 return '';
}

```

## Post-pointer cancellation test complete
```python
def test_runtime_cancelled_after_pointer_write_keeps_pointer_inactive(bound, runtime, monkeypatch):
    from apps.factory_lab import native_question_runtime as module
    actual, calls = runtime
    service, row, question, backend, spec, reference = bound
    original = module._save
    def cancel_after_pointer(path, value):
        original(path, value)
        if path == actual._binding_path(row):
            service.store.request_cancel(row['id'], 'cancel-published')
    monkeypatch.setattr(module, '_save', cancel_after_pointer)
    request = {'action':'native_apply','id':row['id'],'revision':row['revision'],'request_key':'cancel-published'}
    result = service.handle(request)['operation']
    assert result['state'] == 'cancelled', result
    assert actual._binding_path(row).exists()  # retained artifact is not active publication
    assert not service.view(row['id'])['native_questions']['enabled']
    assert service.handle(request)['reused'] and calls == [True]
    assert service.handle(question)['operation']['state'] == 'failed'

```
