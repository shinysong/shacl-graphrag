# Factory Lab 단계별 실행 안내

이 안내에서는 새 작업 디렉터리에서 자료실을 열고 쇼핑몰 예제를 연결한 뒤 승인한 열을 직접 조회한다. 이 기본 경로는 API 키나 외부 그래프 DB가 없어도 동작한다. 실제 LLM·NVIDIA 실행기는 별도 설정으로 구분한다.

## 준비물과 실행 범위

| 경로 | 준비물 | 사용할 수 있는 기능 |
|---|---|---|
| 로컬 Python | Linux, Git, Python 3.11 이상, uv | 저장 답변, CSV·정책 문서, SQLite 예제, 필드 승인·직접 조회, DB 선언 기반 SHACL 표본 검사 |
| 기본 Docker | Linux Docker Engine, Compose 플러그인 | 로컬 Python과 같은 기본 기능. 실행 기록은 볼륨에 보관 |
| 기존 LLM 실행기 | 위 환경 + OpenRouter 키·가격·예산 설정 | 명시적으로 켠 의미 초안·기존 도구 선택·답변 생성 |
| 외부 확장 | upstream별 설치·전용 서비스·원본 접근·예산 설정 | NVIDIA 의미 생성·DB 질문 또는 OpenOntologies 추론의 지원된 범위 |

Python 경로와 Docker 경로는 둘 중 하나를 고른다. 같은 포트에서 동시에 실행하지 않는다. 지금 운영 중인 공유 데모의 주소·인증번호·기간 제한은 개별 운영 설정이며 이 저장소를 복제한다고 함께 생성되지는 않는다.

## 1단계 · 설치와 서버 시작

저장소를 새 디렉터리에 복제한다.

```bash
git clone https://github.com/shinysong/shacl-graphrag.git
cd shacl-graphrag
uv sync --locked
mkdir -p _workspace/local-demo/runtime _workspace/local-demo/registry
uv run --locked python -m apps.factory_lab.public_server \
  --data-dir _workspace/local-demo/runtime \
  --workspace-database-registry _workspace/local-demo/registry
```

터미널에 `Factory Lab: http://localhost:9261/`가 표시되면 서버가 시작된 것이다. 브라우저에서 `http://localhost:9261/workspace`를 연다. `--workspace-database-registry`는 미리 만든 전용 디렉터리를 가리켜야 한다. 이 옵션이 없으면 CSV 자료실은 사용할 수 있지만 예제 DB 연결은 활성화되지 않는다.

서버는 `127.0.0.1`에서 실행한다. EC2 같은 원격 호스트라면 자신의 컴퓨터에서 SSH 터널을 열고 로컬 주소에 접속한다. `<SSH_HOST>`는 자신의 SSH 설정에 있는 호스트 이름으로 바꾼다.

```bash
ssh -N -L 9261:127.0.0.1:9261 <SSH_HOST>
```

기본 실행은 로그인 없는 로컬 단일 사용자용이다. 공유 서비스 운영은 별도 인증·접근·비용 설정이 필요하다.

## 2단계 · 예제 DB와 원본 확인

1. 자료실에서 새 저장소를 만든다.
2. DB 연결하기 → 예시 SQLite DB 연결을 선택한다.
3. `products`, `orders`, `order_items` 테이블 목록을 확인한다.
4. `products`를 선택해 최대 10행 미리보기를 연다.

