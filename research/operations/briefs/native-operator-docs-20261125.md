# Native DB operator documentation review
Docs only, no code/provider/service/permission changes. HumanizeLIGHT gates0(record0.0064/guide0.0083, no numbersdropped). Newguide full; recordnewsections fullbelow, earlierrecord firstQA/importbody omitted unchanged except stale futurework statements nowreferlatersections. API source maininspected auto_ontology_question_worker imports officialpipeline.create_steps/run_steps and binds finalSQL+recordsJSON toobservedreturnedSQLtrace. Majorrealentry NativeQuestionBackend.prepare/invoke_question/workerpipeline, notoldreactepisode_receiptadapter. Statuscatalog_answer/executed_rows/executed_empty/accepted_not_run/execution_unverified/unfinished; SQLerrors anddurablefailures distinct. Currentgrantwhole snapshot, sourceauthority separatemeaningreview; no field-reapprovalperSQL.
Authoritativeobservedreceipts: firstshop11rows6products,5positiveproducts,9paid6chat3embed USD0.01279672; approved8descriptionimport32embeddingsUSD0.00024791; lateraggregate6products79available8paid6chat2embedUSD0.010483935/unresolved0. No runtimegold; posthocreadonlyPythoncheck matched. Naturalretrieval8approveddescriptions visible, notefficacy. ActualRDFS+OWL-RL Row-subClassOf-Observation yields1eachusingRDFSonly; genericbusinessPythonSHACLnot_assessed/certificatenot_run, originalanswerunchanged/0newmodelcalls; schema/sampleintegrityreadspossible. Actualsavedaggregate/reviewUI1440/390 noerrors/overflow, browser0calls. Threeprivate catalog15tables59columns,740authoredrows10docs/36unexecuted; offline50originalfilesunchanged. PGdirectrestoreSELECT1+exactownedcleanupdatapreserved,0models/ingests/migrations. Privateinputsbundlesnotyetpublicso36exactreplaynotavailablefromclone. 5publicsourcepacks differ from18questioncampaign. Do notclaimfullgoalcomplete orSHACLbenefit. PrioractualQAtemperature0UNVERIFIED; newcontrolledtemp0onlysoftwareverified.
Checks: registered research-ops-tests; aftergate mainrun mandated MkDocsstrict andChirpylocalbuild, inspectactualHTML; notpublish/queue. Currentpaidapprovalpending, no secondrequest. CLIhelp actualexit0.

## New guide
# NVIDIA DB 질문 실행기 운영과 재현

이 안내는 Factory Lab의 기존 고정 조회와 NVIDIA auto-ontology 질문 실행기를 운영하는 개발자를 위한 문서다. 실제 연결 범위와 각 구성의 책임, 유료 호출 없이 확인할 수 있는 절차를 구분한다. 세 분야 비교 결과는 아직 없으며 소프트웨어 검사 통과를 질문 정확도로 해석하지 않는다.

## 실행 경로와 역할 분담

공식 Python API를 통해 고정 커밋 `ee42eff638ebd136c1c4fe4ab290785f912bb4bc`의 질문 실행기를 호출한다. upstream 라이선스는 Apache-2.0이다. REST·MCP 서버를 호출하거나 upstream 내부 코드를 복사한 연결이 아니다.

```text
질문 + 자료 버전 + 원본 접근 허용
├─ 기존 실행기: 고정 질의 목록 → LLM 선택·연결 → 조회
└─ NVIDIA 실행기: 의미 검색 → SQL 생성·검사 → DB 조회
                         ↓
             모델 문장·실행 SQL·반환 행·오류 저장
                         ↓
             선택한 저장 근거에 별도 검토 적용
             원래 답변과 검토 결과를 구분해 표시
```

