# AWS 연구 서버 종료와 자료 보관

Paseo에 접속하지 않아도 따라 할 수 있도록 정리한 종료 안내다. AWS 콘솔은 맥의 웹 브라우저에서 열고, 백업은 맥에서 확인한다. 연구용 EC2를 중지하면 이 서버의 Paseo·Factory Lab·SSH 터널도 함께 사용할 수 없게 되므로 **EC2는 마지막에 처리한다.**

작성·공식 문서 확인일은 2026-12-01이다. 아래는 사용자가 수행할 절차이며 이 문서를 작성하면서 AWS 자원을 중지하거나 삭제하지 않았다. 실행 시점의 자원 상태는 콘솔에서 다시 확인한다.

```text
맥 백업·복호화 키 확인
        ↓
마지막 변경분 보관 · 보존 방식 결정
        ↓
Neptune 스냅샷·중지 또는 삭제
        ↓
EC2 중지 또는 종료
        ↓
남은 저장소·예약 작업·청구 확인
```

## 사전 점검 · 백업과 키

다음 링크를 맥의 브라우저에 저장하고 이 문서도 GitHub의 Raw 화면에서 파일로 저장해 둔다. 비공개 저장소는 GitHub 로그인이 필요하다.

- [공개 코드와 실행 안내](https://github.com/shinysong/shacl-graphrag)
- [공개 연구 사이트](https://shinysong.github.io/shacl-graphrag/)
- [비공개 백업 저장소](https://github.com/shinysong/shacl-graphrag-private-backup)
- [맥 다운로드·복구 안내](https://github.com/shinysong/shacl-graphrag-private-backup/blob/main/MAC-DOWNLOAD.md)
- [실제 AWS 자원 식별자와 체크리스트](https://github.com/shinysong/shacl-graphrag-private-backup/blob/main/AWS-CHECKLIST.md)
- [백업 상태와 확인 기록](https://github.com/shinysong/shacl-graphrag-private-backup/blob/main/STATUS.json)

계정 ID·EC2 ID·Neptune 식별자는 비공개 체크리스트와 AWS 콘솔에서 대조한다. 이 공개 안내에는 비밀 키나 개인 자원 식별자를 넣지 않는다.

### 맥에 있어야 할 파일

| 위치·파일 | 역할 |
|---|---|
| `~/Downloads/shacl-graphrag-backup-20261201/` | 암호화 백업·해시·안내 폴더 |
| `~/.backup-keys/shacl-graphrag-20261201.key` | 복호화 키. GitHub에 보관하지 않음 |
| `home-full.tar.zst.gpg` | 전체 홈 사본. 일부 캐시·작업 폴더 등 제외 목록은 백업 안내 참조 |
| `home-essential.tar.zst.gpg` | 재설치 가능한 파일을 덜어낸 핵심 자료 |
| `recovery.tar.zst.gpg` | DB 복구 자료·일관된 SQLite 사본·읽기용 대화 등 |
| `host-config.tar.gz.gpg` | 서버 설정 보완 사본 |
| `SHA256SUMS` | 네 암호화 파일의 해시 목록 |

2026-12-01 사용자 터미널 기록에서 폴더 전송과 키 수신, `recovery`·`home-essential`·`host-config`의 해시 OK, `recovery` 복호화와 첫 목록 출력을 확인했다. `home-full`의 개별 해시 결과와 전체 추출 완료는 아직 별도로 확인해야 한다.

맥에서 다음을 실행한다. 키 내용은 화면에 출력할 필요가 없다.

```bash
cd ~/Downloads/shacl-graphrag-backup-20261201
shasum -a 256 -c SHA256SUMS
test -s ~/.backup-keys/shacl-graphrag-20261201.key
chmod 600 ~/.backup-keys/shacl-graphrag-20261201.key
```

**네 파일 모두 `OK`인지 확인한다.** 파일 누락이나 해시 불일치가 있으면 서버가 켜져 있을 때 다운로드를 다시 확인한다. 서버에서 직접 받았다면 비공개 GitHub에서 같은 자료를 또 받을 필요는 없다.

### 실제 복호화·추출 확인

다음은 맥에서 직접 수행할 확인 절차다. 새 임시 폴더를 만들어 이전 복호화 파일과 섞이지 않게 한다.

```bash
backup_check_dir="$(mktemp -d "$PWD/verify-XXXXXX")"
gpg --batch --pinentry-mode loopback \
  --passphrase-file ~/.backup-keys/shacl-graphrag-20261201.key \
  --output "$backup_check_dir/recovery.tar.zst" \
  --decrypt recovery.tar.zst.gpg
mkdir -p "$backup_check_dir/extracted"
set -o pipefail
zstd -dc "$backup_check_dir/recovery.tar.zst" \
  | tar -xf - -C "$backup_check_dir/extracted"
```

각 명령에 오류가 없는지 확인한다. 끝까지 추출한 뒤 `extracted/recovery/`를 열어 대화 Markdown과 DB 복구 자료를 확인한다. 앞부분 목록만 보는 것으로 전체 추출 확인을 대신하지 않는다.

복호화한 압축 파일과 추출 폴더는 평문 자료다. 키는 비밀번호 관리자나 별도 저장장치에도 보관한다. 서버를 삭제한 뒤 키를 잃으면 GitHub의 암호화 백업도 열 수 없다.

## 1단계 · 마지막 변경분과 보존 방식

### 중지 직전 변경분

처음 백업은 2026-12-01 생성 시점의 사본이다. 그 이후 대화·자료·설정·Git 커밋이 추가될 수 있다. 공개 GitHub의 최신 코드와 문서는 저장소에서 다시 받을 수 있지만 비공개 자료와 대화의 마지막 변경분은 별도 확인이 필요하다.

- [ ] 서버가 켜져 있을 때 마지막 차분 백업과 원격 검증을 완료했다.
- [ ] 추가 백업과 키가 있다면 맥으로 받고 해시·복호화를 확인했다.
- [ ] 유지할 원본·실험 원장·데모 DB·대화가 들어 있는지 확인했다.
- [ ] 공유 데모·유료 실행·자동 발행 등 예약 작업의 종료 여부를 확인했다.
- [ ] 이 서버의 다른 서비스도 함께 멈춰도 되는지 확인했다. 서비스 목록은 비공개 체크리스트를 따른다.

아직 Paseo가 열려 있다면 “중지 직전 마지막 변경분을 백업하고 원격 검증해줘”라고 요청할 수 있다. 서버가 이미 중지됐다면 먼저 다시 시작해 접근해야 하므로 이 확인을 EC2 종료 전에 마친다.

### 보존 방식 선택

| 선택 | 남는 것과 후속 작업 |
|---|---|
| 잠시 쉬었다가 같은 서버 사용 | EC2 Stop으로 EBS를 유지. 저장 비용과 자동 시작 예약 확인 |
| 서버는 정리하고 AWS 복원용 사본 유지 | 필요한 EBS 스냅샷·AMI와 Neptune 수동 스냅샷을 생성·확인한 뒤 대상 자원 삭제. 사본 보관 비용은 유지 |
| 맥·GitHub 자료만 유지 | 복구 확인 후 대상 자원과 불필요한 AWS 사본 정리. 같은 서버 환경 복원은 직접 재구성 필요 |

맥의 파일 백업과 AWS 스냅샷은 보존 방식이 다르다. 새 스냅샷·AMI 생성과 보관에는 비용이 든다. 필요한 경우만 만들고 이름·리전·완료 상태를 기록한다.

## 2단계 · Neptune 처리

EC2와 Neptune은 별도 자원이다. **EC2를 멈춰도 Neptune은 계속 실행될 수 있다.**

### 잠시 중지

1. AWS 콘솔에서 사용할 계정과 서울 리전 `ap-northeast-2`를 확인한다.
2. Neptune → Databases에서 비공개 체크리스트의 클러스터를 선택한다.
3. Actions → Stop을 선택한다.
4. 상태가 `stopped`가 될 때까지 확인한다.

중지 중에도 저장소·수동 스냅샷·보존 중인 자동 백업 비용은 남는다. **Neptune은 중지 7일 뒤 자동 재시작한다.** 장기 종료 시에는 아래 삭제·보관 방식을 검토한다. [AWS 중지·시작 안내](https://docs.aws.amazon.com/neptune/latest/userguide/manage-console-stop-start.html)

### 장기 종료

1. AWS에서 복원할 사본이 필요하면 최종 수동 스냅샷을 생성하고 `available`인지 확인한다. 삭제 창에서 최종 스냅샷을 생성하도록 선택하는 방법도 있다.
2. 대상 인스턴스·클러스터와 남길 스냅샷을 다시 대조한다. 삭제 방지가 켜져 있다면 해당 클러스터의 설정을 확인한다.
3. 읽기 복제본이 있다면 먼저 처리하고 마지막 쓰기 인스턴스를 삭제한다. 삭제 확인 창의 최종 스냅샷 선택과 이름을 확인한다.
4. Databases 목록에서 대상 클러스터·인스턴스의 처리가 끝났는지 확인한다. Snapshots에서는 남기기로 한 수동 사본을 확인한다.

콘솔에서 마지막 인스턴스를 삭제하면 클러스터 저장소도 삭제된다. CLI/API 경로에서는 인스턴스만 없어지고 저장소가 남을 수 있어 별도 클러스터 삭제가 필요하다. 이 안내는 콘솔 경로를 기준으로 한다. [AWS 인스턴스 삭제 안내](https://docs.aws.amazon.com/neptune/latest/userguide/manage-console-instances-delete.html)

클러스터 삭제 시 자동 백업도 삭제된다. 수동 스냅샷은 남지만 보관 비용이 든다. 현재 파일 백업의 RDF 내보내기는 AWS 클러스터 스냅샷을 대체하는 복원 이미지가 아니다. [AWS 백업 안내](https://docs.aws.amazon.com/neptune/latest/userguide/backup-restore.html)

## 3단계 · EC2를 마지막에 처리

**이 단계가 끝나면 이 서버의 Paseo·SSH·Factory Lab에 접근할 수 없다.** 이후 절차는 AWS 콘솔과 맥에 저장한 문서로 진행한다.

### 다시 켤 서버

1. EC2 → Instances에서 대상 인스턴스와 연결 EBS 볼륨을 확인한다.
2. Instance state → Stop instance를 선택한다.
3. 상태가 `stopped`인지 확인한다.

EBS 데이터는 남고 저장 비용도 계속 발생한다. RAM과 인스턴스 스토어 데이터는 유지되지 않으며 자동 할당 공인 IPv4는 재시작 후 달라질 수 있다. 재개 시에는 `graph-lab` SSH 설정의 HostName도 확인한다. [AWS Stop 동작 안내](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/how-ec2-instance-stop-start-works.html)

### 다시 쓰지 않을 서버

1. 필요한 맥 백업과 AWS 사본의 복구 가능 여부를 확인한다. 서버 환경 사본이 필요하면 EC2 → Actions → Image and templates → Create image 또는 EBS 스냅샷을 검토한다. AMI 생성은 기본적으로 재부팅을 수반할 수 있으므로 작업이 끝난 뒤 수행한다. [AWS AMI 생성 안내](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/creating-an-ami-ebs.html)
2. Storage 탭에서 연결된 볼륨과 `Delete on termination` 설정을 확인한다. 남길 볼륨을 정하고 기록한다.
3. Instance state → Terminate (delete) instance를 선택한다.
4. `terminated` 상태를 확인한다. 이 인스턴스는 다시 시작할 수 없다.

Terminate는 복구할 수 없는 삭제이며 함께 삭제하도록 설정된 EBS 볼륨도 삭제된다. 보존한 EBS 볼륨·스냅샷은 별도로 관리한다. [AWS 인스턴스 종료 안내](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/terminating-instances.html)

## 4단계 · 잔여 자원과 청구 확인

자동으로 다시 만드는 작업부터 확인한다. EventBridge Rules·Scheduler·Lambda의 시작 예약과 Auto Scaling 연결 여부를 확인하고 연구 자원에 연결된 작업을 정리한다. 서버에서는 계정 전체 조회 권한이 제한돼 있었으므로 콘솔에서 계정·리전을 직접 확인해야 한다.

| 확인 위치 | 확인할 항목 |
|---|---|
| EC2 → Volumes / Snapshots | 남은 EBS 볼륨, 보존 기한이 지난 스냅샷 |
| EC2 → AMIs | 남길 AMI와 연결 스냅샷. AMI 등록 해제만으로 스냅샷이 모두 삭제되는 것은 아님 |
| Neptune → Databases / Snapshots | 실행 중이거나 다시 켜진 DB, 남긴 수동 스냅샷 |
| EC2 → Elastic IPs | 계속 사용하는 주소와 해제할 주소 |
| VPC | NAT Gateway·유료 VPC endpoint 등 실제 생성한 자원 |
| Load Balancers / S3 / CloudWatch | 로드밸런서·저장 자료·로그 보존 범위 |
| Marketplace·예약 약정 | 사용 중인 구독·Reserved Instances·Savings Plans의 남은 계약 |
| OpenRouter 등 외부 서비스 | 유료 실행 종료와 API 키의 유지·폐기 여부 |

다른 프로젝트가 사용하는 자원과 공유 IAM 역할·정책은 의존성을 확인한 뒤 처리한다. 새 환경에 필요한 키는 다시 발급하거나 로그인하고 옛 자격 증명을 그대로 덮어쓰지 않는다.

AWS Billing → Bills / Cost Explorer에서 서비스·리전별 사용 내역을 확인한다. 정리 당일 기록을 남기고 다음 날과 청구 반영 후 다시 확인한다. 저장 사본이나 약정을 유지하면 해당 비용은 남을 수 있다. [AWS 예상하지 못한 요금 점검](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/checklistforunwantedcharges.html), [AMI·스냅샷 정리](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/deregister-ami.html)

## Paseo 없이 자료 이어보기

| 할 일 | 서버 종료 후 접근 방법 |
|---|---|
| 논문·기술블로그 읽기 | [GitHub Pages](https://shinysong.github.io/shacl-graphrag/) 또는 공개 저장소의 `docs/` |
| 코드와 작성 규칙 확인 | 공개 저장소와 [논문 리뷰 프롬프트](https://github.com/shinysong/shacl-graphrag/blob/cursor/add-readme-gitignore/research/literature/paper-review-prompt.md) |
| 지난 대화 읽기 | 추출한 `recovery/conversations-paginated/`의 Markdown. 현재 대화 파일은 [비공개 색인](https://github.com/shinysong/shacl-graphrag-private-backup/blob/main/metadata/current-conversation.json)으로 찾기 |
| 연구 맥락 확인 | 홈 백업의 `shacl-graphrag/MEMORY.md`, `_workspace/handoff.md`, 비공개 저장소의 `HANDOFF.md` |
| 데모 다시 실행 | [단계별 실행 안내](demo-quickstart.md). Linux 검증 범위와 추가 의존성 확인 |
| 백업을 잃었을 때 | 비공개 GitHub의 암호화 조각과 별도 보관한 키로 핵심 자료 복구 |

GitHub Pages와 GitHub 저장소는 EC2 종료 후에도 열 수 있다. EC2에서 실행하던 공유 데모·터널·Paseo는 해당 서버가 다시 동작하거나 새 환경으로 이전해야 사용할 수 있다. 대화 Markdown은 읽기용 기록이며 새 AI 세션에 자동으로 대화가 나타나는 기능은 아니다.

새 작업 환경에서는 다음 메모를 붙여 시작할 수 있다. `{복구 폴더}`는 실제 경로로 바꾼다.

```text
공개 저장소를 열고 AGENTS.md를 읽어줘.
복구 폴더 {경로}에서 MEMORY.md와 _workspace/handoff.md를 읽고,
비공개 백업의 HANDOFF.md와 STATUS.json도 참고해 현재 상태를 정리해줘.
비밀 키와 인증 파일 내용은 출력하지 말아줘.
과거 예산·실행 예약을 새 실행 승인으로 간주하지 말고 현재 승인 범위를 확인해줘.
논문 리뷰는 research/literature/paper-review-prompt.md 기준을 따라줘.
```

## 최종 확인 기록

이 목록은 수행한 항목만 직접 체크한다. 기록에는 비밀 키를 넣지 않는다.

- [ ] 맥 백업 네 파일의 해시와 키를 확인했다.
- [ ] 실제 복호화·추출과 필요한 대화·자료를 확인했다.
- [ ] 중지 직전 마지막 변경분을 보관했다.
- [ ] 남길 AWS 스냅샷·AMI·볼륨의 이름과 보관 기한을 기록했다.
- [ ] Neptune 상태와 자동 재시작 가능성을 확인했다.
- [ ] EC2의 `stopped` 또는 `terminated` 상태를 확인했다.
- [ ] 자동 시작 예약과 다른 프로젝트의 의존성을 확인했다.
- [ ] 남은 유료 자원·약정과 청구 내역을 확인했다.
- [ ] 이 문서를 맥에 저장했고 GitHub 주소도 보관했다.

처리 일시·시간대: ________
남긴 자원과 보관 기한: ________
다음 청구 확인일: ________
