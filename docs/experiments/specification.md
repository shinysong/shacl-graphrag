# 온톨로지 활용 실험 명세

- [선택 근거의 RDF 경로 검사 — 기존 진단 재사용](../journal/2026-11-04-post-answer-native-paths.md)
- [사후 검토 보고서의 비교 설계](../journal/2026-11-04-post-answer-feedback-design.md)
- [최종 답변과 근거를 검토하는 SHACL 실험 — 오프라인 진단](../journal/2026-11-04-post-answer-review.md)

- [벡터 검색·관계 확장·의미 검증의 근거 확보 비교 — 실행 전 설계](graphrag-evidence-study.md)

- [제조 기록의 확인 요청과 수정 전후 검증 설계](actionable-evidence-study.md)

최신 공개 자료 기반 합성 개발 진단은 [PENELOPE·Hinge·BPI의 관계 조회와 검증](source-grounded-study.md)을 따릅니다. 144개 작성 사례에서 Python·SQLite·RDFLib를 대조했으며 실제 공장·LLM 성능 평가와 구분합니다.

워크플로우 적용 가능성은 [승인과 근거 버전의 일치 검사](workflow-binding-study.md)에서 별도로 점검한다. 사람이 작성한 12개 소프트웨어 사례이며 LLM 평가와 구분한다.

산업 자료 연결의 개발용 검사는 [발주와 부품 마스터 연결](../setup/workbench-industrial-linkage.md)을 따른다. 공개 ERP 스키마를 참고한 작성 데이터이며 실제 기업 데이터나 LLM 평가와 구분한다.

최신 YAGO 연결 실험은 [YAGO 원본 데이터의 LLM 조회·검증 연결](yago-native-tools-study.md)을 따른다.

기존 LLM 주도 실험은 [조회·의미 설명·검증 도구 비교 명세](llm-ontology-tools-study.md)를 따른다. 기존 규칙 기반 업무 실험과 구분한다.

## 금융·제조업 여섯 업무 질문

`business-questions-1`은 [질문별 관계·조건·보류 기준](business-questions-study.md)을 고정한 36개 합성 사례와 세 조건을 비교한다. [첫 실행](records/20261014-business-questions.md)의 108행과 실제 GLEIF의 네 예시는 분리한다. 같은 판단 규칙을 공유하는 JSON·RDF 비교이며 독립적인 업무 정확도 검증은 아니다.

## 변경 영향과 도메인별 의미 조건

[도메인·데이터 구조 연구 지도](domain-characteristics.md)는 입문 안내서에 필요한 적용 전제와 실패 사례를 정리한다. `change-impact-1`은 [제조업 재검증 대상 탐색](change-impact-study.md), `domain-characteristics-1`은 [실제 원천 특성 점검](records/20261014-domain-characteristics.md)이다. 잠재적 영향·실제 승인·물리적 예측을 구분하며, 같은 정보를 다른 형식으로 바꾼 결과와 도메인 차이를 합산하지 않는다.

## 검사 뒤의 제한된 추가조회

`bounded-refresh-1`은 [보류 유지·선택 조회·매번 조회](bounded-refresh-study.md)를 비교한다. 기존 답을 재사용하며 현재·실패·초기 원천 응답을 분리한다. 추가조회는 모두 JSON으로 수행하고, 기존 구조 이름은 최초 답의 출처를 표시한다.

## 업무·버전·의미의 선택적 검사

`semantic-guards-1`은 [답변 전 검사](semantic-guards-study.md)를 비교한다. 기존 12,288행에 카탈로그 세 조건과 검사 여섯 조건을 적용한다. 같은 개발 사례의 재사용이며 검사기의 답 보류와 정답 생성을 구분한다.

## 공통 의미 규칙과 업무 간 변경

`shared-semantics-1`은 [업무 간 변경 일관성](shared-semantics-study.md)을 비교한다. 공급 국가 조회·지역 제한 점검·대체 공급자 추천에 업무별 규칙 사본, 공통 JSON, JSON 추출본, RDF 하이브리드를 적용한다. 정상 갱신과 의도적으로 주입한 설정·추출본 오류를 구분한다.

## 데이터·관계·규칙 변경

`graph-lifecycle-1`은 [JSON과 실제 Neo4j의 변경 반영 실험](graph-lifecycle-study.md)이다. 제품 100·1,000·5,000개, 두 시드, 여덟 변경 지점, 20개 질의 대상, 세 비교군으로 2,880행을 계획했다. RDFLib SPARQL은 별도 스냅샷 대조에 사용한다. 기존 OWL 추론 실험과 구분한다.

## 개념 통합과 명시적 추론

[개념 통합과 명시적 추론 실험](ontology-study.md)은 SHACL 검사와 별도로 개념 계층·어휘 매핑·역관계·관계 합성을 비교한다. 합성 1,920행의 [실행 결과](records/20261013-ontology-reasoning.md)는 아래의 기존 결과와 구분한다.

## 최소 온톨로지 개입 후속 실험

`hybrid-complexity-1`의 조건과 예산은 [복잡도와 최소 온톨로지 개입 실험](hybrid-study.md)에 기록한다. 합성 제조 승인과 실제 GLEIF 경로 탐색을 구분하며, 이전 실행 명세와 결과를 덮어쓰지 않는다.

## 의미 판단 후속 개발

기존 0.5-study1 결과를 보존하면서 [의미 판단 후속 실험](semantic-study.md)을 추가한다. 합성 통제 사례의 관계 범위·시점·상충 판단을 비교하는 개발 실행이며 기존 GLEIF 별도 평가를 대체하지 않는다. 상세 실행 조건과 관측 결과는 후속 문서에 기록한다.

## 0.5-study1 확대 실행

2026-10-13의 개발 실행을 12개 기업·72개 변형 사례에서 별도 평가 30개 기업·180개 사례까지 확대한다. 개발과 평가를 합쳐 42개 기업이며 기업군 중복 제외와 같은 배포본의 원천 해시는 0.5-dev1의 선정 절차를 유지한다. 180개 사례는 180개의 독립 질문이 아니라 30개 기업에 같은 변형을 적용한 결과다.

### 비교 조건과 반복

| 조건 | 검사와 후속 처리 |
| --- | --- |
| 무검증 `none` | 검사를 생략하고 공통 추출기로 답변 |
| 코드 규칙 `code` | 질문별 계약을 Python으로 검사 |
| SHACL `shacl` | SHACL 보고서를 질문별 통과·위반·확인 불가로 매핑 |
| 무조건 추가조회 `refresh` | 검사 없이 같은 원천을 한 번 더 조회 |
| LLM `llm` | 같은 근거와 계약으로 세 항목을 판정 |
| SHACL+LLM `hybrid` | SHACL의 알려진 위반은 바로 차단하고 나머지는 두 검사 모두 통과해야 답변 |

