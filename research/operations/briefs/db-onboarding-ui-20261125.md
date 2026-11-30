# DB onboarding interface and ten-row preview
User authorized implementation: real exampleDB -> DB/table list and10rows -> auto-ontology meaning/relation proposal -> actual existing result review -> selected approvals -> NVIDIA question -> separateSHACL. No extra paid experiments, newgrants, capabilityfakeresults or publicpush. UI guidedroute only; newworkspaces can remainnative-unavailable because existingoperator-bindingsourcegrant is unchanged, showactualreason/disableCTA. Existing validshopnative route retained. Generation mainbutton opensrealshared dialog; actualpaiduserclick separate. Primarysemantic generation label and honest catalog-only mode. Existingfixedexample keptcollapsed, no automatic switch. All preexistingdirtywork retained.
Implementation: separate database_preview action exactid/revision/table, fixed10 fromactualhash-verifiedregisteredsource; no clientSQL/path/source/limit. Immutable draft sample5/approvals/nativegrants/revision unchanged. Read-only historical/archive behaviormatchesget. Narrow publicHTTP lock bypass forpreview prevents immediate show()->list versus preview lock race; fullorigin/CSRFchecks retained, otheractions stilllocked. SharedPAID_ACTIONS unchanged. No code removed/paidautorun.
Browser actual localproductionUI/HTTP at1440,390: realownedexample3tables/11rows, products6rows; actual23rowDB shows10rows/plain escapedHTML. Generation dialog disabled-capabilityfixture, NVIDIA composer preselection usesUIcapability-onlytestdouble (NOTactualQA). Own localsharedOrigin emulated via route.fetch; tests doNOTrelaxproductionorigin checks. Actual model-free SHACL propose+validate2each completed. No errors/bodyoverflow/modelcalls. Previousprobeimport/origin/duplicate-testid failures retained; productionbug initialasyncpreview/global lock fixed narrowly beforefreeze. NativeLLM2shopruns evidencehistorical, no newLLMrunclaimed.
Inspect for sourceaccess/privacy, safe DOM/render/navigation/asyncrace, truthfulstatus/policy, no autoapproval, malformedrequests and regressions. Packet omits large unchangedhelpers/nativebackendsource; markunverified. Tests documented notallembedded; registeredgatespending. Need actualsharedservice restart afterREADY, preserving budget/expiry/ownedcatalog; URL maychange. User request to change currentdemo permitsreversibleapplication, no paidcallauthorizedbythisUIchange.
## Preview module
"""Read-only table samples from a workspace's immutable registered snapshot.

This display action does not approve fields or change saved five-row samples.
It accepts a bound table name only, never SQL, paths or a browser-selected source.
"""
from .workspace_database import DatabaseSourceError, _quote

ACTION = 'database_preview'
FIELDS = {'id', 'revision', 'table'}
SAMPLE_LIMIT = 10


def handle(service, body, row):
    adapter = service._database()
    draft = adapter.restore(row['draft'])
    table = body['table']
    if not isinstance(table, str):
        raise DatabaseSourceError('Choose a registered workspace table')
    source = next((s for s in draft['sources'] if s['name'] == table), None)
    if source is None:
        raise DatabaseSourceError('Choose a registered workspace table')
    database = draft['database']
    registry = adapter.registry
    record = registry._record(database['source_id'])
    if (record['source_id'] != database['source_id'] or
            record['snapshot_sha256'] != database['snapshot_sha256']):
        raise DatabaseSourceError('Database source version changed')
    # Registry checks snapshot integrity and uses a query-only in-memory handle.
    # The restored draft binds schema/counts; fetch ten rows from this table only.
    with registry._connection(registry._data(record)) as con:
        catalog = registry._catalog(con)
        if table not in catalog or catalog[table] != source['columns']:
            raise DatabaseSourceError('Database source binding or schema changed')
        sample = registry._rows(con.execute(
            f'SELECT * FROM {_quote(table)} LIMIT ?', (SAMPLE_LIMIT,)))
    return {'source_id': database['source_id'],
            'snapshot_sha256': database['snapshot_sha256'], 'table': table,
            'columns': source['columns'], 'row_count': source['row_count'],
            'sample': sample, 'sample_limit': SAMPLE_LIMIT,
            'scope': 'whole_snapshot_table_with_bounded_sample'}

