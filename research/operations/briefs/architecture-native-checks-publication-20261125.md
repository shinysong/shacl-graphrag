# Architecture publication review
Scope: update existing journal/SVG only; user expressly authorizes GitHub Pages deployment. No runtime changes, paid calls or code publication. Keep unrelated dirty work out. Original diagram is Noto Sans monochrome by explicit user preference; editable SVG retained, embedded Noto subset.
Evidence: fixed upstream ee42eff... Python API QA actually ran two shop questions; 8 approved descriptions imported/retrievable; six/79 aggregate versus 5 positive-stock rows under different conditions. Actual reviewed rule example was RDFS axiom under OWL-RL, no OWL-specific/businessSHACL efficacy. Frozen synthetic 740rows/10docs/18questions36slots still UNEXECUTED.
Source inspected: run_sql.check_sql parses sqlglot/single read/side effects/unknown names and tables_not_shown; SQLattribute.validate validates catalog SQL+duplicate expression; semantic_fk SELECT1 JOIN LIMIT1; certification state not truth/execution authority; rules saved-search tagging not SHACL. These source functions NOT all measured in integration.
Require narrow critique: conceptual separation SQL checks vs business constraints; equal-policy Python vs SHACL; question-engine comparison separate from meaning generation and report efficacy; no claimed publication until successful push/deploy. Build/actual browser still pending. No source/gold/secrets/raw QA outside packet.
## Journal
# 2026-11-25 — auto-ontology의 조회 경로와 SHACL 검토 계층

## 기본 질문에서 드러난 조회 공백

상품 필드를 승인했는데도 “주문 가능한 수량이 남은 상품을 알려주세요”라는 질문에 조회 근거가 없다는 답변이 나왔다. 필드 승인과 질의 승인이 분리돼 있었고 승인한 열을 조건에 따라 읽는 실행 경로가 부족했다. 이 문제를 고치면서 범용 DB 질문 기능을 어디까지 직접 만들지 다시 검토했다.

이 일지는 2026-11-25의 연결 작업과 검토 설계를 기록한다. 같은 날 개정한 그림에는 auto-ontology의 자체 검사와 별도 업무 규칙 검토를 구분했다. 실제 쇼핑몰 질문 연결은 확인했으며, 점선으로 표시한 검토 비교의 효과는 아직 측정하지 않았다.

![auto-ontology의 자체 SQL·관계 검사와 동일 근거에 대한 자체·Python·SHACL 업무 규칙 검토의 구분](../assets/diagrams/2026-11-25-auto-ontology-shacl.svg)

[아키텍처 SVG 원본 열기](../assets/diagrams/2026-11-25-auto-ontology-shacl.svg)

## auto-ontology에 맡길 범위

NVIDIA auto-ontology에는 DB 스키마와 표본을 이용한 의미 모델 생성뿐 아니라 의미 검색과 도구를 이용한 질의·답변 경로도 있다. 개념·필드·관계를 찾고 SQL을 생성·검사·실행하며 결과를 보고 답변하는 흐름이다. 이 기능을 다시 만드는 일을 연구의 기여로 삼기보다는 공식 연결 경로를 활용하는 방향을 검토한다.

2026-11-25에 확인한 upstream 커밋은 `a12fec75226a54ffc91752cca9538f1f01f760eb`이다. 현재 로컬 연결은 `ee42eff638ebd136c1c4fe4ab290785f912bb4bc`에 고정돼 있다. 초기에는 의미 생성·모델 내보내기까지만 연결했으나, 이후 공식 Python API의 질문 실행 경로인 `pipeline.create_steps/run_steps`를 채팅에 연결했다. 기존 고정 조회 실행기는 비교·수동 복구용으로 유지하며 실패 시 자동 전환하지 않는다. 소스에서 확인한 기능 전체를 이번 연결에서 실행·검증한 것은 아니다.

upstream의 인증 표시는 검토 상태를 표현하는 기능이며 우리 시스템의 실행 권한과 같다고 가정하지 않는다. SQL 구문·참조 검사가 성공해도 질문 해석이나 업무 판단이 맞는지는 별도로 확인해야 한다. 특히 예산 때문에 SQL을 실행하지 않고 받아들인 결과는 실제 반환 행과 구분해 저장해야 한다.

## auto-ontology의 자체 검사