검사 조건은 확인 불가일 때 같은 원천을 최대 한 번 더 조회한다. 알려진 위반은 바로 보류하며 추가조회 뒤에도 확인 불가면 보류한다. 무조건 추가조회는 이 정책과 다른 대조군이다. 원천에서 얻은 값만 사용하고 평가 정답으로 복구하지 않는다. 최종 답변은 공통 결정적 추출기가 만든다. LLM의 자유로운 문장 생성이나 Text2SPARQL 정확도는 측정하지 않는다.

각 사례·조건을 세 번 반복한다. 실행 순서는 seed 20261013으로 섞고 최대 네 작업을 병렬 처리한다. LLM은 gpt-4o-mini, temperature 0, 출력 최대 240토큰이며 제공자·실제 모델·요청 ID를 보존한다. 모델의 API 자동 재시도는 없다. 개발은 1,296개 결과 행, 평가는 3,240개 결과 행이다.

### 개발 조정과 평가 동결

종류별 첫 개발 기업 하나씩의 12개 사례에서 세 번씩 점검한다. v2의 원시 사실 입력과 v3의 중복 계산 방지·카디널리티 표를 추가한 입력을 비교한다. 기존 v2 구조화 입력도 함께 보존한다. 오류를 불일치로 세고 동등 코드와 첫 종합 판정이 가장 많이 일치한 후보를 선택한다. 동률이면 v2 원시 입력, v3 구조화 입력, 기존 v2 구조화 입력 순이다. 이는 같은 개발 사례를 재사용한 좁은 계약 조정이며 독립적인 프롬프트 성능 평가가 아니다.

전체 개발 실행 뒤 선택한 프롬프트, shapes, 실행 코드, 분석 코드, 설정을 해시로 고정한다. 평가 파일은 미리 보관한 SHA-256과 대조한 뒤 읽는다. 평가 결과를 본 뒤 규칙이나 프롬프트를 고치지 않는다. 실패한 호출과 실행, 실행되지 않은 예정 행도 보존한다.

### 평가 지표와 해석 범위

정답·오답·보류·오류는 전체 결과 행을 분모로 집계한다. 불필요한 보류의 분모는 허용된 원천에서 계약에 맞는 올바른 근거를 얻을 수 있는 행이다. 응답률과 답변 중 오답률도 함께 보고한다. 원천 누락, 검색 누락, 형식에 맞는 거짓 관계 주입을 별도로 분석한다.

주요 차이는 SHACL−코드와 SHACL−LLM의 전체 오답률 및 불필요한 보류율이다. 기업별로 변형과 반복을 먼저 평균한 뒤 기업에 같은 가중치를 준다. 기업 단위 paired bootstrap 10,000회, seed 20261013으로 95% 백분위 구간을 계산한다. 표의 전체 행 집계와 기업 평균의 가중치가 다르므로 구분해서 표시한다. 이번 제한된 실행에서는 p값이나 다중검정의 유의성을 주장하지 않는다. 연구계획의 확증적 검정은 후속 과제로 남긴다. 편의 표본과 인공 변형에 대한 탐색 결과이며 구간이 0이라고 일반적인 동등성을 입증한 것은 아니다.

### 표현 비교와 별도 모델 점검

Neo4j Community의 실제 Cypher 질의를 개발 72개 사례의 RDF/SPARQL 결과와 대조한다. 노드 라벨·관계·속성으로 적재하고 리터럴 datatype과 언어 태그를 보존한다. 같은 검색 근거가 나오는지 확인하는 절차이며 엔진 속도 벤치마크가 아니다. 임시 로컬 컨테이너는 점검 뒤 종료한다.

Jev는 별도 개발 스모크로 실행한다. OpenRouter Decisions API의 `typesafe/jev-1.13`을 사용해 항목별 선택 확률의 최댓값으로 판정한다. 12개 사례·3회 반복, 최대 72회·예약액 $0.20이며 주 평가 비교에는 포함하지 않는다. 확률 보정이나 LLM 대비 우위는 주장하지 않는다.

첫 Jev 점검 뒤 개발 전체로 확대한 `0.5-jev-dev-full1`을 별도 실행했다. 개발 12개 기업·72개 사례·3회 반복의 216개 결과이며 최대 432회·예약액 $1을 허용한다. 전체 작업의 공유 상한 3,200회·$5는 유지한다. 주 평가의 여섯 조건이나 동결된 분석을 바꾸지 않고 Jev의 별도 평가·확률 보정·일반적 동등성을 주장하지 않는다.

이번 확대 작업 전체의 API 상한은 실패를 포함해 3,200회·예약액 $5다. 전송 전에 공유 장부에 예약하고 반환하지 않는다. 개별 실행에도 상한을 두며 누락된 비용이나 예약액 초과 응답은 후속 호출을 중단한다. AWS와 Codex 비용은 이 금액에 포함하지 않는다.

## 0.5-dev1 개발 실행 범위

2026-10-13에 새 연구계획의 개발 실행을 시작한다. 아래 조건은 GLEIF 개발 집합에만 적용하며 기존 0.4 파일럿을 대체하지 않는다. YAGO·Neo4j/Cypher·Jev·결합 조건과 최종 평가 실행은 아직 포함하지 않는다.

