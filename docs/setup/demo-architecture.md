# 데모 코드 구조와 실행 경로

현재 저장소에는 연구용 제조 화면과 자료실이 함께 있다. 기능을 새로 나누거나 과거 실험 코드를 삭제하지 않고 실행 입구와 책임을 정리했다. 연구 결과·실패·비용 기록은 기존 경로에 보존한다.

## 사용자 흐름

```mermaid
flowchart TD
  A[CSV·정책 문서 또는 등록 SQLite] --> B[원본 보관·해시·자료 버전]
  B --> C[원본 표본과 필드 검토]
  B --> D[선택적 auto-ontology 제안]
  D --> C
  C --> E[사람 승인·수정 이력]
  E --> F[기존 조회 도구로 질문]
  E --> G[별도 준비한 NVIDIA 카탈로그에 설명 반영]
  G --> H[의미 검색·SQL 생성·검사·실행]
  F --> I[원본 조회 결과·답변·미해결 요구]
  H --> I
  I --> J[선택한 근거의 Python·SHACL·OWL 검토]
  B --> K[DB 선언 기반 SHACL 초안·표본 검사]
```

실선은 가능한 기능 연결을 나타내며 모든 경로가 기본 실행에서 활성화된다는 뜻은 아니다. 특히 NVIDIA 경로에는 upstream·전용 카탈로그·모델·원본 접근·예산 설정이 추가된다. DB 선언 검사와 질문 근거 검토도 별개다.

## 실행 입구

| 파일·디렉터리 | 역할 |
|---|---|
| `apps/factory_lab/public_server.py` | 로컬 HTTP 서버, 실행 옵션, Host·Origin·CSRF 확인 |
| `apps/factory_lab/public_static/` | 자료실·채팅·실행 상세 화면. 별도 프런트엔드 빌드 없이 정적 파일 제공 |
| `apps/factory_lab/public_runtime.py` | 제조 연구 화면의 저장 답변 재생, 명시적 유료 실행, 비용 예약 |
| `apps/factory_lab/workspace_service.py` | 자료실 요청의 분기, 버전·작업·어댑터 연결 |
| `apps/factory_lab/workspace_store.py` | 자료실·제안·실행·승인·과거 버전 저장 |
| `apps/factory_lab/workspace_database*.py` | SQLite 등록·고정 스냅샷·예제 생성·표본 조회·필드 승인 |
| `apps/factory_lab/workspace_query*.py` | 검토한 관계·조회 정의·실행 결과와 근거 연결 |
| `apps/factory_lab/preparation.py` | CSV·정책 문서 준비와 기존 필드·정책 검토 |
| `apps/factory_lab/auto_ontology_*.py` | 고정 upstream의 생성·질문·승인 설명 반영 어댑터와 격리 작업 프로세스 |
| `apps/factory_lab/native_question_*.py` | NVIDIA 질문 경로의 원본 허용·결과·근거 투영·별도 추론 연결 |
| `apps/factory_lab/extension_gateway*.py` | 외부 모델 요청의 상한·비용·기록·전송 경계 |
| `apps/factory_lab/shared_server.py` | 별도 운영자 설정을 받는 인증 공유 서버. 기본 서버와 구분 |
| `examples/factory_lab/` | 공개 예제·설정 템플릿·외부 확장 안내 |
| `experiments/`, `research/` | 기존 실험 구현과 보존 자료. 기본 앱의 일부 고정 정책도 참조 |
| `tests/` | 모의 모델·실제 로컬 DB·검토·경계 조건의 소프트웨어 검사 |

`Dockerfile`과 `compose.yaml`은 기본 로컬 자료실을 포장한다. 인증 공유 서버나 NVIDIA·Neptune까지 자동 배포하지 않는다. `_workspace/`는 로컬 운영 기록이며 공개 설치의 필수 입력으로 삼지 않는다.

## 두 질문 실행기의 차이

기존 실행기는 제공된 도구와 승인된 조회 범위를 사용한다. 제조 경로는 고정 질의의 선택·조합을 사용하고 자료실은 승인한 원본 열 조회나 검토한 질의 정의를 제공한다. 모델이 질문을 잘못 해석할 가능성은 남는다.

NVIDIA 실행기는 공식 Python 실행 경로에서 의미 검색과 SQL 생성·검사를 수행한다. `NativeQuestionBackend.prepare`, `invoke_question`, 격리 작업 프로세스의 `pipeline.create_steps/run_steps`가 주요 연결점이다. 실행 SQL·반환 행·모델 문장을 보존하고 실행되지 않은 SQL을 조회 성공으로 표시하지 않는다.

실패해도 기존 실행기로 자동 전환하지 않는다. 실제로 어느 실행기가 어떤 원본과 카탈로그를 사용했는지 기록한다.

## 승인과 검토의 의미

필드 승인은 특정 원본 열의 사용과 저장한 설명에 관한 사람의 결정이다. 설명 없이도 승인할 수 있다. 빈 설명을 온톨로지 의미가 검증된 상태로 바꾸지 않으며 관계·계산식·실행 질의·원본 전체 접근 허용을 자동 승인하지 않는다.

SHACL은 제출된 사실과 선언한 제약의 적합성을 검사한다. OWL·RDFS 추론은 지원 프로파일의 규칙으로 도출할 수 있는 사실을 계산한다. 두 기능 모두 외부 세계의 사실성이나 검색하지 않은 자료의 완전성을 보증하지 않는다. 같은 정책의 Python 구현도 비교·검토 수단으로 남긴다.

## 보관과 복구

로컬 `--data-dir` 또는 Docker 데이터 볼륨에 자료실, 승인 버전과 실행 결과를 보관한다. 등록 원본 디렉터리는 자료실 DB와 함께 보존한다. 비용 원장·실패·원본 해시를 지워 실행 상한이나 오류를 우회하지 않는다.

공유 데모의 운영 주소나 개인 연구 기록은 재현용 공개 예제에 포함하지 않는다. 저장소의 코드 라이선스, 예제 데이터 라이선스와 upstream 라이선스는 각각 확인한다. 설치·기능별 제한은 [단계별 실행 안내](demo-quickstart.md)에 정리했다.
