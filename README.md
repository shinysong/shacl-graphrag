# Factory Lab · SHACL GraphRAG

CSV·SQLite·정책 문서를 연결하고 필드 의미를 검토한 뒤 질문의 조회 근거와 검토 결과를 확인하는 연구용 작업 공간입니다. 제조와 쇼핑몰 자료는 시작용 예제이며 일반적인 답변 정확도나 운영 환경의 안전성을 보장하는 제품은 아닙니다.

현재 구현은 두 질문 경로를 구분합니다.

- **기존 실행기**: LLM이 제공된 조회 도구와 조건을 선택합니다. 원본 열 조회, 승인한 질의, 제조 고정 질의 등을 사용합니다.
- **NVIDIA auto-ontology 실행기**: 별도 설치한 upstream의 의미 검색과 SQL 생성·검사를 호출합니다. 기본 실행에 포함되지 않으며 운영자가 허용한 등록 DB에서 사용합니다.

SHACL·Python·OWL 검토는 적용할 근거와 규칙을 정해 별도로 수행합니다. 조회 성공이나 SHACL 통과가 답변의 사실성·완전성을 뜻하지 않습니다. 연구 결과는 [연구 동결 기록](docs/releases/research-freeze-001.md)과 [연구 사이트](https://shinysong.github.io/shacl-graphrag/)에 보존합니다.

AWS 연구 서버를 정리할 때는 [서버 종료·백업·자료 이어보기 안내](docs/setup/aws-shutdown.md)를 따릅니다. Paseo가 종료된 뒤에도 GitHub와 맥에서 확인할 수 있습니다.

## 1단계 · API 키 없이 실행

Python 3.11 이상, Git, [uv](https://docs.astral.sh/uv/)가 필요합니다. 검증 대상은 Linux이며 macOS·Windows의 직접 실행은 별도 검증하지 않았습니다. Windows에서는 WSL2의 Linux 환경을 사용할 수 있습니다.

```bash
git clone https://github.com/shinysong/shacl-graphrag.git
cd shacl-graphrag
uv sync --locked
mkdir -p _workspace/local-demo/runtime _workspace/local-demo/registry
uv run --locked python -m apps.factory_lab.public_server \
  --data-dir _workspace/local-demo/runtime \
  --workspace-database-registry _workspace/local-demo/registry
```

브라우저에서 **http://localhost:9261/workspace**를 여세요. 새 저장소 → DB 연결하기 → 예시 SQLite DB 연결을 선택하면 쇼핑몰의 테이블 3개와 원본 표본을 볼 수 있습니다. 이 과정은 LLM을 호출하지 않습니다. 원격 서버에서는 SSH 터널이 필요합니다.

기존 제조 연구 화면은 **http://localhost:9261/** 입니다. 저장된 답변을 읽는 재생 모드는 모델이나 그래프 서버를 호출하지 않습니다. 기본 실행에는 API 키·Docker·AWS·Neo4j·Neptune이 필요하지 않습니다.

## 2단계 · 예제 검토와 직접 조회

1. 쇼핑몰 예제에서 `products` 테이블을 선택하고 최대 10행 미리보기를 확인합니다.
2. 데이터 정리에서 사용할 열을 선택해 승인합니다. **설명은 비워 둬도 승인 가능**하며, 전체 선택과 일괄 승인도 지원합니다.
3. 질문하기의 직접 조회에서 승인한 원본 열과 값을 선택해 조회합니다. 예를 들어 상품번호 `P-106`의 기록을 확인할 수 있습니다.
4. DB 선언에서 SHACL 초안을 만들고 표본 검사 결과를 확인합니다. 타입·NOT NULL 검사이며, 재고의 최신성이나 주문 변경 가능 여부를 검증하는 기능은 아닙니다.

CSV·정책 문서 예제는 [세 파일 쇼핑몰 예제](examples/factory_lab/workspace/commerce-lines/README.md)를 사용합니다. 정책 적용과 관계의 의미 검토는 필드 승인과 구분합니다.

## 3단계 · Docker로 실행

Linux의 Docker Engine과 Compose 플러그인을 사용하는 로컬 실행 경로입니다.

```bash
docker compose up --build -d
```

같은 **http://localhost:9261/workspace**를 엽니다. 로컬 전용 서버의 Host·Origin 검사를 유지하기 위해 Linux host network를 사용합니다. Docker Desktop·다른 OS의 동작은 별도 검증 범위입니다. 데이터 보관, 포트 변경과 종료는 [단계별 실행 안내](docs/setup/demo-quickstart.md)에 있습니다.

## 4단계 · LLM과 외부 확장 연결

| 사용하려는 기능 | 추가 준비 | 안내 |
|---|---|---|
| 기존 질문 실행기·의미 초안 LLM | OpenRouter 키, 모델·가격·예산 설정, 명시적 실행 옵션 | [LLM 실행 설정](docs/setup/factory-lab-public.md) |
| NVIDIA 의미·관계 제안 | 고정 upstream, 별도 Python 환경, 전용 PostgreSQL/pgvector, 별도 예산 | [외부 확장 설치·실행](examples/factory_lab/extensions/operator/README.md) |
| NVIDIA DB 질문 | 의미 카탈로그·인덱스, 등록 원본 접근 허용, 질문 실행기 연결 | [실행기 역할과 현재 연결 범위](docs/setup/native-db-question.md) |
| OpenOntologies 추론 | 별도 빌드한 실행 파일, 입력 RDF와 지원 프로파일 | [외부 확장 설치·실행](examples/factory_lab/extensions/operator/README.md) |

기본 Docker 이미지는 위 외부 도구나 유료 기능을 자동으로 켜지 않습니다. 현재 공유 데모의 NVIDIA 통합은 운영자 설정을 포함한 연결 사례이며 임의 DB를 연결하면 모든 기능이 자동 준비되는 배포 패키지는 아닙니다. 원본 생성·관계 제안·필드 승인·검색 반영·질문 실행은 서로 다른 작업입니다.

## 코드와 검증

[코드 구조와 실행 경로](docs/setup/demo-architecture.md)에서 화면·서버·원본 등록·외부 어댑터·검토·비용 원장의 연결을 설명합니다. [단계별 실행 안내](docs/setup/demo-quickstart.md)에는 설치 확인, 예제 실행, 데이터 보관, 문제 해결과 기능별 검증 범위가 있습니다.

```bash
uv run --locked python -m pytest -q \
  tests/test_factory_public.py \
  tests/test_workspace_database_example.py \
  tests/test_workspace_extension_review.py \
  tests/test_auto_ontology_reviewed_model.py
```

테스트에는 모의 모델 응답을 사용합니다. 소프트웨어 검사와 실제 LLM 답변의 품질 평가는 구분합니다. 유료 호출은 기본적으로 꺼져 있고 실패와 비용 기록은 보존합니다.

## 프로젝트 상태와 라이선스

현재는 기능 확장보다 재현 가능한 실행과 정리를 우선하는 연구용 구현입니다. 공개 다중 사용자 서비스, 대규모 운영 성능, 모든 DB에 대한 자동 의미 매핑은 보장하지 않습니다. 로컬 서버에는 공개 서비스용 로그인이 없으므로 외부에 그대로 노출하지 않습니다.

자체 코드는 [Apache-2.0](LICENSE)으로 배포합니다. 예제별 데이터 라이선스와 제3자 고지는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 확인하세요. SQLite 쇼핑몰 예제는 CC0-1.0이며 연구 데이터의 기존 라이선스는 별도로 유지합니다.