- 원천: 2026-10-12 08:00 GLEIF LEI/RR/REPEX Golden Copy. 세 파일의 SHA-256과 전체 행 수를 재검증한다.
- 표본: 직접 모회사와 보고 예외 각각 21개, 총 42개 중심 법인. 종류별 6개씩 개발 12개, 15개씩 평가 후보 30개를 분리한다. 각각 최초 10,000개 발견 후보 안에서 seed 20261013의 SHA-256 순위로 선택한다. 편의 표본이며 대표성을 주장하지 않는다.
- 중복 제외: 전체 ACTIVE/PUBLISHED 직접·최종 회계 연결 관계의 무방향 연결 성분을 사용한다. 기존 파일럿 법인·모회사와 연결된 기업군을 제외하고 기업군당 중심 법인 하나만 선택한다. 평가 후보의 정답 파일은 개발 실행기에 전달하지 않는다.
- 질문: 직접 회계 연결 모회사 또는 해당 보고 예외 코드 하나. 법인명은 권고 정보이며 답변 차단에 사용하지 않는다. 올바른 보고 예외는 완전한 답변이다.
- 변형: 모회사 7종, 예외 5종으로 총 72개 개발 사례. 정상·무관한 이름 누락·검색 누락·원천 누락·명시적 타입 위반·허용되지 않은 예외 코드·형식에 맞는 다른 모회사 치환을 구분한다. 변형은 서로 독립적으로 주입한다.
- 결정적 비교: 무검증·동등 코드·SHACL과 질문별 정책·무조건 1회 재조회. 확인 불가만 같은 원천에서 최대 1회 재조회하고 알려진 위반은 바로 보류한다. 공통 추출기는 후보가 없거나 복수면 보류한다. SHACL 원시 보고서와 공통 판정 매핑을 함께 저장한다.
- 표현 점검: RDF/SPARQL 결과와 메모리의 LPG 참조 표현을 공통 사실 목록으로 대조한다. 식별자·리터럴 datatype·언어 태그를 보존한다. 이 LPG 경로는 Cypher나 Neo4j 실행이 아니므로 엔진 성능 비교로 해석하지 않는다.
- 모델 스모크: 종류별 첫 개발 법인 하나의 12개 사례만 별도 실행한다. 같은 사실과 검사 기준으로 항목별·종합 판정을 받고 결정적 추출기로 답변한다. gpt-4o-mini 요청, temperature 0, 1회 반복, 자동 재시도 없음. 최대 24회·예약액 $0.10, 제공자 토큰 단가 상한은 입력 $0.20/백만·출력 $0.80/백만이다. 매 전송 전에 호출 수와 예약액을 저장한다. 실패도 기록하며 모델의 요청 ID·실제 모델·제공자·사용량을 보존한다.
- 평가: 주입 전 GLEIF 스냅샷 값을 평가자만 정답으로 사용한다. 외부 진실 검증이 아니다. 오답·보류·실패를 전체 사례 분모에 남기며 불필요한 보류의 분모는 허용 원천에서 올바른 계약 근거를 얻을 수 있는 사례다. 개발 결과에 유의성·일반화·동등성 주장을 붙이지 않는다.

설정과 구현은 `experiments/comparison/` 및 `scripts/run_gleif_comparison.py`에 보관한다. 평가 후보 30개는 표본 규모·검정 방법·최종 질의·모델 조건·예산을 확정하기 전까지 실행하지 않는다. 전체 계획의 3회 모델 반복과 생성 모델 비교는 이 스모크의 완료 기준이 아니다.

## 기존 0.4 실행 명세

새 비교 설계는 [RDF와 SHACL 기반 질의응답 연구계획서](research-plan.md)에 정리했다. 아래 명세 0.4는 기존 실행을 재현하는 기준으로 유지한다.

이 실험은 그래프 검색에 SHACL 검증을 더했을 때 잘못된 근거를 얼마나 걸러내는지, 그 대가로 시간과 비용이 얼마나 늘어나는지 확인한다. 합성 RDF 사전 점검에 이어 GLEIF Golden Copy로 작은 실제 데이터 파일럿을 진행한다. GLEIF에 이어 YAGO 4.6의 원본 SHACL로 후속 파일럿을 진행한다.

이하의 기존 실행 명세 버전은 0.4이며 작성일은 2026-10-12이다. 조건이나 채점 기준을 바꾸면 버전을 올리고 연구 일지에 이유를 남긴다. 실행 결과를 본 뒤 기준을 바꾼 경우에는 탐색 실험으로 표시한다.

## 연구 질문

같은 질문과 검색 근거에서 검증 루프가 제약 위반 근거의 사용을 줄이는가? 정상 근거를 잘못 차단하는 비율은 어느 정도인가? 재검색을 허용했을 때 답변 정확도와 응답률이 어떻게 달라지는가?

SHACL 통과는 명시한 제약을 만족한다는 뜻이다. 근거의 사실성이나 자연어 답변의 정확성까지 보증하지는 않는다. 답변 품질은 별도 정답과 근거 주석으로 평가한다.

## 진행 단계와 완료 기준

문서에서는 진행 순서를 사전 점검과 1~4단계로 표기한다. 기존 식별자 E0는 사전 점검, E1~E4는 각각 1~4단계에 대응한다. 명세 0.2에서는 첫 데이터셋과 파일럿 조건을 GLEIF에 맞게 변경한다. 과거 실행 ID와 JSON의 `experiment` 값은 추적을 위해 보존한다.

| 단계 | 실행 범위 | 다음 단계로 넘어가는 기준 |
| --- | --- | --- |
| 사전 점검 | 합성 RDF, pySHACL, 위반 주입, 채점, 기록 저장 | 정상 2건과 위반 4건의 판정 및 위반 위치·종류가 기대값과 일치 |
| 1단계 | GLEIF 동일 시점 배치 3종과 작은 부분집합·제약 선정 | 배포 파일·라이선스·체크섬 기록, 범위와 누락 처리 기준 확정, 정상 그래프 검증 |
| 2단계 | 고정 질문으로 일반 RAG와 GraphRAG 비교 | 질문·정답·검색 설정·모델·prompt 동결, 비용 예산 확정 |
| 3단계 | 같은 GraphRAG에 검증과 재검색 추가 | 조건별 실행과 실패를 모두 기록, 품질·응답률·지연·토큰 비교 |
| 4단계 | GraphDB 내장 검증과 외부 검증의 배치 비교 | 동일 제약과 추론 설정의 의미가 일치하는지 선행 검증 |

본 실험의 주 엔진 계획은 GraphDB Free다. 이번 파일럿은 RDFLib의 메모리 그래프와 외부 pySHACL로 실행하며 GraphDB 성능을 측정하지 않는다. Neo4j Community 비교와 Neptune 단기 실험은 4단계에서 범위를 정한다. 사전 점검에는 DB나 외부 API가 필요 없다.

## 사전 점검 데이터와 위반 주입

저장소의 `experiments/e0/`에 데이터, shapes, 사례 정의를 둔다. 실제 인물과 관계없는 예제이며 YAGO에서 추출한 데이터가 아니다. 모든 사례는 같은 정상 그래프의 복사본에서 시작한다. 사례를 순서대로 누적 변형하지 않는다.

| 사례 | 조작 | 기대 판정 |
| --- | --- | --- |
| clean | 원본 유지 | 통과 |
| optional_absent | 선택 속성 birthDate 삭제 | 통과 |
| missing_name | 필수 name 삭제 | MinCountConstraintComponent |
| duplicate_name | 두 번째 name 추가 | MaxCountConstraintComponent |
| wrong_datatype | birthDate를 문자열로 교체 | DatatypeConstraintComponent |
| wrong_class | bornIn을 Place가 아닌 Person으로 교체 | ClassConstraintComponent |

사전 점검은 SHACL Core와 명시적 타입만 사용한다. 추론은 `none`, 조기 중단은 끄고 모든 위반을 받는다. 각 사례의 정답은 실행 전에 `cases.json`에 고정한다. 검사기는 기대값을 입력으로 받지 않고 변형한 그래프와 shapes만 검증한다. 채점기는 보고서의 focus node, result path, constraint component를 정답과 대조한다.

사전 점검은 실행 경로와 네 종류 제약을 확인한다. 이 여섯 사례의 검출률을 GLEIF나 GraphRAG의 성능으로 일반화하지 않는다.

