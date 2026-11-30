# Native final SQL result presentation
Independent methods and implementation review, only own packet/output; no source changes, other reviewer outputs, secrets or paid calls. No benchmark or truth claim. Actual native QA now returns a model prose explanation and a separate final SQL JSON result, but the chat only rendered prose. Proposed change displays that saved final result in both chat and saved detail, without another LLM call or modifying saved answers. Existing fixed executor untouched. Existing user explicitly approved applying this UI to owned shared service. No restart needed for static assets.
Selector requires native status executed_rows/empty, one bounded string payload, matching returned connector SQL after whitespace normalization and byte-identical records_json, matching count/key/column schema. Never choose first/last exploratory result by position alone. Nonfinite/unsafe integer/nested values reject table; raw payload remains inspectable. Presentation caps100 rows/30 columns and labels the cap; null is explicit. Not a proof of business semantics, source completeness or independent execution authentication. Empty only means selected result empty. Unsupported/unrun/failed cases do not become empty tables. Whitespace normalization is only for display matching, not a SQL security validator. No evaluation rubric or expected actual rows provided to runtime/review.
Prior dependencies el/answerNode/detail and table textContent renderer unchanged. New nativeResultTable rendered immediately after native prose at chatTurn and nativeQuestionResult, all existing SQL/cost/version/review/raw details remain. No new API/mutation/retry/paid behavior. Actual browser read-only PC/mobile to follow checks; do not claim measured results before observation.
Initial local syntax test caught excess parenthesis in new condition; corrected before this frozen packet. Local node syntax and one production-selector test pass; registered checks still to run after review.
Exact helper:
```js
function nativeResultTableData(result){
 if(!['executed_rows','executed_empty'].includes(result.native_status))return null;
 const answer=result.answer,payload=answer?.sql_response_from_db;
 if(typeof answer?.sql_code!=='string'||!Array.isArray(payload)||payload.length!==1||typeof payload[0]!=='string'||payload[0].length>1048576)return null;
 const normalized=sql=>typeof sql==='string'?sql.replace(/\s+/g,' ').trim():'';
 const execution=[...(result.sql_executions||[])].reverse().find(q=>q.status==='returned'&&normalized(q.sql)===normalized(answer.sql_code)&&q.records_json===payload[0]);
 if(!execution)return null;
 let rows;try{rows=JSON.parse(payload[0]);}catch{return null;}
 const columns=execution.result_columns;
 if(!Array.isArray(rows)||execution.row_count!==rows.length||!Array.isArray(columns)||!columns.length||columns.length>30||new Set(columns).size!==columns.length||columns.some(c=>typeof c!=='string')||rows.some(r=>!r||Array.isArray(r)||typeof r!=='object'||Object.keys(r).length!==columns.length||columns.some(c=>!Object.hasOwn(r,c)||r[c]!==null&&typeof r[c]==='object')))return null;
 // Do not silently round large integer identifiers in the browser.
 if(rows.some(r=>columns.some(c=>typeof r[c]==='number'&&(!Number.isFinite(r[c])||(Number.isInteger(r[c])&&!Number.isSafeInteger(r[c]))))))return null;
 return {columns,rows:rows.slice(0,100),total:rows.length};
}
function nativeResultTable(result){
 const data=nativeResultTableData(result),box=el('section',undefined,'native-result-table');
 if(!data){if(['executed_rows','executed_empty'].includes(result.native_status))box.append(el('p','최종 SQL과 연결되는 표를 표시하지 못했습니다. 실행 상세의 원본 반환 값을 확인하세요.','muted'));return box;}
 box.append(el('p',`최종 SQL 조회 결과 ${data.total}행${data.total>data.rows.length?' · 앞의 '+data.rows.length+'행 표시 · 전체 값은 실행 상세에서 확인':''}`,'muted'));
 if(data.rows.length)box.append(table(data.columns,data.rows.map(r=>data.columns.map(c=>r[c]===null?'NULL':typeof r[c]==='object'?JSON.stringify(r[c]):r[c]))));
 else box.append(el('p','조회한 조건에 맞는 행이 없습니다. 자료 전체에 해당 사실이 없다는 뜻은 아닙니다.','muted'));
 return box;
}

```
Production table primitive:
```js
function table(headers,rows){const wrap=el('div',undefined,'table-wrap');wrap.tabIndex=0;wrap.setAttribute('aria-label','표 · 가로 스크롤 가능');const t=el('table'),head=el('thead'),tr=el('tr');headers.forEach(h=>{const th=el('th',h);th.scope='col';tr.append(th);});head.append(tr);t.append(head);const b=el('tbody');rows.forEach(row=>{const r=el('tr');row.forEach(v=>r.append(el('td',v===null?'미확인':String(v??''))));b.append(r);});t.append(b);wrap.append(t);return wrap;}
```
Callsites:
```js
if(r.answer)card.append(answerNode(nativeAnswerText(r.answer)),nativeResultTable(r));
if(result.mode==='native_database_question')assistant.append(nativeResultTable(result));
```
Exact new test:
```python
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

```
Registry addition:
native-result-ui-tests = uv run --locked python -m pytest -q tests/test_native_result_ui.py. Existing workspace-ui-syntax/shared-workspace-tests/research-ops-tests unchanged.

Fresh revision after registered-check failure: native-result-ui-tests exit0; workspace-ui-syntax exit0; shared-workspace-tests47passed14subtests exit0. research-ops-tests exit1 ONLY because its explicit command-allowlist expectation omitted the new native-result-ui-tests key. Added exactly this key to tests/test_research_ops.py::test_allowlist_and_no_transport expected set. No allowlist policy or runner behavior relaxed. Original failed job17582f retained, no retry/override. This fresh job reviews unchanged UI/helper/test and this exact expected-set addition, then re-runs all registered checks. Actual read-only browser on public service1440/390 already showed final5rows/excludedzero-stock item absent, noerrors/overflow/no new calls; raw artifacts retained, not benchmark.
