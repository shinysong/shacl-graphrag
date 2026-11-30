"""Run the production JS presentation selector; no model, DB or DOM mutation."""
import json
from pathlib import Path
import subprocess


def test_native_table_selects_only_final_observed_rows_and_keeps_failures_distinct():
    code = Path('apps/factory_lab/public_static/workspace.js').read_text()
    helper = code[code.index('function nativeResultTableData('):code.index('function nativeResultTable(result)')]
    checks = r'''
const assert=require('node:assert/strict');
const payload=JSON.stringify([{code:'final',quantity:3}]);
const result={native_status:'executed_rows',answer:{sql_code:'SELECT code, quantity FROM stock WHERE quantity > 0',sql_response_from_db:[payload]},sql_executions:[
 {status:'returned',sql:'SELECT * FROM stock',records_json:'[{"code":"exploratory","quantity":0}]',result_columns:['code','quantity'],row_count:1},
 {status:'returned',sql:'SELECT code, quantity FROM stock WHERE quantity > 0',records_json:payload,result_columns:['code','quantity'],row_count:1}]};
const select=nativeResultTableData;
assert.deepEqual(select(result),{columns:['code','quantity'],rows:[{code:'final',quantity:3}],total:1});
for(const status of ['accepted_not_run','catalog_answer','execution_failed','unfinished','execution_unverified'])assert.equal(select({...result,native_status:status}),null);
assert.equal(select({...result,sql_executions:[result.sql_executions[0]]}),null);
function changed(payload,changes={}){return {...result,answer:{...result.answer,sql_response_from_db:[payload]},sql_executions:[{...result.sql_executions[1],records_json:payload,...changes}]};}
assert.equal(select(changed('not-json')),null);
assert.equal(select(changed('[{"code":"x","quantity":9007199254740993}]')),null);
assert.equal(select(changed('[{"code":"x","quantity":1e400}]')),null);
assert.equal(select(changed('[{"code":"x","quantity":{"nested":1}}]')),null);
assert.equal(select(changed('[{"code":"x"}]')),null);
assert.equal(select(changed(payload,{row_count:2})),null);
assert.equal(select(changed(payload,{result_columns:['code','code']})),null);
const empty=changed('[]',{row_count:0});empty.native_status='executed_empty';assert.deepEqual(select(empty),{columns:['code','quantity'],rows:[],total:0});
const many=Array.from({length:105},(_,i)=>({code:'item'+i,quantity:null}));const bounded=select(changed(JSON.stringify(many),{row_count:105}));assert.equal(bounded.total,105);assert.equal(bounded.rows.length,100);assert.equal(bounded.rows[0].quantity,null);
// A model-looking markup value remains a plain value; DOM renderer uses existing textContent table().
assert.equal(select(changed('[{"code":"<img onerror=alert(1)>","quantity":1}]')).rows[0].code,'<img onerror=alert(1)>');
'''
    result = subprocess.run(['node', '-e', helper + checks], text=True, capture_output=True)
    assert result.returncode == 0, result.stderr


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


def test_proposal_selection_reasons_do_not_depend_on_sample_values():
    code = Path('apps/factory_lab/public_static/workspace.js').read_text()
    helper = code[code.index('function proposalComparisonBinding('):code.index('function proposalComparison(op,')]
    checks = r'''
const assert=require('node:assert/strict');
const entry={source:{file:'items',column:'value'}};
const sources=[{name:'items',sample:[{value:null},{value:''}]}];
const column={id:'c',kind:'column',source_id:'physical',parent_id:'t',source_path:'$.column',source_payload:{name:'value',description:'검토할 설명'}};
const p={concepts:[{id:'t',kind:'table',source_payload:{name:'items'}}],fields:[column],unsupported:[]};
assert.equal(proposalComparisonBinding(entry,sources,p,false).disabled,false);
assert.match(proposalComparisonBinding(entry,sources,p,true).reason,/읽기 전용/);
assert.match(proposalComparisonBinding(entry,sources,{...p,fields:[]},false).reason,/후보가 없습니다/);
assert.match(proposalComparisonBinding(entry,sources,{...p,fields:[column,{...column,id:'c2'}]},false).reason,/여러 개/);
assert.match(proposalComparisonBinding(entry,sources,{...p,unsupported:[{path:'$.column.sql'}]},false).reason,/지원하지 않는/);
const empty={...column,source_payload:{name:'value',description:''}};
assert.equal(proposalComparisonBinding(entry,sources,{...p,fields:[empty]},false).disabled,false);
'''
    result = subprocess.run(['node', '-e', helper + checks], text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
