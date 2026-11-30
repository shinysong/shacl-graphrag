# Restore saved native review in original chat
Independent methods/implementation review only ownpacket/output; no source edits, otherreviews, secrets/gold/tests/calls. Existing optional native rule UI/backend gate3a7374 READY+all6checksexit0 thenuser-approvedsameownedservice restart (current11rowshop,budget/Dec3unchanged). Actual newapproved_overlayaggregateQA returned6products/79available; realRDFSreview completed separately,no newproviderattempts, sourceintegrityreadsdisclosed. Browser1440 realUI clickedOWL-RLprofile(existingboundedRDFSaxiom), realreviewcompletedanddisplayed1classification; no newLLMcalls. Mobile read-only reload+openSavedOperation(reviewid) FAILED because nativeactioninreviewedActions routedtorepositoriesreviewtab, removingchattrace. ActualPCreviewrecord/failedbrowserattempt retained; doNOTrerunpaidquestion/browsermutation.
Fix only JS: openSavedOperation recognizesnative_question_reasoning BEFOREgenericreviewedActionsbranch. Reads parentquestion bysavedrequestquestion_operation_id viaexistingAPI; requirekindquestion/sameworkspace; includeoriginalchatturn,retainparent thenreview, setquestions tab. No query/model/mutation/replay. Sourceoriginalanswerstillimmutable. renderDatabaseQuestions now includesquestion+native_question_reasoning inrenderConversation input: chat stillfiltersquestionturns, native review metadata appears inexistinghistorywithloadbutton. This makes review discoverableafterreloadwithoutnewDBmetadata/schema/API. History fullrecord remains explicit boundedload; old3detailedrecord eviction unchanged. Ifparentlookupfails, existingerrorhandling reportsfailure,no fallback/rerun. Existing source/semanticbackendvalidation remainsunchanged. Latestapproval permitsUIapplication,staticassetneedsnorestart.
Local3productionJStestspass+syntax0; registeredchecks tofollowfreshreviews. ActualPC/mobile read-only reopen usingstoredrealOWL-RLreview aftergate; no additionalreviewmutation/paidcall. This doesnotestablishbusinessSHACL/OWL-specificefficacy/truth. Exactnewopener:
```js
async function openSavedOperation(id,operationId){
 if(!canLeave())return false;
 const full=await api({action:'operation',id,operation_id:operationId});
 if(!state.current||state.current.id!==id||(full.kind==='extension_review'&&full.state==='completed'))await show(await api({action:'get',id,revision:null}));
 if(full.kind==='native_question_reasoning'){
  const qid=full.request?.question_operation_id;if(typeof qid==='string'){
   const question=await api({action:'operation',id,operation_id:qid});
   if(question.kind!=='question'||question.workspace!==id)throw Error('검토와 연결된 원래 질문을 확인할 수 없습니다.');
   includeChatTurn(id,qid);retainOperation(question);
  }
  state.tab='questions';
 }
 else if(full.kind==='model_suggestions'){state.tab='review';state.preparationToolsOpen??=new Map();state.preparationToolsOpen.set(id,true);}
 else if(reviewedActions.has(full.kind)&&!['database_query_execute','database_question_scope'].includes(full.kind)){state.tab='review';}
 else if(['extension_import','extension_review','extension_invocation_association','local_reasoning','database_shapes_propose','database_shapes_validate','extension_localize'].includes(full.kind)){state.tab='review';extensionUI.open.set(id,true);}
 else{state.tab='questions';setHistoryOpen(true);}
 if(full.kind==='question')includeChatTurn(id,full.id);
 retainOperation(full);state.edits=new Map();state.policies=new Map();state.edited=extensionDirty();render();focusOperation(full.id);return true;
}

```
ExactrenderDatabaseQuestions firstline:
```js
renderConversation(root,state.current.operations.filter(o=>['question','native_question_reasoning'].includes(o.kind)));
```
Existing renderConversation keepsvisible=questions.filter(...),older=runs.filter(op=>!ids.includes(op.id)); existing nativeReasoningResult summary_only returns button whosehandler openSavedOperation. ExistingretainOperation keepsmax3fulldetailedrecords, summarydemotionretainsmetadata. ExistingoperationAPIrestrictedtosameworkspace byserver/store. Thoseomitteddependenciesnotindependentlyverifiedbythispacket.
Exactnewregression:
```python
def test_opening_saved_native_review_restores_original_chat_by_reads_only():
    code=Path('apps/factory_lab/public_static/workspace.js').read_text()
    helper=code[code.index('async function openSavedOperation('):code.index('async function openRecovery(')]
    checks=r'''
const assert=require('node:assert/strict');
const state={current:{id:'workspace'},preparationToolsOpen:null};const calls=[],retained=[],included=[];
const full={id:'review',workspace:'workspace',kind:'native_question_reasoning',state:'completed',request:{question_operation_id:'question'}};
const question={id:'question',workspace:'workspace',kind:'question'};
function canLeave(){return true;}async function api(body){calls.push(body);return body.operation_id==='review'?full:question;}
function retainOperation(op){retained.push(op.id);}function includeChatTurn(id,qid){included.push([id,qid]);}
function extensionDirty(){return false;}function render(){}function focusOperation(){}function setHistoryOpen(){}
const reviewedActions=new Set(['native_question_reasoning']);
(async()=>{assert.equal(await openSavedOperation('workspace','review'),true);assert.equal(state.tab,'questions');assert.deepEqual(retained,['question','review']);assert.deepEqual(included,[['workspace','question']]);assert.deepEqual(calls,[{action:'operation',id:'workspace',operation_id:'review'},{action:'operation',id:'workspace',operation_id:'question'}]);})().catch(error=>{console.error(error);process.exitCode=1;});
'''
    result=subprocess.run(['node','-e',helper+checks],text=True,capture_output=True)
    assert result.returncode==0,result.stderr

```