| 기능 | 결정 | 현재 책임과 범위 |
|---|---|---|
| DB 의미 검색·SQL 생성·검사·실행 | NVIDIA에 연결 | 질문마다 SQL을 생성한다. SQL 검사 성공은 질문 해석의 정확성을 보증하지 않는다. |
| 기존 고정 질의 실행기 | 유지 | 비교·수동 복구용이다. NVIDIA 실패 시 자동 전환하지 않는다. |
| 원본 등록·접근 범위 | 유지 | Factory Lab이 등록 스냅샷과 접근 허용 범위를 확인한다. |
| 설명의 수정·승인·자료 버전 | 유지 | 로컬 승인 설명을 별도 의미 모델에 반영하고 검색 인덱스·내보내기 결과를 확인한다. |
| 질문별 원본 응답·SQL·비용·근거 | 유지 | 같은 작업 ID와 자료·의미 모델 지문에 연결해 저장한다. |
| 별도 Python·SHACL·OWL 검토 | 유지 | 적용 가능한 입력·규칙을 명시한다. 미평가를 통과로 표시하지 않는다. |
| 관계·계산식 승인 결과의 자동 실행 | 보류 | 이번 승인 설명 반영으로 검증하지 않았다. |
| 기존 계획기·검색 코드 제거 | 보류 | 비교·회귀 확인 전에는 삭제하지 않는다. |

## 권한과 의미 검토

원본 스냅샷 접근 허용은 어떤 자료를 읽을 수 있는지 정한다. 필드 의미 승인은 열의 설명·해석을 정하며, 관계·계산식 검토는 별도 의미를 다룬다. 개별 작업의 실행 허용에는 모델·호출·비용·기한 제한이 적용된다. upstream의 certification 표시는 이 권한들을 자동으로 부여하지 않는다.

NVIDIA 질문 경로는 등록 스냅샷 전체의 접근을 명시적으로 허용했는지 검사한다. 단순 조회마다 같은 필드를 다시 승인하도록 요구하지 않는다. 의미 카탈로그만으로 실행한 사례와 승인 설명을 반영해 실행한 사례를 구분한다. 필드 설명 승인이 곧 임의 SQL의 업무상 타당성 승인인 것은 아니다.

주요 연결 지점은 `NativeQuestionBackend.prepare`, `invoke_question`, 격리 작업 프로세스의 `pipeline.create_steps/run_steps`다. 비교 경로의 `ComparisonFactory`는 기존·NVIDIA 실행기에 같은 원본 문맥을 제공하며 하나의 비용 원장을 공유한다. 인덱싱 준비 비용과 질문별 호출 제한은 구분해 기록한다. 인덱싱 준비와 질문별 호출 모두 전역 금액·시도 한도를 적용받는다.

## 응답과 실패 상태

| 저장 상태 | 해석 |
|---|---|
| `executed_rows` | 실행 문장과 반환 행을 확인함 |
| `executed_empty` | 실행했지만 조건에 맞는 행이 없음 |
| `accepted_not_run` | 받아들인 SQL이 실제로 실행되지는 않음 |
| `execution_unverified` | 실행 여부나 반환 형식을 확인할 수 없음 |
| `catalog_answer` | SQL 조회 없이 카탈로그 문맥으로 응답함 |
| `unfinished` | 최종 제출이 없음 |

DB 실행 오류는 질의 이력에, 실패·취소·타임아웃은 작업 기록에도 따로 보관한다. 이 표의 반환 상태와 작업의 완료 상태는 같지 않다. 빈 결과나 미완료 상태만으로 원본에 사실이 없다고 판단하지 않는다. 모델의 자료 부족 판단과 실제 실행 상태도 구분한다. 원래 모델 문장은 보존한다. 결과 표는 최종 SQL과 반환 값이 연결되는 경우에만 표시한다. 탐색용 조회 결과를 최종 답변 근거로 대신 사용하지 않는다.

## 유료 호출 없는 검사

저장소 루트에서 실행한다. 아래 검사는 테스트용 응답·DB·컨테이너 명령 대역을 포함하며 실제 모델이나 Docker 서비스를 실행한 증거는 아니다.