auto-ontology에도 검증 기능이 있다. LLM이 질문을 해석하고 SQL을 생성하며, 코드가 SQL 구조와 참조 등을 검사한다. 의미 검색에는 임베딩 모델과 이름 검색을 사용한다. DB 메타데이터를 읽는 작업과 LLM이 의미를 제안하는 작업은 구분해야 한다.

| 검사 | 확인하는 범위 | 확인하지 못하는 범위 |
| --- | --- | --- |
| SQL 검사 | 문법, 단일 읽기 쿼리, 부작용, 테이블·열 이름 | 질문 해석과 업무 정의의 정확성 |
| 검색 문맥 검사 | SQL이 사용하는 테이블을 앞서 검색했는지 | 필요한 테이블을 모두 찾았는지 |
| 계산식 검사 | 카탈로그에서 SQL 표현식을 해석할 수 있는지, 동일 개념의 표현식 중복 | 계산식이 업무 정의와 맞는지 |
| 관계 후보 검사 | 제안한 조인으로 연결되는 행이 있는지 등 | 그 관계가 업무적으로 타당한지 |
| certification | 용어·설명·계산식 등의 검토 상태 | 데이터·답변의 자동 사실 검증이나 실행 권한 |

`rules` 기능도 있지만 확인한 구현은 저장한 검색 조건에 맞는 카탈로그 항목에 태그를 붙이는 기능이다. SHACL 제약 검사나 OWL 추론과 같은 기능으로 해석하지 않는다.

예를 들어 `SELECT * FROM products WHERE stock > 0`은 SQL 검사를 통과할 수 있다. 그러나 주문 가능 조건이 예약 수량과 판매 상태까지 고려해야 한다면, 실행 가능한 SQL이어도 업무상 필요한 조건을 놓쳤을 수 있다. 이 추가 조건을 명시하고 필요한 근거를 제공해야 별도 정책 검사가 가능하다. 동일 조건을 SQL·Python·SHACL 중 어느 것으로 표현할지는 별도 설계 선택이다.

## 우리 시스템에 남길 책임

자료실은 원본, 외부 제안, 사람의 수정과 승인, 자료 버전, 실행 근거를 연결해 보관한다. 정책 문서에서 업무 규칙을 정하고 승인하는 과정도 별도 책임으로 둔다. DB의 의미 모델을 만들었다는 사실만으로 문서 정책의 추출·적용까지 완료했다고 볼 수는 없다.

통합 시에는 실제로 생성한 초안과 조회 근거를 저장한 뒤 검토 경로를 나눈다. 쿼리·자료·의미 모델의 버전을 함께 기록하면 나중에 답변이 어떤 자료와 해석에 의존했는지 확인할 수 있다.

## SHACL의 위치와 검사 대상

SHACL은 선택된 조회 근거를 RDF로 표현하고 선언한 Shape에 맞는지 검사하는 역할을 맡는다. 수량의 타입과 범위, 필요한 값과 연결, 명시한 적용 조건 등이 검사 대상이 될 수 있다. 보고서에는 위반 대상, 속성 경로, 제약과 검사 범위를 남긴다.

자연어 답변 전체의 진실성이나 검색의 완전성을 SHACL이 보증하지는 않는다. 규칙이 없는 문제, 가져오지 못한 근거, 외부 세계의 사실 여부는 검사 통과만으로 확인할 수 없다. 기본안은 위반을 발견하면 답변을 일괄 차단하는 대신, 최종 답변과 사람이 검토할 자료로 제공하는 것이다.

현재 제한된 경로에는 선택 근거의 SHACL 검토와 DB 타입·필수값에서 만드는 진단 기능이 있다. 업무 규칙을 자동으로 완성하거나 upstream 질의 경로와 결합한 효과까지 검증한 상태는 아니다.

## 같은 초안에서 나누는 검토 비교

| 조건 | 제공하는 검토 자료 | 확인할 차이 |
| --- | --- | --- |
| A 자체 검토 | 같은 질문·초안·조회 근거 | 모델이 스스로 수정하거나 유지하는 판단 |
| B Python 검토 | 같은 근거에 동일 업무 정책을 적용한 보고서 | 명시적 검사 결과를 제공한 효과 |
| C SHACL 검토 | 같은 근거를 RDF로 표현해 동일 정책을 검사한 보고서 | 표준 제약 표현과 검토 근거의 활용 |

