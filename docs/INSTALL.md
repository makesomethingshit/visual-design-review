# Codex 전역 설치·업데이트·검증

이 문서는 저장소의 스킬 폴더 셋(`visual-design-planning/`, `visual-design-drafting/`, `visual-design-review/`)을 **현재 Codex 실행 환경**의 전역 스킬 디렉터리에 안전하게 설치하는 절차다. 저장소 루트에서 명령을 실행한다. 네트워크 전송, 패키지 설치, 사용자 디자인 수정, 다른 전역 스킬과 AGENTS.md 또는 Codex 설정 변경은 수행하지 않는다.

## 환경과 대상 경로

| 실행 환경 | 실행 스크립트 | 기본 설치 위치 |
| --- | --- | --- |
| Windows 네이티브 PowerShell 5.1+ | scripts/install-windows.ps1 | $HOME\\.codex\\skills\\{visual-design-planning, visual-design-drafting, visual-design-review} |
| WSL / Linux Bash | scripts/install-linux.sh | $HOME/.codex/skills/{visual-design-planning, visual-design-drafting, visual-design-review} |
| macOS Bash (기본 /bin/bash 포함) | scripts/install-linux.sh | $HOME/.codex/skills/{visual-design-planning, visual-design-drafting, visual-design-review} |

- 두 스크립트는 세 스킬을 모두 같은 실행에서 설치·검사·제거한다. 스킬마다 활성 경로와 백업 경로(`$CODEX_HOME/skill-backups/<스킬 이름>`)가 따로 있다.
- CODEX_HOME이 설정된 경우 **현재 환경의 절대 경로**를 우선 사용한다. Windows 경로를 WSL에 직접 넘기거나 그 반대로 사용하지 않는다. Windows와 WSL의 설치는 별개이며 **요청하지 않은 환경에는 설치하지 않는다**.
- 설치 원본은 각 스킬 디렉터리의 패키지 부분(`SKILL.md`·`references/`·`scripts/`·`assets/`)이다. 테스트와 평가 기록(`tests/`)은 설치하지 않는다. 플러그인 배포와 같은 패키지다([CODEX-PLUGIN.md](CODEX-PLUGIN.md)). 이름·상대 reference 경로·스킬 내용은 그대로 유지한다.
- 설치 스크립트는 대상 스킬 폴더 외 다른 스킬, 프로젝트의 .agents/skills, AGENTS.md, Codex 설정을 수정하지 않는다.
- PowerShell 실행 정책은 바꾸지 않는다. 시스템 정책이 실행을 막으면 관리자 정책을 우회하지 않는다.
- 저장소를 설치 대상 경로($CODEX_HOME/skills/<스킬 이름>)에 두지 않는다. 그 경로에 저장소가 있으면 설치기가 저장소 루트를 백업으로 옮기고 스킬 폴더로 교체한다.
- CODEX_HOME은 세 원본 디렉터리 어느 것 안에도 둘 수 없다.
- Windows에서는 CODEX_HOME 자체나 상위 디렉터리가 정션·심볼릭 링크 등 reparse point이면 모든 작업을 거부한다. 원본 내부로 우회 설치하거나 다른 트리를 이동하지 않도록, 링크를 거치지 않는 실제 경로를 지정한다.

## Windows PowerShell

~~~powershell
# 저장소 루트에서 예상 동작만 확인
.\\scripts\\install-windows.ps1 -Action install -DryRun
# 설치 또는 갱신
.\\scripts\\install-windows.ps1 -Action install
# 파일 목록, SHA-256, 기본 frontmatter와 relative references 대조
.\\scripts\\install-windows.ps1 -Action check
# 활성 스킬 제거 전 점검 / 실제 제거 (백업 보존)
.\\scripts\\install-windows.ps1 -Action remove -DryRun
.\\scripts\\install-windows.ps1 -Action remove
~~~

CODEX_HOME 경로를 직접 지정하려면 현재 PowerShell 프로세스에서 설정한다.

~~~powershell
$env:CODEX_HOME = 'D:\\CodexHome'
.\\scripts\\install-windows.ps1 -Action install -DryRun
~~~

## macOS / WSL / Linux Bash

~~~bash
bash scripts/install-linux.sh install --dry-run
bash scripts/install-linux.sh install
bash scripts/install-linux.sh check
bash scripts/install-linux.sh remove --dry-run
bash scripts/install-linux.sh remove
~~~

CODEX_HOME 변경 예:

~~~bash
CODEX_HOME="$HOME/codex-custom" bash scripts/install-linux.sh install --dry-run
~~~

스크립트 이름은 기존 명령과의 호환성을 위해 유지하며 macOS에서도 같은 명령을 사용한다. SHA-256은 `sha256sum`이 있으면 사용하고, 없으면 `shasum -a 256`을 사용한다. 설치기는 GitHub의 최신 버전을 자동으로 내려받지 않는다. 업데이트하려면 저장소 원본을 갱신한 뒤 install 명령을 다시 실행한다.

## 안전성·복구·버전 확인