## 후속 비교 조건

| 조건 | 검색 | 검증 실패 시 동작 |
| --- | --- | --- |
| R0 | 같은 사실을 텍스트로 표현한 일반 RAG | 검증 없음 |
| G0 | GraphRAG | 검증 없음 |
| G1 | G0와 같은 검색 | 실패 근거를 사용하지 않고 답변 보류 |
| G2 | G0와 같은 첫 검색 | 위반 보고서로 최대 2회 재검색, 이후에도 실패하면 보류 |

G1은 검증 자체의 효과, G2는 복구 과정까지 포함한 효과를 관찰한다. G0와 G1은 동일한 검색 결과를 재사용한다. G2의 후속 검색은 별도로 기록한다. 비교군에도 같은 최대 검색 호출 수를 허용한 보조 실험을 두어 추가 연산량의 효과를 구분한다.

검증 대상은 생성 직전의 RDF 근거 그래프다. 질의에 필요한 사실과 타입·관계 검증에 필요한 주변 트리플을 함께 포함한다. 슬라이스 밖으로 잘린 관계를 위반으로 오인하지 않도록 1단계에서 근거 그래프의 포함 범위와 누락 정책을 정한다. 검증 보고서는 내부 재검색에만 전달하고 평가 정답은 모델에 전달하지 않는다.

추론을 도입할 때는 SHACL 검사와 OWL 추론을 별도 조건으로 둔다. 추론 프로파일과 실행 시점, 추가된 트리플을 기록한다. 서로 다른 엔진의 기본 설정을 그대로 비교하지 않는다.

## GLEIF 파일럿 고정 조건