A/B/C는 이 제안에서 사용하는 이름이며 이전 실험의 조건명을 바꾸지 않는다. Python과 SHACL에는 같은 정책을 제공하고 SHACL 조건에만 추가 원본 조회를 허용하지 않는다. 모델과 생성 예산도 맞춘다. 정확성, 근거 지지, 근거 없는 확신, 불필요한 보류, 검토할 항목, 비용은 사후 평가에서 나누어 본다.

연구 질문은 “검증이 없는 실행기에 SHACL을 붙이면 좋아지는가”가 아니다. 기존 SQL·관계 검사를 통과한 뒤에도 남는 업무 의미·적용 조건의 오류를 명시적 정책 검사가 추가로 발견하는지 확인하려 한다. 이 구조만으로 SHACL의 우위를 주장할 수는 없다. 최종 답변이 같다면 규칙을 공유하고 변경 사항을 추적하는 데 어떤 도움이 있었는지를 별도로 확인해야 한다. 유지보수나 재사용의 장점도 실제로 관찰하기 전에는 설계상의 기대에 머문다.

## 실제 연결과 미실행 비교

쇼핑몰 예제에서 실제 upstream 질문 두 건을 실행했다. 재고 조건 조회에서 상품 5개, 별도 집계 질문에서 상품 6개·재고 합계 79개를 확인했다. 두 질문은 조건이 다르다. 승인 설명 8개를 upstream 의미 카탈로그에 반영하고 검색 가능 여부도 확인했다. 이 실행만으로 질문 정확도나 SHACL 효과를 일반화하지 않는다.

이커머스·제조·조직 운영의 합성 개발 자료 740행·정책 문서 10개와 질문 18개를 준비했다. 기존 실행기와 NVIDIA 실행기의 비교 슬롯은 36개이며 실제 비교는 아직 미실행이다. 이 비교는 준비된 스키마·기본 설명을 이용한 질문 실행 비교로, 의미 모델 자동 생성 능력이나 위 A/B/C 검토 효과를 평가한 결과가 아니다.

저장된 결과에 한정해 추론 검토도 수행했다. OWL-RL 프로파일에서 RDFS 공리를 적용했으며 OWL 고유 추론이나 업무상 SHACL 제약의 효과로 제시하지 않는다. 이 글과 그림의 개정 과정에서는 새 유료 호출을 하지 않았다.

## 참고 구현