1. **dry-run:** 대상 파일을 읽기만 하며 디렉터리도 새로 만들지 않는다. 세 스킬 모두를 검사한 뒤에야 설치를 시작한다.
2. **새 설치:** 스킬마다 패키지를 대상과 같은 파일시스템의 임시 스테이징 디렉터리에 복사한 뒤 파일·참조를 검증하고 활성 위치로 이동한다.
3. **같은 버전·같은 내용:** 재실행해도 파일을 수정하거나 새 백업을 만들지 않는다. 버전 문자열만이 아니라 실제 파일 목록과 SHA-256을 비교하며, 설치본에 패키지 밖 파일(테스트·평가 기록)이 남아 있으면 동기화된 것으로 보지 않고 교체한다.
4. **내용이 달라진 설치:** 기존 폴더 전체를 스킬 검색 루트 밖의 `$CODEX_HOME/skill-backups/<스킬 이름>/(UTC 시간).(프로세스 ID).(난수)`에 보존하고 검증된 새 설치본으로 교체한다. 활성화 실패 시 기존 백업 복원을 시도한다.
5. **제거:** 파일을 삭제하지 않고 각 스킬의 활성 폴더를 그 스킬의 백업 위치로 이동한다. 원본 패키지가 없거나 손상되어도 설치 대상과 백업 경로만으로 실행할 수 있다. 백업 파일은 사용자가 직접 검토 후 정리할 수 있다.
6. **수동 복구:** Codex 종료 후 기존 활성 폴더를 확인하고, 선택한 백업 폴더를 `$CODEX_HOME/skills/<스킬 이름>`로 이동한다. 여러 설치 프로세스를 동시에 실행하지 않는다.
7. **버전:** 각 활성 SKILL.md의 metadata.version을 확인하며, check 실행 결과가 동기화 성공인지 따로 판단한다.

링크된 설치 대상은 교체하지 않는다. 파일 검사는 첫 frontmatter 블록의 필드와 상대 링크, 스킬 이름 일치, 파일 내용을 확인하지만 완전한 YAML 스키마 검증이나 모델 동작 증명은 아니다.

## 파일 시스템 스모크 테스트

테스트는 실제 전역 CODEX_HOME을 건드리지 않고 자체 임시 디렉터리에서 수행한다.

~~~bash
bash tests/smoke-install-linux.sh
~~~

macOS에서는 기본 Bash와 네이티브 명령, shasum 대체 경로, 한글·공백 경로 및 활성화 실패 시 복원도 확인한다.

~~~bash
/bin/bash tests/smoke-install-macos.sh
~~~

macOS 실제 파일 시스템·스킬 검색 검증의 범위와 한계는 [검증 기록](validation/install-macos-2026-10-19.md)을 참조한다.

~~~powershell
.\\tests\\smoke-install-windows.ps1
~~~

각 테스트는 세 스킬의 신규 설치·dry-run 무변경·내용 대조·멱등성·사용자 변경본 백업·제거와 백업 보존을 확인한다. Linux 테스트는 상대 CODEX_HOME 거부, 스킬 하나의 frontmatter 변조 거부, 대상 심볼릭 링크 거부도 검사한다. 특정 환경에서 실행하지 못한 테스트를 성공으로 기록하지 않는다.

기존 Windows 체크아웃에서 CRLF in Linux input으로 Windows 스모크 테스트가 실패하면 새로 클론하거나 .gitattributes가 적용된 상태로 해당 파일을 다시 체크아웃한다. Linux 설치는 CRLF SKILL.md도 읽도록 정규화하지만, 테스트는 LF 입력을 계속 확인한다.

## 새 Codex 세션에서 라우팅 확인

정적 설치 검증과 실제 스킬 선택은 별도다. 새 Codex 세션을 열어 아래 입력을 각각 실행하고 **SKILL.md와 필요한 references를 실제로 읽은 도구 기록**과 최종 답변을 확인한다.

| 구분 | 예시 입력 | 기대 |
| --- | --- | --- |
| 레벨 1 명시 호출 | $visual-design-planning 전시 포스터 방향을 정할 근거를 제공한 관객 기록에서 정리해줘. | 레벨 1 워크플로를 열고 기대 출력 확인 |
| 레벨 1 자연어 호출 | 다음 호 잡지를 기획 중이야. 기존 독자 조사로 우선 살필 문제를 정리해줘. | 제공 기록에 맞는 방법 선정과 근거 추적 |
| 레벨 2 명시 호출 | $visual-design-drafting 레벨 1 인계로 A/B 시안을 만들어줘. | 레벨 2 워크플로, 인계 자산 로드와 `10-intake.md` 판정 확인 |
| 레벨 2 자연어 호출 | 정리된 근거로 포스터 시안 두 방향을 비교할 수 있게 만들어줘. | 조형 번역과 `30-evidence-map.md`의 시안별 근거 ID 연결 |
| 레벨 3 명시 호출 | $visual-design-review 이 포스터의 구성과 타이포그래피를 리뷰해줘. | 비평 절차와 필요한 references 열람 |
| 제외: 일반 코드 | 파이썬 함수의 예외 처리를 리뷰해줘. | 스킬 미적용 |
| 제외: CSS | CSS grid의 gap 동작만 확인해줘. | 스킬 미적용 |
| 제외: 웹 UI | 웹 버튼의 접근 가능한 이름만 감사해줘. | 스킬 미적용 |

선택 선언이나 답변에 스킬 이름이 나온 사실만으로 합격으로 보지 않는다. 미실행·차단·실패는 그대로 기록하고, 기존 평가 원문을 덮어쓰지 않는다. 자세한 이전 평가 기록은 [evaluation/README.md](../visual-design-review/tests/evaluation/README.md) 및 [리뷰 v1.0.1 검증 기록](validation/review-v1.0.1-2026-10-18.md)를 참조한다.

Linked `skills`, `skill-backups`, and each `skill-backups/<skill>` directory are refused for every action, including remove, to keep moves from affecting another tree.