```bash
uv sync --locked
uv run --locked python -m pytest -q tests/test_launch_native_comparison.py
uv run --locked python -m pytest -q tests/test_native_comparison_campaign.py tests/test_native_comparison_runner.py tests/test_auto_ontology_reviewed_model.py
uv run --locked python -m pytest -q tests/test_auto_ontology_question_backend.py tests/test_auto_ontology_question_native.py tests/test_auto_ontology_question_process.py tests/test_auto_ontology_question_result.py
```

공개된 합성 예제의 생성 절차는 `examples/factory_lab/extensions/domain-packs/README.md`에 있다. 원본 생성기는 다섯 자료 묶음을 만들며 이번 세 분야 18개 질문 비교와 동일한 실험은 아니다. SQLite 버전에 따라 파일 바이트가 달라질 수 있으므로 새 해시와 논리적 내용 비교를 보존한다.

## 운영자 비교 실행의 준비 조건

비교에는 고정한 질문·원본 묶음, 등록 자료실, 공식 카탈로그 내보내기와 별도 평가 기준이 필요하다. 현재 일부 입력·원장은 비공개 작업 공간에 있으므로 공개 저장소만 내려받아 기존 36개 슬롯을 그대로 재실행할 수는 없다. 평가 기준을 런타임에 전달하거나 결과에 맞춰 준비 자료를 고치지 않는다.

`prepare_native_comparison.py`는 질문과 동일 원본 문맥을 준비하고, `native_comparison_campaign.prepare`는 세 자료실·카탈로그·문서의 연결과 버전을 확인한다. 원본 SQLite와 등록 스냅샷의 물리 바이트가 다르면 두 해시와 논리적 동일성을 구분해야 한다. 이전 출력 경로를 덮어쓰거나 실패를 지우고 다시 시작하지 않는다.

실제 실행 명령의 인자는 다음 도움말로 확인한다. 도움말은 예산·서비스를 만들지 않는다.

```bash
uv run --locked python scripts/launch_native_comparison.py --help
```

유료 실행에는 별도 승인, 모델 가격·최대 청구 범위 확인, 절대 종료 시각, 코드·입력·예산을 고정한 독립 검토 기록이 필요하다. 승인 전에는 실행 가능한 승인 파일·새 원장을 만들지 않는다. API 키는 명령줄에 넣지 않는다. 공개 서비스의 기존 원장을 복제하거나 한도를 초기화해 비교에 쓰지 않는다.

보존된 PostgreSQL은 기존 데이터 소유 계정으로 직접 시작한다. 이미지 초기화 절차를 거치지 않으며 데이터 권한 변경·재적재·마이그레이션을 하지 않는다. 새로 만든 컨테이너의 ID·소유 표식·이름이 일치하는 경우에만 정리하고 데이터는 남긴다. 소유를 확인하지 못한 자원은 삭제하지 않고 미해결 상태로 기록한다.

## 현재 검증 범위

실제 쇼핑몰 질문 두 건과 승인 설명 8개의 인덱스 반영을 확인했다. 저장된 결과에 대한 제한된 RDFS 공리 검토와 PC·모바일 표시도 확인했다. 세 분야 740행·문서 10개의 준비와 로컬 DB 복원도 확인했다. 세 분야 승인 설명 인덱싱·36개 LLM 비교·사후 채점은 미실행이다.

OWL-RL 프로파일에서 RDFS 공리 한 개를 적용한 결과를 OWL 고유 기능이나 SHACL의 답변 개선 효과로 표현하지 않는다. 상세 수치와 실제 실행·소프트웨어 검사의 구분은 [실행 기록](../experiments/records/20261125-native-db-question.md)에 남긴다.

<!-- HUMANIZE-SUMMARY
경로: LIGHT / monolith
수정: 긴 나열과 수식을 소폭 풀고 문장 호흡을 조정했다.
보존: 사실·수치·코드·링크·제목·문체와 주장의 강도.
자가검증: 6항 통과. 변경률 확정은 별도 검증 대상.
-->