- [NVIDIA auto-ontology 아키텍처 — 확인한 커밋](https://github.com/NVIDIA/auto-ontology/blob/a12fec75226a54ffc91752cca9538f1f01f760eb/docs/architecture.md)
- [현재 연결한 upstream 버전](https://github.com/NVIDIA/auto-ontology/tree/ee42eff638ebd136c1c4fe4ab290785f912bb4bc)
- [필드 승인과 실제 조회 사이의 공백](../lessons-learned/2026-11-25-approved-field-query-gap.md)
- [생성 SQL·검색 문맥 검사](https://github.com/NVIDIA/auto-ontology/blob/ee42eff638ebd136c1c4fe4ab290785f912bb4bc/auto_ontology/retrieval/text_to_sql/react/run_sql.py)
- [SQL 계산식 검증](https://github.com/NVIDIA/auto-ontology/blob/ee42eff638ebd136c1c4fe4ab290785f912bb4bc/auto_ontology/server/sql_attributes/service.py)
- [관계 후보·조인 검사](https://github.com/NVIDIA/auto-ontology/blob/ee42eff638ebd136c1c4fe4ab290785f912bb4bc/auto_ontology/semantic/semantic_fk.py)
- [검색 기반 태그 규칙](https://github.com/NVIDIA/auto-ontology/blob/ee42eff638ebd136c1c4fe4ab290785f912bb4bc/auto_ontology/server/rules/router.py)

## SVG (font base64 omitted only)
<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1510" viewBox="0 0 1600 1510" role="img" aria-labelledby="title desc">
<title id="title">auto-ontology 자체 검사와 별도 업무 규칙 검토의 역할</title>
<desc id="desc">DB 메타데이터와 의미 모델에서 시작해 auto-ontology의 LLM 의미 검색·SQL 생성, 코드 기반 SQL 검사를 거쳐 답변과 근거를 저장한다. 같은 근거에 자체 검토, 동일 정책 Python, SHACL 보고서를 비교하는 후속 연구를 구분한다. 자체 SQL 검사는 이미 존재하며 SHACL은 외부 사실성이나 질문 해석을 보증하지 않는다. 실제 쇼핑몰 질문 연결은 확인했고 세 분야 36건 비교와 보고서 효과 평가는 미실행이다.</desc>
<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#555"/></marker></defs>
<style>@font-face{font-family:DiagramNoto;src:url(data:font/woff2;base64,[embedded Noto subset omitted]) format("woff2");font-weight:100 900;}text{font-family:DiagramNoto,'Noto Sans CJK KR','Noto Sans KR',sans-serif;fill:#242424}.title{font-size:32px;font-weight:700}.sub{font-size:19px;fill:#555}.lane{font-size:23px;font-weight:700}.head{font-size:21px;font-weight:700}.body{font-size:19px}.small{font-size:17px;fill:#555}.box{fill:#fff;stroke:#777;stroke-width:1.5}.group{fill:#f5f5f5;stroke:#ccc}.line{fill:none;stroke:#555;stroke-width:2;marker-end:url(#arrow)}.planned{stroke-dasharray:7 5}</style>
<rect width="1600" height="1510" fill="#fff"/>
<text x="40" y="54" class="title">auto-ontology의 자체 검사 위에, 별도 업무 규칙 검토를 연결한다</text>
<text x="40" y="88" class="sub">2026-11-25 개정 · Factory Lab 역할과 검증 범위 · 무채색 / Noto Sans</text>
<rect x="30" y="112" width="1540" height="230" class="group"/>
<text x="50" y="149" class="lane">01  자료와 의미 모델 — 구조 수집과 의미 제안을 구분</text>
<rect x="50" y="170" width="340" height="146" class="box"/>
<text x="70" y="204" class="head">원본 DB · 정책 문서</text>
<text x="70" y="240" class="body">코드: 테이블·열·타입·외래키</text>
<text x="70" y="269" class="body">문서: 업무 정의·적용 시점</text>
<text x="70" y="298" class="body">자료 지문·버전 보존</text>
<rect x="430" y="170" width="500" height="146" class="box"/>
<text x="450" y="204" class="head">auto-ontology · 의미 모델</text>
<text x="450" y="240" class="body">LLM: 설명·개념·관계·계산식 제안</text>
<text x="450" y="269" class="body">사람: 원본 대조 → 수정·검토</text>
<text x="450" y="298" class="body">이번 비교: 준비된 스키마·기본 설명 사용</text>
<rect x="970" y="170" width="575" height="146" class="box"/>
<text x="990" y="204" class="head">Factory Lab · 승인과 카탈로그 연결</text>
<text x="990" y="240" class="body">원본 접근 허용 ≠ 필드 의미 승인 ≠ 실행 허용</text>
<text x="990" y="269" class="body">승인 설명 → upstream 의미 카탈로그·임베딩</text>
<text x="990" y="298" class="body">certification은 검토 표시이며 실행 권한과 별개</text>
<path d="M390 243H428" class="line"/>
<path d="M930 243H968" class="line"/>
<rect x="30" y="362" width="1540" height="320" class="group"/>
<text x="50" y="399" class="lane">02  질문 실행 — auto-ontology도 LLM과 자체 검사를 사용</text>
<rect x="50" y="420" width="325" height="134" class="box"/>
<text x="70" y="454" class="head">질문 + 접근 가능한 자료</text>
<text x="70" y="490" class="body">NVIDIA 또는 기존 실행기 선택</text>
<text x="70" y="519" class="body">기존 고정 조회 경로는 유지</text>
<rect x="415" y="420" width="520" height="134" class="box"/>
<text x="435" y="454" class="head">NVIDIA · 의미 검색 → SQL 생성</text>
<text x="435" y="490" class="body">임베딩 검색 + 이름 검색 / LLM 도구 선택</text>
<text x="435" y="519" class="body">LLM이 SQL 작성 → 검사·실행 → 답변</text>
<rect x="975" y="420" width="570" height="134" class="box"/>
<text x="995" y="454" class="head">DB 조회 → 초안·근거 저장</text>
<text x="995" y="490" class="body">검색 문맥·SQL·실제 반환 행·오류·비용</text>
<text x="995" y="519" class="body">자료·의미 모델 버전과 실행 상태 보존</text>
<path d="M375 487H413" class="line"/>
<path d="M935 487H973" class="line"/>
<rect x="50" y="575" width="1495" height="82" class="box"/>
<text x="70" y="604" class="body">upstream 자체 검사  |  SQL 문법·읽기 전용·이름 참조·검색한 테이블 범위 / 계산식 해석·중복 / 관계 후보 조인 확인</text>
<text x="70" y="635" class="small">통과의 의미: 검사한 구조·실행 조건을 만족함. 질문 해석·업무 정의의 정확성이나 데이터 전체 무결성은 별도 문제.</text>
<rect x="30" y="702" width="1540" height="475" class="group"/>
<text x="50" y="740" class="lane">03  저장된 동일 초안·근거에서 별도 검토 — 비교 설계, 효과 미검증</text>
<rect x="50" y="762" width="700" height="117" class="box"/>
<text x="70" y="796" class="head">Factory Lab · 실행 기록 고정</text>
<text x="70" y="832" class="body">실행됨 / 빈 결과 / accepted-but-not-run / 실패 구분</text>
<text x="70" y="861" class="body">검토 단계에서 새 원본 조회·평가 정답 전달 없음</text>
<rect x="790" y="762" width="755" height="117" class="box"/>
<text x="810" y="796" class="head">사람이 정한 업무 정책 + 검사 범위</text>
<text x="810" y="832" class="body">예: 재고·예약 수량·판매 상태의 선언한 적용 조건</text>
<text x="810" y="861" class="body">정책 작성·정확성은 별도 검토 / 의미 모델에서 자동 완성되지 않음</text>
<rect x="50" y="918" width="465" height="146" class="box planned"/>
<text x="70" y="952" class="head">A  자체 검토</text>
<text x="70" y="988" class="body">질문·초안·조회 근거로 모델이 검토</text>
<text x="70" y="1017" class="body">추가 정책 검사 보고서 없음</text>
<text x="70" y="1046" class="body">같은 모델·공통 생성 예산</text>
<rect x="550" y="918" width="465" height="146" class="box planned"/>
<text x="570" y="952" class="head">B  Python 보고서</text>
<text x="570" y="988" class="body">같은 근거 + 선언한 업무 정책</text>
<text x="570" y="1017" class="body">코드로 검사 → 결과·미확인 범위</text>
<text x="570" y="1046" class="body">보고서를 모델·사람에게 제공</text>
<rect x="1050" y="918" width="495" height="146" class="box planned"/>
<text x="1070" y="952" class="head">C  SHACL 보고서</text>
<text x="1070" y="988" class="body">같은 근거를 RDF로 표현 + 같은 정책</text>
<text x="1070" y="1017" class="body">Shape 검사 → 대상·경로·위반·범위</text>
<text x="1070" y="1046" class="body">보고서를 모델·사람에게 제공</text>
<path d="M400 879V899H282V916" class="line planned"/>
<path d="M400 899H782V916" class="line planned"/>
<path d="M782 899H1297V916" class="line planned"/>
<text x="50" y="1104" class="head">사후 평가: 오류 발견·누락 / 최종 답변·근거 지지 / 불필요한 보류 / 호출·비용 — 각각 구분</text>
<text x="50" y="1140" class="small">Python과 SHACL의 정책·근거는 동일하게 맞춘다. 규칙 적합성은 외부 사실성·검색 완전성·답변 정답을 보증하지 않는다.</text>
<rect x="30" y="1197" width="1540" height="275" class="group"/>
<text x="50" y="1236" class="lane">04  지금 확인한 것과 아직 비교하지 않은 것</text>
<text x="50" y="1274" class="body">실행 확인  ·  실제 upstream 질문 경로 연결 / 쇼핑몰 질문 2건 / 승인 설명 8개 반영·검색 확인</text>
<text x="50" y="1310" class="body">비교 미실행  ·  세 분야 18개 질문 × 기존·NVIDIA = 36건 / 위 A·B·C 보고서의 답변 개선 효과</text>
<text x="50" y="1346" class="body">제한된 추론 확인  ·  OWL-RL 프로파일에서 RDFS 공리 적용. OWL 고유 기능·업무 판단 개선 증거는 아님.</text>
<text x="50" y="1387" class="small">실선: 역할·데이터 흐름 설명. 점선: 후속 검토 비교. 각 upstream 검사 전체를 Factory Lab에서 실행 검증한 것은 아님.</text>
<text x="50" y="1423" class="small">실행 pin ee42eff… · Apache-2.0  |  질문 실행기 비교 ≠ 의미 모델 자동 생성 평가 ≠ SHACL 효과 평가</text>
</svg>