예제에는 상품 6행, 주문 2행, 주문항목 3행이 있다. 표본을 읽는 과정에서 LLM은 호출하지 않는다. 원본은 [shop.sql](https://github.com/shinysong/shacl-graphrag/blob/cursor/add-readme-gitignore/examples/factory_lab/database-onboarding/shop.sql)에서 생성하고 등록 스냅샷으로 보존한다. 실제 고객·재고 자료가 아닌 작성한 가상 데이터다.

자신의 SQLite 자료는 운영자 등록 명령으로 스냅샷을 만들고 화면에서 등록된 원본을 선택한다. 브라우저가 서버의 임의 파일 경로나 SQL을 직접 지정하는 방식은 아니다. 등록 옵션은 다음 도움말로 확인한다.

```bash
uv run --locked python -m apps.factory_lab.database_sources_cli --help
```

CSV·정책 문서는 [세 파일 쇼핑몰 예제](https://github.com/shinysong/shacl-graphrag/tree/cursor/add-readme-gitignore/examples/factory_lab/workspace/commerce-lines)와 [자료실 사용 안내](workspace.md)를 따른다. CSV 업로드 한도와 등록 DB 한도는 서로 다르다.

## 3단계 · 필드 승인과 직접 조회

데이터 정리에서 `products`의 `sku`, `name`, `available`을 선택하고 원본 조회 용도로 승인한다. 설명은 선택 입력이다. 설명을 비워 승인하면 빈 문자열을 보관하며 시스템이 의미를 지어내지는 않는다.

원본 값이 NULL이거나 빈 값인 것은 승인 금지 조건이 아니다. 외부 제안 비교 표에서 체크할 수 없다면 후보 부재·중복·미지원·이전 버전 여부와 표시된 사유를 확인한다. **필터 결과 전체 선택**은 현재 표·검색 조건의 모든 페이지에 적용한다. 선택만으로 승인되지 않으며 승인 미리보기에서 최종 확인한다.

LLM이 없는 기본 실행에서는 질문하기의 직접 조회 기능으로 승인한 `products.sku`와 값 `P-106`을 선택한다. 해당 상품의 기록을 확인하고 실행 기록의 자료 버전·출처를 연다. 자연어 채팅이 활성화돼 있다는 뜻은 아니다.

필드 승인, 관계 정의 승인, 실행할 질의 승인, NVIDIA의 원본 접근 허용은 서로 다른 기록이다. 필드 하나를 승인했다고 모든 SQL이나 업무 판단이 허용되지는 않는다.

## 4단계 · SHACL 표본 검사

DB 연결 안내의 SHACL 검토 화면을 연다. DB 선언에서 초안을 만든 뒤 표본 검사·결과 저장을 실행한다. 이 경로는 `pySHACL`을 사용하며 별도 그래프 DB나 LLM이 필요하지 않다.

현재 초안은 선언된 자료형과 NOT NULL 등을 사용한다. 표본의 검사 범위와 결과를 함께 읽는다. 표본 적합성은 전체 DB의 적합성, 실제 재고, 정책의 타당성 또는 최종 답변의 정확성을 보증하지 않는다. 별도 RDF·OWL 추론 실행은 OpenOntologies 확장 경로다.

## Docker 실행과 데이터 보관

Linux Docker Engine과 Compose 플러그인을 사용한다. 기본 서버의 로컬 접근 검사를 유지하기 위해 host network를 쓴다. `ports:`로 공개 인터페이스에 노출하는 구성은 아니다. Docker Desktop과 macOS·Windows 호스트 네트워크는 이 배포의 검증 범위에 포함하지 않는다.

```bash
docker compose up --build -d
docker compose ps
docker compose logs --tail 40 factory-lab
```

`http://localhost:9261/workspace`에 접속하고 앞의 예제 연결·승인·직접 조회를 반복한다. 이미 9261번 포트를 사용 중이라면 처음부터 다른 포트로 실행한다.

```bash
FACTORY_LAB_PORT=9297 docker compose up --build -d
```

이 경우 브라우저 주소도 `http://localhost:9297/workspace`로 바꾼다. 같은 Compose 프로젝트의 포트 설정은 일관되게 유지한다.

종료는 다음 명령을 사용한다.

```bash
docker compose down
```

다시 `docker compose up -d` 하면 같은 이름의 볼륨에 남은 자료실·승인·실행 기록을 사용한다. `down -v`는 볼륨을 삭제하므로 정상 종료 절차에 포함하지 않는다. 원본 업로드·DB 등록 자료도 개인 자료일 수 있으므로 볼륨을 공개하지 않는다. 기본 이미지에는 API 키·연구자의 기존 실행 기록·외부 upstream 체크아웃을 넣지 않는다.

## 선택적 LLM 실행

[LLM 실행 설정](factory-lab-public.md)의 모델·제공자·현재 가격·예산 설정을 완료한 뒤 켠다. `.env`의 모델 이름만 바꿔서는 활성화되지 않는다. 예시 설정의 모델·제공자 자리표시자를 실제 값으로 채워야 한다.

기존 자료실의 LLM 의미 초안과 질문 기능을 함께 켜는 로컬 실행 예다. 실행 전에 해당 파일들을 준비하고 기존 서버를 종료한다. 서버 시작만으로 모델을 호출하지는 않지만 화면에서 실행하면 설정한 예산을 사용한다.

```bash
uv run --locked --env-file .env python -m apps.factory_lab.public_server \
  --data-dir _workspace/local-demo/runtime \
  --workspace-database-registry _workspace/local-demo/registry \
  --live-config _workspace/local-demo/live-config.json \
  --workspace-model-proposals \
  --workspace-questions
```

이미 비용 설정을 저장한 디렉터리에서는 설정·기한을 임의로 바꿔 재시작할 수 없다. 기존 원장을 보존하고 의도적으로 새 세션을 만들 때만 새 데이터 디렉터리를 쓴다. 이 옵션은 기존 실행기이며 NVIDIA 질문 경로를 켜는 옵션이 아니다.

## NVIDIA·OpenOntologies 연결 범위

[운영자 설치 안내](https://github.com/shinysong/shacl-graphrag/tree/cursor/add-readme-gitignore/examples/factory_lab/extensions/operator)를 따른다. 고정 upstream 설치, 전용 PostgreSQL 초기화, 카탈로그 생성, 별도 유료 의미 생성, 검토용 내보내기 가져오기가 구분돼 있다. OpenOntologies는 지원 프로파일의 RDF 추론용으로 별도 빌드한다.

NVIDIA 카탈로그 가져오기는 스키마 관측이며 LLM 의미 생성이 아니다. 의미 생성에는 채팅·임베딩 모델과 별도 예산이 필요하다. 생성 결과를 가져와 승인하는 것과 검색 인덱스에 반영해 NVIDIA 질문 실행기를 연결하는 것도 다르다. [실행기 운영 안내](native-db-question.md)에 실제 코드의 책임과 준비 조건을 정리했다.

현재 공개 패키지는 임의 DB의 NVIDIA 질문 경로를 한 명령으로 준비하는 설치기가 아니다. 공유 데모에서 사용한 원본별 접근 허용·카탈로그·운영 설정은 각 환경에서 다시 준비해야 한다. 이전 연구의 비공개 원장이나 `_workspace` 경로를 복사해 설치를 대신하지 않는다.

## 점검과 문제 해결

| 현상 | 확인할 사항 |
|---|---|
| 접속 불가 | 서버 터미널, 포트, SSH 터널을 확인한다. 원격 서버의 localhost는 자신의 컴퓨터와 다르다. |
| DB 예제 버튼 비활성화 | `--workspace-database-registry`와 기존 디렉터리를 확인한다. |
| 채팅 모델 비활성화 | API 키만으로는 부족하다. live-config와 질문 실행 옵션이 필요하다. |
| 승인해도 NVIDIA 질문 불가 | 의미 승인과 원본 접근 허용·카탈로그·질문 실행기 연결은 별도다. |
| 의미 생성 실패 | 저장된 실행 ID와 로그를 보존한다. 호출 상한·기한·동시 요청·상위 서비스 상태를 구분한다. 자동 재시도하지 않는다. |
| 과거 제안의 선택 불가 | 당시 제안과 현재 자료 버전의 일치 여부를 확인한다. |
| 같은 데이터 디렉터리 사용 중 | 기존 서버를 확인한다. 잠금 파일이나 비용 원장을 지워 우회하지 않는다. |

기본 설치·브라우저·컨테이너 확인은 소프트웨어 재현성 검사다. 실제 외부 모델의 가용성이나 답변 개선 효과를 새로 측정한 결과와 구분한다.