## New record sections
## 승인 설명을 사용한 후속 집계

승인 설명 8개를 반영한 의미 모델로 상품 수와 주문 가능 수량의 합계를 질문했다. 실제 의미 검색 → SQL → SQLite 조회를 거쳐 상품 6개, 수량 합계 79를 반환했다. 실행 후 원본 상품 표를 Python으로 읽어 대조했으며 결과가 일치했다. 이 대조값은 런타임에 전달하거나 답변 수정에 사용하지 않았다.

신규 유료 시도는 채팅 6회·임베딩 2회, 총 8회였고 보고 비용은 $0.010483935였다. 미확정 예약은 0건이었다. 자연어 검색 기록에서 승인 설명 8개가 사용 가능한 문맥으로 노출된 것을 확인했다. 이는 설명을 실제로 적용했다는 증거다. 답변 개선 효과는 검증하지 않았다. 이 실행도 temperature 0은 확인하지 못했다.

## 저장된 답변의 별도 규칙 검토

집계 답변에 저장된 결과 행을 별도 검토 작업에 연결했다. RDFS와 OWL-RL 프로파일에서 각각 `Row`가 `Observation`의 하위 클래스라는 RDFS 공리를 적용해 분류 한 개를 도출했다. OWL-RL 프로파일로 실행했어도 이번 입력에서는 OWL 고유 기능의 효과를 확인하지 않았다.

업무 정책에 대한 Python·SHACL 검토는 `not_assessed`, 인증서 검사는 `not_run`이었다. 이를 검사 통과로 계산하지 않는다. 원래 답변은 바꾸지 않았고 추가 모델 호출도 없었다. 검토에는 저장된 결과 행을 사용했다. 무결성 확인을 위한 스키마·표본 읽기가 있을 수 있어 전체 작업의 원본 읽기가 0회였다고 표현하지 않는다.

PC 1440px와 모바일 390px에서 저장된 집계 표와 규칙 검토 이력을 열어 확인했다. 브라우저 점검에서는 모델을 호출하지 않았으며 화면 오류와 가로 넘침이 없었다.

## 세 분야 비교 준비 상태

이커머스 180행·문서 2개, 제조 280행·문서 4개, 조직 운영 280행·문서 4개를 준비했다. 모두 작성한 합성 개발 자료다. 새 평가용 자료나 실제 분야 전이를 검증한 자료로 보지 않는다. 자료 개요·조건 조회·관계 연결·집계·적용성·답할 수 없는 요구를 분야마다 하나씩 고정해 질문 18개, 두 실행기의 비교 슬롯 36개를 보존했다.

공식 카탈로그 생성으로 표 15개·열 59개를 확인했고, 동일 자료·문서 문맥과 원본 보존을 사전 점검했다. 별도의 제한된 로컬 PostgreSQL 복원·연결·정리도 실행했다. 질문별 기대 결과는 준비와 런타임에 읽지 않았다. 새 비교 경로에는 temperature 0 강제 설정을 구현하고 소프트웨어 검사로 확인했지만, 실제 36개 답변 비교와 세 분야의 승인 설명 인덱싱은 아직 실행하지 않았다.

[실행기 역할과 재현 안내](../../setup/native-db-question.md)에서 유지·대체·보류 범위와 검사 명령을 구분한다. 기존 결과·실패·비용 원장은 보존하며 유료 비교는 별도 승인 범위에서만 실행한다.

<!-- HUMANIZE-SUMMARY -->
<!-- LIGHT · report · 보수적 윤문. A-18 긴 수식 구조와 D-8 형식적 강조, C-8 반복 대구를 중심으로 4개 문장을 다듬었다. 제목·사실·수치·코드·링크·서법·register를 보존했고 새 주장을 추가하지 않았다. 자체검증 6항 통과. 변경률은 별도 도구 판정 전이며 자가 추정은 기재하지 않음. -->