2026-10-12 08:00:00 배포의 Golden Copy CSV 세 종류(법인 LEI, 관계 RR, 보고 예외 REPEX)를 사용한다. 원본 압축 파일과 배포 메타데이터, 다운로드 시각, SHA-256을 보관한다. 데이터는 [GLEIF CC0 이용 조건](https://www.gleif.org/en/meta/lei-data-terms-of-use/)을 따른다. API 예시와 배치 데이터의 JSON 구조가 같다고 가정하지 않는다.

전체 CSV를 읽고 두 집단에서 법인을 각각 네 개 선정한다. 한 집단은 활성 직접 회계연결 관계가 하나이며 보고 예외가 없는 법인이고 다른 집단은 직접 모회사 보고 예외가 하나인 법인이다. 법인과 모회사는 ACTIVE·ISSUED, 관계는 ACTIVE·PUBLISHED인 범위로 좁힌다. CSV 등장 순서에 따른 편의 표본이며 대표성을 주장하지 않는다. 각 집단의 첫 법인은 개발용으로 분리하고 나머지 세 개씩을 파일럿에 사용한다. 선택한 법인의 관련 관계·예외와 모회사 레코드를 보존한다. 모든 원본 행 수를 배포 메타데이터와 대조한다.

질문은 법인의 직접 회계연결 모회사 또는 보고 예외 코드를 묻는 단일 홉 질의다. 법인 연결은 LEI가 주어진 상태에서 시작한다. Text2SPARQL과 개체 연결 정확도는 측정하지 않는다. RDFLib의 고정 CONSTRUCT 질의로 근거를 검색한다. R0는 같은 근거를 텍스트로 직렬화한 비교군이며 독립적인 벡터 검색 RAG가 아니다.

| 사례 | 변형 위치 | 검증 기대값 |
| --- | --- | --- |
| clean | 원본 유지 | 통과 |
| missing_name | 검색 근거에서 법인명 제외 | 위반, 재검색으로 복구 가능 |
| missing_relation | 검색 근거에서 모회사 관계 제외 | 위반, 재검색으로 복구 가능 |
| missing_exception | 검색 근거에서 보고 예외 제외 | 위반, 재검색으로 복구 가능 |
| invalid_lei | 사례별 원천 그래프의 모회사 LEI를 잘못된 형식으로 변경 | 위반, 같은 원천 재검색으로 복구 불가 |
| invalid_reason | 사례별 원천 그래프의 보고 예외를 미정의 코드로 변경 | 위반, 같은 원천 재검색으로 복구 불가 |
| wrong_parent | 사례별 원천 그래프에서 다른 정상 법인을 모회사로 연결 | 제약은 통과하지만 스냅샷 정답과 불일치 |

모회사 법인은 다섯 사례, 예외 법인은 세 사례를 구성해 파일럿은 총 24건이다. 원본마다 독립 복사하고 변형을 누적하지 않는다. 마지막 세 사례는 주입한 오류로서 실제 GLEIF 오류로 보고하지 않는다. SHACL 규칙은 제한된 근거 계약이며 GLEIF 공식 품질 규칙 전체를 구현한 것이 아니다. LEI 검사는 문자열 패턴만 확인하며 체크섬 검사는 포함하지 않는다. 법인명 필수 조건은 질의 자체에 필요한 최소 근거보다 강하므로 과도한 차단 가능성을 따로 해석한다.

G0와 G1은 바이트 단위로 같은 첫 근거를 쓴다. G2는 SHACL 보고서의 focus node와 path를 바탕으로 누락 속성이나 관계 주변을 같은 원천 그래프에서 최대 두 번 다시 조회한다. 주입 전 정답 그래프는 재검색에 제공하지 않는다. 추가 비교 U2는 위반 보고서를 보지 않고 전체 근거를 한 번 다시 조회한다. 두 조건의 상한은 같은 두 번이며 실제 호출 수와 검색 트리플 수를 기록한다. P1은 같은 조건을 Python으로 검사한 뒤 위반이면 보류한다. Python과 SHACL의 판정 일치율도 측정한다.

LLM은 .env의 OpenRouter 모델을 사용하고 temperature 0, 출력 상한 240 tokens로 고정한다. 답은 parent LEI 또는 exception code와 근거 ID를 담은 JSON으로 제한한다. 평가 정답과 사례 이름은 모델에 보내지 않는다. 최대 160회, 비용 예산 1 USD, 제공자 가격 상한은 입력 0.2 USD/백만 tokens·출력 0.8 USD/백만 tokens다. 매 호출 전에 보수적 입력 문자 수로 비용 여유를 확인하고 사용량을 기록한다. 자동 네트워크 재시도는 하지 않는다. 제한 도달·API 오류·파싱 오류는 보류와 구분해 저장한다.

조건 실행 순서는 seed 20261012로 섞고 사례당 한 번 실행한다. 별도 워밍업이나 유의성 검정은 하지 않는다. 결과는 탐색 파일럿이며 본 실험 전에 표본·반복·질문 난도를 다시 확정한다. 답변 정확도는 주입 전 스냅샷에서 만든 구조화 정답의 정확 일치로 계산한다. 답변 근거 지지는 인용 ID의 존재뿐 아니라 해당 관계와 LEI 또는 예외 코드가 실제 근거에 있는지 확인한다. 현실의 최신 사실에 대한 독립 감사나 자유 서술 환각 평가는 아니다.

```text
고정 배치 3종 → 표본·원본 보존 → 사례별 원천 / 검색 누락 분리
                                      ↓
                          동일 첫 근거 → 조건별 검사·재검색
                                      ↓
                          LLM 구조화 답변 → 별도 정답 채점
```

## 측정과 통제

- 사례 단위 검출률은 TP / (TP + FN), 오탐률은 FP / (FP + TN)이다. 분모가 0이면 값을 `null`로 기록한다.
- 위반 위치·종류의 정확 일치는 `(focus node, path, constraint component)` 집합으로 평가한다. 중복 보고서 행은 같은 위반으로 센다.
- 후속 실험의 근거 검증가능률은 유효한 근거 참조가 있고 선언한 제약 검사를 통과한 사실 주장 수 / 전체 사실 주장 수로 정의한다. 사실 주장은 평가용 주석으로 분리한다.
- 답변 정확도는 전체 질문과 응답한 질문을 각각 분모로 보고한다. 보류율과 실패율도 함께 표시해 답변을 많이 포기한 조건이 유리해지지 않도록 한다.
- 검증 시간과 전체 응답 시간을 분리한다. 사전 점검 시간은 단일 호스트의 기능 점검 참고값이다. 성능 비교 전에는 반복 횟수·워밍업·집계 방식을 고정한다.
- 모델 slug, 제공자 라우팅, temperature, prompt 버전, 데이터 체크섬, 질문 목록, 검색량, 컨텍스트 한도, 재시도 횟수를 조건별로 기록한다. OpenRouter의 실제 응답 모델·제공자와 토큰 사용량도 저장한다.

이번 파일럿의 표본과 예산은 위 조건으로 고정한다. 본 실험의 표본 수와 반복 횟수는 파일럿 이후 별도로 확정한다. 오류와 timeout을 제외한 숫자만 보고하지 않으며 재실행은 새 run으로 남긴다.

## 실행과 보관

```bash
uv sync --locked
uv run --locked python scripts/run_validation_experiment.py

# GLEIF 배치 고정·표본 추출·실제 LLM 파일럿
uv run --locked python scripts/download_gleif.py
uv run --locked python scripts/prepare_gleif.py data/gleif/<배포시점>/manifest.json
uv run --locked python scripts/run_gleif_pilot.py data/gleif/<배포시점>/pilot-fixture.json

# 배치를 다시 받지 않고 공개된 작은 입력으로 재실행
uv run --locked python scripts/run_gleif_pilot.py experiments/gleif/dataset.json
```

실행마다 `runs/<run-id>/`에 입력 사본과 SHACL 보고서를 저장한다. GLEIF 실행기는 모델 요청·응답도 저장하며 `scripts/export_gleif_run.py runs/<run-id>/record.json`으로 검토한 기록을 공개한다. 공개 가능한 요약과 환경 정보는 `docs/experiments/records/`에 Markdown과 JSON으로 함께 남기며 [실행 기록](records/index.md)에 자동 등록한다. `--local-only`를 지정하면 공개 문서용 파일을 만들지 않는다.

run에는 UTC 시각, Git commit과 미커밋 변경 여부, 코드·데이터·shapes·명세·lockfile의 SHA-256, Python 및 설치 패키지 버전, 사례별 판정과 시간이 들어간다. 환경 변수와 `.env`는 수집하지 않는다. 중단과 예외는 정상 통과로 채점하지 않는다.

## 참고

[pySHACL 문서](https://github.com/RDFLib/pySHACL)는 검증 결과 그래프와 추론 옵션의 사용법을 설명한다. 실험의 해석과 다음 결정은 [연구 일지](../journal/index.md)에 별도로 남긴다.

## YAGO 원본 SHACL 후속 파일럿 — 명세 0.3

GLEIF 명세 0.2와 측정값은 유지하고 YAGO 4.6을 두 번째 파일럿으로 추가한다. [공식 배포](https://yago-knowledge.org/downloads/yago-4-6)의 schema와 tiny 파일을 고정하며 CC BY 4.0 출처를 표시한다. 전체 YAGO 사실을 적재한 실험은 아니다.

원본 schema.ttl은 바이트를 변경하지 않는다. 전체 55개 NodeShape와 5,536개 트리플을 pySHACL에 전달하고 전체 검사를 수행한 뒤 질의 인물과 근거의 출생지 노드에 해당하는 최상위 결과만 추린다. pySHACL의 focus_nodes 옵션은 중첩된 리터럴 검사를 누락시켜 사용하지 않는다. shape 선택을 강제로 지정하지 않고 원본의 클래스 타깃을 사용한다. 원본 하위 클래스 경로와 그 경로가 뜻하는 클래스 선언을 별도 taxonomy.ttl로 제공한다. OWL 추론, rdfs:range에 의한 대상 타입 보정은 하지 않는다. 재검색도 사례별 원천만 읽는다.

공식 tiny 파일의 birthPlace 등장 순서에서 출생지·생년월일·이름·타입 경로가 있는 첫 네 인물을 선정한다. 첫 인물은 개발용, 나머지 세 인물은 파일럿에 사용한다. 대상 인물만 분리하며 연결 장소나 교란 대상으로 사용한 노드의 완전한 분리를 주장하지 않는다. 생년월일은 질문의 정답이 아니지만 원본 Person shape가 검사하는 주변 근거로 포함한다.

| 사례 | 변형 위치 | 원본 SHACL 기대값 |
| --- | --- | --- |
| clean | 원본 유지 | 통과 |
| missing_label | 검색에서 인물 이름 제외 | minCount 위반 |
| missing_relation | 검색에서 출생지 관계 제외 | 통과: birthPlace에 minCount 없음 |
| missing_target_type | 검색에서 출생지 노드 타입 제외 | class 위반 |
| duplicate_relation | 사례별 원천에 두 번째 정상 장소 추가 | maxCount 위반 |
| wrong_class | 사례별 원천의 출생지를 다른 Person으로 교체 | class 위반 |
| wrong_datatype | 사례별 원천의 생년월일을 xsd:string으로 교체 | or 자료형 위반 |
| wrong_place | 사례별 원천의 출생지를 다른 정상 Place로 교체 | 통과: 사실 오류는 별도 정답으로 확인 |

총 24개 사례에 R0/G0/G1/G2/U2/P1을 적용한다. R0는 같은 근거의 텍스트 표현이며 벡터 검색 비교가 아니다. P1은 이 부분집합에 등장하는 제약의 Python 구현이며 전체 YAGO 스키마를 구현한 검사기는 아니다. 원본과의 판정 일치를 사례별로 기록한다. G2는 위반이 있을 때만 최대 두 번 재검색한다. 따라서 제약을 통과하는 missing_relation은 재검색하지 않는다. U2는 위반과 관계없이 전체 근거를 한 번 다시 조회한다.

질문에는 인물 URI가 주어지며 고정 CONSTRUCT 질의를 사용한다. 답은 출생지 URI와 인용 ID로 제한하고 원본 부분집합의 값과 정확 일치로 채점한다. GLEIF와 모델·temperature·예산·조건의 큰 구조는 맞추지만 질문·원천 제약·prompt가 다르므로 두 데이터셋의 정답률 차이를 데이터셋 우열로 해석하지 않는다. 사례당 1회 실행하며 대표성·유의성을 주장하지 않는다.

LLM은 기존 OpenRouter 설정을 사용한다. 실행당 최대 160회, 예산 1 USD, 출력 240 tokens, temperature 0, seed 20261012의 조건 순서를 사용한다. 모델·제공자·토큰·비용과 오류를 저장한다. 정답은 생성과 재검색에 전달하지 않는다. 조건별 시간은 공유된 첫 검색과 배치 전처리를 제외한다.

```bash
uv run --locked python scripts/download_yago.py
uv run --locked python scripts/prepare_yago.py
uv run --locked python scripts/run_yago_pilot.py --split development --validate-only
uv run --locked python scripts/run_yago_pilot.py
```

## 질의 관련성·근거 충분성 후속 실험 — 명세 0.4

원본 데이터와 SHACL을 유지하고 답변 차단 정책만 비교한다. 명세 0.3의 결과를 보고 설계한 탐색 실험이며 같은 인물을 재사용하므로 독립적인 확인 실험은 아니다. LLM 실행 전에 아래 조건을 고정한다.

| 조건 | 검사와 처리 |
| --- | --- |
| G0 · 검증 없음 | 첫 근거로 바로 답변 |
| G1 · 일괄 차단 | 원본 SHACL 위반이면 보류 |
| G2 · 일괄 차단 후 재검색 | 원본 위반을 기준으로 재검색 후 재검사 |
| U2 · 무조건 재조회 | 검사 결과와 관계없이 한 번 재조회 |
| S1 · 선택적 차단 | 질의 인물의 birthPlace 위반만 차단; 다른 위반은 기록 |
| S2 · 선택적 차단과 누락 보완 | S1에 출생지 관계의 존재·유일성 검사를 추가하고 불충분하면 재검색 |
| C2 · 충분성 검사와 재검색 | 출생지 관계가 정확히 하나인지 확인하고 재검색; SHACL 판정은 차단에 사용하지 않음 |

질문은 출생지 URI 질의로 고정한다. 관련성은 사전에 정한 `(질의 인물, schema:birthPlace)` 경로로 결정한다. 라벨·출생일 오류는 답변을 막지 않는다. 이는 이 질문에 한정된 계약이며 임의 질문의 관련성을 자동 판단하는 모델은 아니다. 모든 정책은 실제 근거와 보고서만 읽고 사례 이름·정답은 읽지 않는다. 원본 SHACL에는 제약을 추가하지 않는다.

원본 표본의 기존 8개 상태에 `source_missing_relation`을 추가한다. 이 상태는 사례별 원천에서 출생지 관계를 제거한다. 검색 누락과 달리 재검색으로도 복구할 수 없다. 원천에 정보가 없다는 뜻이며 현실에서 출생지가 없다는 뜻은 아니다. 개발 1명 × 9개 상태, 파일럿 3명 × 9개 상태에 7개 조건을 적용한다. 기존 0.3 결과는 보존하고 비교군도 새 실행에서 다시 측정한다.

재검색은 같은 사례의 원천만 최대 두 번 읽는다. S2/C2는 관계가 없거나 둘 이상이면 다시 조회한다. S2는 관련 SHACL 위반도 재검색하며 변화가 없으면 중단한다. S1은 재검색하지 않는다. SHACL 전체 검사는 감사 기록을 위해 S1/S2/C2에서도 수행하지만 C2의 차단에는 사용하지 않는다. 따라서 C2 실행 시간을 SHACL 없는 엔진의 성능으로 해석하지 않는다.

정답 수·오답 수·보류 수·오류를 함께 기록한다. 정답은 주입 전 스냅샷과의 일치이며 `source_missing_relation`에는 생성용 정답을 두지 않고 보류를 따로 집계한다. 불필요한 보류의 분모에는 원천에서 모호하지 않은 올바른 출생지를 확인할 수 있는 사례를 넣는다. 5개 상태(clean, missing_label, missing_relation, missing_target_type, wrong_datatype)가 이에 해당하며 파일럿에서는 15개 사례다. 충돌·잘못된 클래스·사실 오류·원천 누락은 이 분모에서 제외한다. 사실 오류는 별도 정답과 비교하며 새 정책으로 해결된다고 가정하지 않는다.

모델·prompt·temperature·가격 상한은 0.3과 같다. 실행당 최대 220회, 예산 1 USD, 조건 순서 seed 20261012, 사례당 1회다. 현재 표본에서 가설을 다듬은 결과로서 일반화나 통계적 우열을 주장하지 않는다.

```bash
uv run --locked python scripts/run_yago_selective.py --split development --validate-only
uv run --locked python scripts/run_yago_selective.py
```


## Vector retrieval refinement

[벡터 검색의 표현·청킹 개선 비교](vector-retrieval-refinement.md)는 기존 A–E를 보존한 별도 개발 비교입니다. 검색 표현 변경과 노드 후보 제한을 구분하며 답변 생성이나 DB 엔진 성능을 평가하지 않습니다.


## Final-answer comparison — answer-evidence-1

The 2026-11-03 bounded run executed 24 consumed development questions × B/C/D (72 attempts) with unchanged source-only messages. D adds an advisory SHACL report to exact C evidence. Model/provider, caps, failures, raw answer text and unblinded adjudication limits are frozen under `research/answer-evidence-1/final-answers-001/`. See [the run interpretation](../journal/2026-11-03-final-answer-comparison.md). The original retrieval protocol and failed answer remain preserved; this is not a fresh held-out benchmark.


## Compound answer review — post-answer-review-1

The 2026-11-04 offline extension separates workflow executions from dependent subtarget scores, preserves exact selected-source JSON through optional packing, and routes model-declared claims to existing Python/SHACL checks. Shared-draft messages branch into self-review and compact advisory-report review with identical original draft and context. Authored rehearsal inputs are not model outcomes. See [the preparation record](../journal/2026-11-04-compound-answer-review.md). The proposed nine-question, six-model, three-phase campaign remains unexecuted pending bounded paid approval and launch admission.


## Paired six-model final review — post-answer-review-1

The 2026-11-04 campaign freezes nine consumed-development question types × six models × actual draft/self-review/advisory SHACL-report review, one repeat and162 planned slots. Reviews branch from the same actual draft and source context; no gold repair, forced veto or additional source lookup. Model-declared bindings are not verified question interpretations. Common requested output cap is2048 including provider-counted reasoning; actual reasoning/input/cost differ. Full input/reference/output/ledger hashes and two independent masked-label native annotations are archived in `research/post-answer-review-1/paired-six-model-001/`. Both annotations remain separate; no expert or consensus claim. See [the result](../journal/2026-11-04-paired-six-model-review.md). Failures and dependent skips remain in the162 planned denominator, and paired analysis requires all three outputs. Python parity is offline normalized-message equivalence, not an independent generator arm. Neptune and natural-language schema generation are excluded.

## Manufacturing answer provenance — manufacturing-answer-trace-1

The 2026-11-07 extension keeps the consumed seven-node/four-edge manufacturing subset and nine questions. It separates query projection, selected-evidence packaging, manually declared input-path availability, backend execution and final-answer evaluation. Historical results are immutable. The corrected projection first runs on SQLite/Python and RDFLib, then on actual owned Neo4j/Cypher and Neptune/SPARQL under a bounded resource window. Q7 remains unsupported because the selected actual source has no applicable document-version history. Q8 intentionally adds source-supported nominal current; measured current is not inferred from it.

A posthoc checker compares full bindings, legacy projections and selected payloads against the retained source; it never repairs runtime outputs. Input-path checks do not establish source applicability, truth or population completeness. Evidence cards preserve declared cell/header/provenance fields, not the entire source object. New model answer quality and the incremental effect of a SHACL report are not measured in this extension. See the [run record](records/20261107-manufacturing-answer-trace.md) and [interpretation and demo](../journal/2026-11-07-manufacturing-evidence-review.md).

## Manufacturing identity review — manufacturing-identity-1

A separate exploratory diagnostic uses all 100 rows of the pinned Fujitsu published ManufacturingRCA CSV, CC BY 4.0. Authenticity as operational rather than synthetic incident data is unverified. After source inspection, three grouping policies are declared: Equipment; Location+Equipment; Location+Equipment+Device. Identical selected fields feed Python unique-location checks and pySHACL minCount/maxCount checks. No inference, automatic identity merge, physical action or model calls occur. A multiple-location finding is an advisory review pointer, not evidence of incorrect identity. Adding Location to the grouping key eliminates mixed-location groups by construction; it is not an accuracy improvement.

Retain all three planned policy outcomes. Acquisition/CSV parsing failures yield three input-error records when output storage is writable; per-policy audit or artifact-write failures preserve phase and exception. Directory creation or final result-write failure can still abort and is not guaranteed durable. The source, parsed identity fields, transformations, license and code hashes are retained in `research/manufacturing-identity-1/run-001/`. Source-inspected records are development data, not fresh held-out cases.

## Published manufacturing model versions — manufacturing-model-change-1

Two pinned OPC Foundation MachineTool NodeSet XML releases (1.01.1 and 1.02.0) supply actual published schema changes, not plant operating history. Preserve original MIT 1.00 headers and hashes. Numeric NodeIds and aliases resolve through each file's namespace table. Compare only node class, qualified BrowseName, explicit parent/DataType and reference rows with direction; values, descriptions, other attributes and imported model definitions are excluded. A common locator does not prove an unchanged definition, and a namespace-index change does not alone prove changed identity. No standards-defect or compatibility judgment is made.

A second offline replay declares two direct lookups per key in the inspected two-snapshot union: BrowseName and direct references. The 1,192 dependent development queries are not a prospective user workload. Compare whole-file, node-projection and question-field recheck policies using identical complete snapshots. Retain changed answers, flags, missed changes and unchanged answers flagged. Field-level exactness follows construction with correct declared dependencies; no learned applicability, physical impact, human labor, DB traffic, SHACL or LLM benefit is established. See [the interpretation](../journal/2026-11-07-manufacturing-model-versions.md) and `research/manufacturing-model-change-1/`.

### Manufacturing version-qualified lookup follow-up (2026-11-07)

`research/manufacturing-model-change-1/version-query-offline-001/` retains 2 inspected MachineTool snapshots × 6 explicitly version-bound questions × SQLite/RDFLib = 24 planned/emitted/completed rows. Twelve adapter pairs agree. A separate posthoc XML reader checks the two recorded raw-source hashes and the selected fields of all 24 saved outputs. Exact source-file anchors are experiment reproducibility policy, not OPC UA RequiredModels compatibility rules. Explicit stored references are JSON values followed by target lookup; no reverse completion, inferred hierarchy, imported-model closure or native graph traversal measurement. A referenced target without a definition in the selected file remains locally undefined, not globally nonexistent. Independent source-error controls retain 12 source-failed slots out of 24; the absent-namespace control is not a two-defined-node collision test. No new LLM calls or actual graph-DB execution for this model follow-up. Preserve the separate earlier actual manufacturing workbook backend run and all consumed development cohorts.


## Virtual factory live application integration

`virtual-factory-llm-1` implements a model-selected read-only Neo4j tool loop, draft, optional same-selected-evidence Python/pySHACL advisory report, and final answer. Two authored immutable snapshots contain 11 nodes and 12 edges each. The UI streams actual execution events and retains queries, evidence, reports, failed attempts and costs. Five tool rounds and twelve tool calls bound each episode. Previous-turn context is not source evidence; fresh retrieval is instructed rather than oracle-enforced.

Self-review, Python and SHACL episodes verify integration, not causal answer improvement: their retrieved evidence and drafts may differ. Future efficacy evaluation must reuse the same draft and evidence across review conditions. No physical operation is authorized, and missing retrieved qualifications do not prove source absence. This slice includes no vector retrieval, OWL reasoning or Neptune measurement. See [the application guide](../setup/factory-lab.md) and `records/2026-11-09-factory-lab.json`.


## Authored same-draft factory diagnostic

`virtual-factory-llm-1/diagnostic/run-001` freezes six authored case families, each with a correct and an injected-error draft. Thirty-six final-answer packets pair identical question, policy, draft and selected evidence across self-review, Python and SHACL. The checker implementation label is removed: identical normalized Python/SHACL reports yield identical prompts. This is not evidence of an RDF-specific answer effect. All packets remain unexecuted; reported checker controls are offline software checks. Original snapshots and live DB data are unchanged. Evaluator source snapshots and draft labels must never be sent at runtime. See [case definitions and limitations](virtual-factory-diagnostic.md).


### Authored diagnostic final-answer cycle, 2026-11-10

The frozen36 packets were executed once with Gemini3.8Flash/google-ai-studio, temperature0/seed42/output2048, no tools or retries.36completed/0failed/0unattempted; reported batchUSD0.06954000. Coordinator unblinded primary-judgment review:6/6injected errors corrected and6/6correct judgments retained perarm. This does not establish incremental SHACL benefit, natural error frequency, full citation entailment or general accuracy. Python/SHACL12normalized prompt pairs and returned text pairs were identical. Inputs remain frozen; outputs live in research/virtual-factory-llm-1/diagnostic/answers-001. [Report](../journal/2026-11-10-factory-final-answer-cycle.md).

### Factory Lab shared real-draft branches — 2026-11-10

Implementation protocol: [query tools and branching journal](../journal/2026-11-10-factory-query-tools-and-branches.md).
The live tool loop produces one draft and selected evidence bundle. Freeze question,
policy/system text, snapshot metadata and optional prior-question context with that
bundle and its hash before self/Python/SHACL final calls. No cross-branch answer
context, evaluator inputs, new retrieval or compulsory veto. Strip engine names
from final model inputs; retain them in audit events. Fixed sequential order, same
model/output cap, unequal report/input lengths. Persist all three planned arms;
stop on first failure/cancellation with remaining arms not attempted, no automatic
retry. A comparison run is not a single-answer conversation parent. Authored-source
status and consumed development scope remain. Current evidence is offline software
verification only; paid gate closed and no new model efficacy measurement.

### Compound factory request interpretation — 2026-11-10

Optional model-declared pre-retrieval interpretation separates goals, constraints,
unverified user reports, unknowns and advisory fixed-tool steps. Both on/off tool
stages receive the same source-coverage notice. Validate bounded JSON, duplicate
keys, verbatim quote attribution, tool arguments and prior-step dependencies only;
valid semantic mistakes remain outcomes. Invalid plans retain raw text and stop
without retry. Original user history (max6turns/8000chars, no silent truncation)
replaces previous-answer context, including comparison parents. Freeze identical
history and interpretation for all final branches. No schedule/load services,
physical allocation, optimizer or new SHACL constraint types. Additional planning
call means unequal total cost; new context format differs from historical runs.
Nine authored presentations/twelve turns in compound-requests/runtime.json;
separate unscored evaluation-only.json never loaded by app. Variants are intended
final-intent matches with wording/history differences, not a pure length ablation.
See [implementation journal](../journal/2026-11-10-compound-factory-requests.md).
Offline software verification only; no paid launch or measured efficacy.

### Selected-evidence review-target coverage — 2026-11-12

`factory-review-coverage-v1` adds explicit order/machine target declarations to newly
frozen Factory Lab bundles. Declarations are model intent, not source evidence or
verified question coverage. Matching selected snapshot/hash/date evidence alone
feeds both Python and SHACL; missing or conflicting inputs remain unassessed.
Historical unmarked bundles retain the legacy checker path.

The offline `coverage-001` diagnostic reuses 12 consumed development bundles with
operator-authored question-family targets. It measures projection availability and
checker parity only: no new source queries, paid calls, final answers, or efficacy
claims. Preserve the input hashes, all target rows and old outcomes. A future paid
study must separately score omitted/wrong model declarations, answer correctness,
unsupported certainty and unnecessary withholding within a newly authorized cap.

### Actual target-declaration follow-up and query-contract transition — 2026-11-12

`factory-coverage-live-1` executed cases04/05/11/12 selected from consumed development
because their earlier checker target counts were zero. Four new drafts and twelve
finals share the coverage-enabled tool interface; no operator target pairs enter
runtime. The operator limits are36attempts/USD2/onehour under the latest explicit
actual-LLM execution request, separate from prior closed campaign ledgers.
All four cases completed in22calls. Selected declaration coverage and reason-code
changes are diagnostic results, not independent benchmark accuracy or SHACL advantage.
The next design is [Reusable query contracts](query-contracts.md); its six-tool
catalog is a proposal, not an implemented index or paid evaluation authorization.

## Query-contract foundation and post-answer closeout (2026-11-12)

The [bounded post-answer comparison is closed](answer-review-closeout.md).
Its reason-code corrections, unchanged core decisions, report-introduced overstatement
and same-policy Python/SHACL limits remain recorded; no additional similar-case
campaign is opened. The [query-contract protocol](query-contracts.md) now has a
standalone BM25 catalog index and caller-authored typed plan executor. Actual
RDFLib/SQLite diagnostic results are in
[the foundation record](records/2026-11-12-query-contract-foundation.json).
This is not yet model-selected composition or end-to-end answer coverage. Retrieval,
composition and final-answer effects require separate controlled comparisons.

## Competing-query lexical selection diagnostic (2026-11-12)

[Query-contract selection](query-contracts.md) now includes six meaningful executable
contracts, six authored compound requests/15 supplied intentions and two deterministic
selection arms. The [development record](records/2026-11-12-query-selection-development.json)
retains all24 slots, invalid plans and unsupported-service substitutions. BM25 top1
agrees with11 intentions, typed-top3 with12; this is a combined candidate-set/type
intervention and not final-answer accuracy, an LLM comparison or held-out evaluation.
The 84 actual SQL/SPARQL calls and11 equal executed backend pairs are software
integration evidence. New paid model selection remains unexecuted.


## Two-model query selection preparation

See [bounded model and structure protocol](query-model-selection.md). The authorized 32-call comparison is complete; both models matched, with one retrieval-caused task omission each in the shortlisted condition. See observed results and limitations in the protocol.


## Catalog growth and query selection

[Catalog-scale protocol](catalog-scale-selection.md) defines nested6/24/72contract controls, separate development/prospective questions and closed cumulativeUSD5preparation. Offline checks do not measure model or final-answer performance.


## Model-composed compound queries and final answers

[Compound-query protocol](compound-query-composition.md) records four original-question decompositions, LLM-written dependency plans, actual fixed-query execution and twelve final answers across full/retrieved/checked conditions. The 24-call comparison completed after preserved format-only recovery. Independent original-requirement and answer audits found no demonstrated incremental checking benefit; known synthetic source and all uncertainties remain explicit.


## NVIDIA DB 질문 실행 연결 점검 · 2026-11-25

[실제 실행 기록](records/20261125-native-db-question.md)은 기존 쇼핑몰 예제의 질문 1건을 대상으로 한다. 공식 upstream API를 통해 의미 검색·생성 SQL·실제 SQLite 조회·응답 보존을 확인하는 연결 점검이며, 고정 실행기와의 효과 비교가 아니다. 원본 접근 권한과 의미 승인, 현재 자료 버전과 사용한 의미 모델 지문, 실제 조회와 미실행을 구분한다. 세 분야의 18개 질문·두 실행기 비교는 별도 사전 고정 입력을 사용하며 아직 실행하지 않았다. 이번 반환 5행을 평가 정답으로 런타임에 전달하거나 자동 수정에 재사용하지 않는다.