## Service dispatch snippet
 ValueError('Invalid revision')
        row=self.store.get(key,revision);draft=row['draft']
        if action=='database_preview':
            from .workspace_database_preview import handle as preview_action
            return preview_action(self,body,row)
        if action=='native_apply':
            if (draft.get('adapter') != 'registered-database-1' or s
Schema: database_preview exactfields id,revision,table. Dispatch after store.get(row revision) and before mutations.
## Public HTTP narrow branch
            # Progress, immutable source previews and a narrow cancellation signal
            # bypass the execution lock. All retain origin/token checks above.
            if self.path=='/api/workspace' and body.get('action') in ('progress','cancel','database_preview'):
                try:return self.send(self.server.workspace.handle(body))
                except ValueError as exc:return self.send({'error':str(exc)[:1000]},400)

## New UI functions
function databaseReviewDestination(selector){
 if(!canLeave())return;state.area='repositories';state.tab='review';render();
 const target=document.querySelector(selector||'.review-inventory');if(target){target.scrollIntoView({block:'start'});const focus=target.querySelector('h2,h3,summary');if(focus){focus.tabIndex=-1;focus.focus({preventScroll:true});}}
}
function databaseOnboarding(root){
 const w=state.current,latest=w.latest_extension,native=w.native_questions||{},approved=w.draft.entries.filter(e=>e.status==='approved').length,pending=w.draft.entries.filter(e=>['pending','insufficient'].includes(e.status)).length;
 const flow=el('section',undefined,'database-flow');flow.dataset.testid='database-onboarding';
 const meaning=el('article',undefined,'card database-flow-step');meaning.append(el('p','2단계 · auto-ontology','eyebrow'),el('h2','데이터 의미·관계 제안'),el('p','NVIDIA auto-ontology가 스키마와 표본을 바탕으로 LLM 설명·관계 후보를 제안합니다. DB에 선언된 외래키와 새 의미 관계 후보를 구분해 저장하며, 결과는 자동 승인되지 않습니다.','muted'));
 const generate=button('데이터 의미·관계 제안 (auto-ontology)',()=>{if(canLeave())document.dispatchEvent(new CustomEvent('factory-native-open',{detail:{workspaceId:w.id}}));},'primary');generate.dataset.testid='example-native-open';generate.disabled=!mutable()||!$('shared-bar');meaning.append(generate,el('p','버튼을 누르면 실행 창이 열립니다. 실제 생성은 창에서 유료 실행을 선택해야 시작됩니다.','muted'));
 if(!$('shared-bar'))meaning.append(el('p','이 서버에서는 NVIDIA 생성 실행 창을 사용할 수 없습니다. 필드를 직접 검토하거나 저장한 제안 파일을 가져오세요.','callout'));
 if(latest){const summary=el('div',undefined,'database-proposal-summary');summary.append(el('h3',latest.origin==='observed_native_semantic_generation'?'저장된 LLM 제안':'저장된 카탈로그·외부 제안'),el('p',`원본 열 ${latest.physical_columns}개 · 의미 개념 ${latest.semantic_concepts}개 · 선언된 FK ${latest.declared_relations}개 · 의미 관계 후보 ${latest.semantic_relations}개 · 미지원 ${latest.unsupported}개`),el('p',latest.stale?'이전 버전의 제안입니다. 현재 자료와 다시 대조하세요.':'아래 단계에서 원본·제안·현재 승인 내용을 대조하세요.','muted'),button('제안 결과 열기 · 원본과 비교',()=>task(()=>openSavedOperation(w.id,latest.operation_id))));meaning.append(summary);}
 else meaning.append(el('p','아직 저장된 제안이 없습니다. 실행 창에서 진행 상태와 실패·완료 결과를 확인할 수 있습니다.','muted'));
 const review=el('article',undefined,'card database-flow-step');review.append(el('p','3단계 · 사람의 검토','eyebrow'),el('h2','필요한 의미를 확인하고 승인'),el('p',`승인 ${approved}개 · 미승인 ${pending}개. 원본 값 → 제안 → 수정할 설명을 대조해 필요한 필드만 승인하세요. 관계 후보의 승인과 원본 접근 허용은 별도입니다.`),button('의미 제안 검토·승인',()=>databaseReviewDestination('.review-inventory')));
 if(native.apply_enabled){const apply=button('승인한 필드 설명을 NVIDIA 검색에 반영',()=>{if(!canLeave())return;if(window.confirm('현재 승인한 필드 설명을 upstream 의미 모델에 반영하고 임베딩합니다. 유료 호출이 생길 수 있습니다. 관계·계산식·원본 접근 권한은 바꾸지 않습니다. 진행할까요?'))task(()=>reviewedSubmit('native_apply',{}));});apply.disabled=!mutable()||hasPending();review.append(apply);}
 const chat=el('article',undefined,'card database-flow-step');chat.append(el('p','4단계 · 실제 DB 질문','eyebrow'),el('h2','auto-ontology로 질문하기'),el('p','의미 검색 → LLM SQL 생성·검사 → 읽기 전용 DB 조회 → 답변. 생성한 SQL·반환 행·자료 버전·비용은 실행 상세에서 확인합니다.','muted'));
 const ask=button('auto-ontology로 질문하기',()=>{if(!canLeave())return;state.questionEngines??=new Map();state.questionEngines.set(w.id,'auto-ontology');state.area='chat';state.tab='questions';render();},'primary');ask.disabled=!mutable()||!native.enabled;ask.dataset.testid='onboarding-native-question';chat.append(ask,el('p',native.notice||'이 저장소에는 NVIDIA 질문 실행 연결이 준비되지 않았습니다. 의미 제안 생성이나 필드 승인만으로 실행 권한이 생기지는 않습니다.',native.enabled?'muted':'callout'));
 const checks=el('article',undefined,'card database-flow-step');checks.append(el('p','5단계 · 별도 규칙 검토','eyebrow'),el('h2','SHACL 초안·검사 범위 확인'),el('p','DB 타입·NOT NULL에서 만드는 SHACL 초안과 표본 검사 결과를 확인합니다. auto-ontology 관계 생성과 별개이며, 답변의 업무상 정확성이나 전체 DB 적합성을 보증하지 않습니다.','muted'),button('SHACL 검토 화면 열기',()=>databaseReviewDestination('[data-testid="database-shapes"]')));
 flow.append(meaning,review,chat,checks);root.append(flow);
}
function renderDatabaseLibrary(root){
 heading(root,'1단계 · 연결한 DB 확인','테이블을 선택하면 실제 등록 DB에서 최대 10행을 읽습니다. 미리보기는 LLM 호출·의미 승인·질문 실행이 아닙니다.');databaseSourceSummary(root);
 const w=state.current,sources=w.draft.sources;if(!sources.length){root.append(el('p','등록 스냅샷에 표가 없습니다.','muted'));return;}
 const layout=el('section',undefined,'database-browser'),list=el('nav',undefined,'database-table-list'),preview=el('article',undefined,'card database-source-preview');list.setAttribute('aria-label','연결한 DB의 테이블');layout.dataset.testid='database-table-browser';preview.setAttribute('aria-live','polite');
 let active=databaseUI.tables.get(w.id)||sources[0].name;if(!sources.some(t=>t.name===active))active=sources[0].name;
 const buttons=new Map();
 async function draw(name){
  const source=sources.find(t=>t.name===name);active=name;databaseUI.tables.set(w.id,name);for(const [key,b]of buttons)b.setAttribute('aria-current',key===name?'true':'false');
  preview.replaceChildren(el('h3',source.name),el('p',`전체 ${source.row_count}행 · ${source.headers.length}개 열`,'muted'));
  const result=el('div');result.dataset.testid='database-preview-rows';preview.append(result,detail('열·기본키·외래키 선언',{columns:source.columns,primary_key:source.primary_key,foreign_keys:source.foreign_keys}));
  const cacheKey=[w.id,w.revision,w.draft.database.snapshot_sha256,name].join(':');
  const present=data=>{if(active!==name||!result.isConnected)return;result.replaceChildren(el('p',`최대 ${data.sample_limit}행 미리보기 · 현재 ${data.sample.length}행 / 전체 ${data.row_count}행`,'muted'),table(data.columns.map(c=>c.name),data.sample.map(row=>data.columns.map(c=>databaseValue(row[c.name])))),el('p','제한된 표본입니다. 표시되지 않은 행이 없다는 뜻은 아닙니다. 긴 값·BLOB은 요약해서 표시합니다.','muted'));};
  if(databaseUI.previews.has(cacheKey)){present(databaseUI.previews.get(cacheKey));return;}
  result.append(el('p','DB 표본을 읽는 중…','muted'));
  try{const data=await api({action:'database_preview',id:w.id,revision:w.revision,table:name});if(data.table!==name||data.snapshot_sha256!==w.draft.database.snapshot_sha256)throw Error('미리보기의 원본 버전이 선택한 DB와 다릅니다.');databaseUI.previews.set(cacheKey,data);present(data);}
  catch(error){if(active!==name||!result.isConnected)return;result.replaceChildren(el('p',error.message||'DB 미리보기를 읽지 못했습니다.','callout'),button('미리보기 다시 읽기',()=>draw(name)));}
 }
 for(const source of sources){const b=button(source.name,()=>draw(source.name));b.append(el('small',`${source.row_count}행 · ${source.headers.length}개 열`));buttons.set(source.name,b);list.append(b);}
 layout.append(list,preview);root.append(layout);draw(active);
 const relationships=el('details',undefined,'card database-declared-relations');relationships.append(el('summary',`DB에 선언된 관계 · ${(w.draft.relationship_proposals||[]).length}개`),el('p','연결할 때 읽은 외래키 선언입니다. LLM이 새로 발견하거나 업무 관계로 승인한 결과가 아닙니다.','muted'),detail('원본 관계 선언',w.draft.relationship_proposals||[]));root.append(relationships);
 databaseOnboarding(root);root.append(reviewedDocuments());
 if(w.database_example?.id==='shop-sqlite-v1'){const legacy=el('details',undefined,'review-secondary');legacy.append(el('summary','기존 조회 도구로 진행하는 예제 · 선택 기능'));databaseLegacyExample(legacy);root.append(legacy);}
}

## CSS
/* DB connection precedes proposal, approval, questions and separate checks. */
.database-browser{display:grid;grid-template-columns:minmax(170px,220px) minmax(0,1fr);gap:1rem;align-items:start;margin:1rem 0 1.5rem}
.database-table-list{display:flex;flex-direction:column;gap:.35rem;min-width:0}
.database-table-list button{display:flex;flex-direction:column;align-items:flex-start;gap:.3rem;width:100%;min-width:0;white-space:normal;overflow-wrap:anywhere;text-align:left;padding:.8rem}
.database-table-list button small{color:var(--muted);font-weight:400}
.database-table-list button[aria-current=true]{background:#f1f2f3;border-color:#555;box-shadow:inset 3px 0 #555}
.database-source-preview{min-width:0;margin:0}.database-source-preview .table-wrap{max-width:100%;overflow:auto}
.database-flow{display:grid;gap:1rem;margin:1.5rem 0}.database-flow-step{min-width:0;margin:0}.database-flow-step>.eyebrow{font-size:.78rem;letter-spacing:.04em;color:var(--muted);margin-bottom:.4rem}.database-flow-step h2{margin-top:0}
.database-flow-step>button{margin:.35rem .45rem .35rem 0}.database-proposal-summary{border-top:1px solid var(--line);margin-top:1rem;padding-top:.6rem;overflow-wrap:anywhere}
@media(max-width:700px){.database-browser{grid-template-columns:minmax(0,1fr)}.database-table-list{flex-direction:row;overflow-x:auto;padding-bottom:.35rem}.database-table-list button{flex:0 0 160px}.database-flow-step>button{max-width:100%;white-space:normal;min-height:44px}.database-source-preview th,.database-source-preview td{max-width:240px;overflow-wrap:anywhere}}

## Other UI changes
Legacyonboarding renamed databaseLegacyExample and IDs unique, rendered onlycollapsed. Review nowcomparisoninventorybeforeSHACL, linksbacklibrary. Question selectorlabel auto-ontology使用 explicitselect only; currentnative notice unchanged. shared-ui.js CTA renamed 数据意味関係提案, semanticbuttonfirst actualsameAPI/mode, catalogsecondary,no executionhandlerchanges. Newdatabase-preview-tests plus existingworkspace-ui-syntax/shared-workspace-tests/research-ops-tests.
