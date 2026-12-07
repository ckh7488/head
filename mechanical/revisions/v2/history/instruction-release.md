# 지시서: V2 최종 정리 — 저장소 반영, git, HTML, ATLAS, 부산물 목록 (2026-12-07)

## 0. 현재 상태 (작성자가 확인한 것)
- 저장소는 `github.com/ckh7488/head`입니다. 경로는 저장소 루트 기준입니다.
- V2 작업 브랜치 `codex/r5-v2`의 워크트리는 `build/r5-v2`입니다.
  - 아직 push한 적이 없습니다(upstream 없음).
  - 커밋하지 않은 변경이 있습니다. 수정 9개: spec 5개, v2/WORK.md, b25 neck-load-study, b27 BLOCKED/WORK. 추적하지 않는 파일 18개: v2 지시서·layout 등, spec/v2.md.
- `origin/main`과 갈라져 있습니다. main에만 5커밋(README를 ATLAS로 연결)이 있고, r5-v2에만 105커밋이 있습니다. 로컬 `main`은 origin보다 38커밋 뒤입니다.
- **최종 설계 결과는 전부 git 밖에 있습니다.** `/build/`는 .gitignore 대상입니다.
  - `build\r5-v2-motion\`: 최종 CAD, params, 시뮬, 뷰어, 출력판, 펌웨어 표
  - 최종 부품 목록 `build\r5-v2-motion\integration\stage7\parts.json`은 `r5-v2-int`, `r5-v2-temple-20261203` 같은 다른 build 폴더의 파일도 참조합니다.
- 저장소 첫 화면 README와 `web\index.html`은 아직 B25를 "현재"로 안내합니다.
- 다른 워크트리: b15-docs, b16-wiring, b18-publish, b26-assembly-review, b27-skull-cover. build\ 아래에 에이전트 작업 폴더가 수십 개 있습니다(b16-*, b17-*, b18-*, b26-*, r5-v2-* 등). 일부는 4 GB가 넘습니다.

## 1. 원칙
- **삭제는 하지 않습니다.** 지울 후보는 목록(CLEANUP.md)으로만 내고, 지우는 것은 주인이 합니다.
- **force push와 히스토리 재작성은 하지 않습니다.** 원격 브랜치 삭제는 main에 완전히 병합된 것만 하고, 나머지는 목록에만 적습니다.
- 파일 하나가 50 MB를 넘으면 커밋하지 않고 목록에 적습니다(GitHub 경고 기준).
- 커밋 메시지는 영어로, 지금까지 저장소 스타일(명령형 한 줄)을 따릅니다.

## 2. 담당 1 — 릴리스 반영 + git (한 에이전트, 순서대로)
### 2-1. 최종본을 저장소로 옮기기 (`build\r5-v2` 워크트리 안)
`mechanical\revisions\v2\release\` 아래에 아래 폴더를 만듭니다.
- `parts\`: `integration\stage7\parts.json`이 가리키는 **출력 부품** STL·STEP 전부(외피 relieved-v2, 뚜껑 B, 홈 TopDeck, 목 부품, 뼈대 A/B, 눈 v6, 턱 v7). 다른 build 폴더를 참조하는 파일도 여기로 복사합니다.
- `manifest.json`: 부품 이름, 새 상대 경로, 해시, 출력 여부(인쇄/구매/보유)
- `print\`: `base\print\final\`의 PLATES, ASSEMBLY, HARDWARE, TRIALS와 figures, 3MF. 3MF가 50 MB를 넘으면 목록에만 적습니다.
- `firmware\`: 6축 펌웨어 표, OpenRB 변경표, v2.patch(적용하지 않음)
- `design\`: 축별 `params.toml`(eyes v4/v6, jaw v7), 생성기(`gen_cad.py`, `gen_chassis.py`), 시뮬 모델 `scenes-v3\assembly.xml`과 장면 합격표, 공간 지도 설명 json(npz는 50 MB를 넘으면 제외)
- `review\`: FINAL-3.md(경로를 새 상대 경로로 고침), 전시 시점 그림 6장, scenes-v3 mp4 6개
- `viewer.html`: 최종 3D 뷰어(약 32 MB)
- 각 md 안의 링크는 **새 상대 경로로 고쳐서** 깨진 링크가 0개가 되게 합니다. 작업 PC의 절대 경로는 상대 경로로 고칩니다.

### 2-2. 문서 최신화
- `mechanical\revisions\v2\WORK.md`와 `spec\v2.md`의 상태 줄을 "설계 완료, 시험 출력 1차 대기"로 맞춥니다.
- 지시서 파일들(instruction-*.md, conditions-proposal.md)은 `mechanical\revisions\v2\history\`로 옮깁니다. `instruction-motion-sim.md`은 폐기본이라고 표시돼 있는 그대로 둡니다.
- 저장소 `README.md`의 첫 화면을 **V2 기준**으로 바꿉니다.
  - 대표 그림은 전시 시점 정면입니다.
  - 순서는 출력 → 조립 → 펌웨어 → 벤치 시험입니다. 각 단계는 release 안의 문서로 링크합니다.
  - B25는 "이전 판" 항목으로 내립니다.
  - origin/main의 "ATLAS로 연결" 문구는 유지합니다.
- `web\`
  - `web\v2\index.html`을 추가합니다. 내용은 V2 요약, 3D 뷰어 링크(release/viewer.html), 장면 영상, 출력·조립 링크입니다.
  - `web\index.html`의 첫 화면을 V2로 바꾸고 B25, B26 페이지는 "이전 판"으로 링크합니다.
  - `node web\verify_assets.mjs`가 있으면 돌려서 링크와 자산을 확인합니다.
- 저장소 안의 HTML은 전부 링크 검사를 합니다. 깨진 링크 0개가 기준입니다. 고칠 수 없는 이전 판 링크는 목록에 적습니다.

### 2-3. git
1. `build\r5-v2`에서 변경을 의미 단위로 3~5개 커밋합니다. 예: spec 정리, V2 지시서와 이력, release 반영, README/web.
2. `git fetch` 후 `origin/main`을 `codex/r5-v2`에 **merge**합니다(rebase 금지). README가 충돌하면 V2 첫 화면 쪽을 기준으로 하고, ATLAS 문구를 살립니다.
3. `codex/r5-v2`를 push하고, main으로 가는 PR을 `gh`로 엽니다. 제목은 "R5 V2: motion-first internal redesign, final CAD and print release"이고, 본문에는 release 문서 링크와 시험 출력 1차 항목을 적습니다.
4. **PR은 열기만 하고 병합하지 않습니다.** 주인이 GitHub에서 보고 병합합니다. 병합 뒤 정리할 브랜치는 CLEANUP.md에 적습니다.
5. 로컬 `main`이 origin/main을 따라가도록 fast-forward합니다(로컬 변경이 없을 때만).
6. `git worktree prune`을 dry-run(`-n`)으로 결과만 목록에 적습니다.

### 2-4. CLEANUP.md (`CLEANUP.md`, 커밋하지 않음)
표 하나로 만들고, 열은 경로, 크기, 종류, 근거, 판정입니다.
- **지워도 됨:** release로 옮긴 뒤 아무 데서도 참조하지 않는 build 작업 폴더, 로그, venv, node_modules, `.work`, 중간 버전(v1~v5 등), `build\v2-layout\scoped\html-review\node_modules`
  - 근거로 "release/manifest.json 참조 0"을 확인합니다.
- **확인 필요:** 커밋 안 된 변경이 있는 워크트리, push 안 된 브랜치, 50 MB 넘어서 저장소에 못 넣은 파일
- **지우면 안 됨:** 현재 워크트리 `build\r5-v2`, 보유 부품 데이터시트(innomaker pdf/txt)는 release 또는 electronics로 옮긴 뒤에 판단합니다.
- 맨 아래에 주인이 그대로 붙여 넣을 수 있는 PowerShell 삭제 명령을 둡니다. `Remove-Item -Recurse` 한 줄씩, "지워도 됨" 항목만 넣고, 기본은 주석 처리합니다.
- 브랜치 정리 명령(병합 후 실행)도 같은 방식으로 적습니다.

끝나면 `build\r5-v2\RELEASE-DONE`을 씁니다(PR URL 포함).

## 3. 담당 2 — ATLAS 갱신 (병렬, 2-1이 끝난 뒤)
- ATLAS는 `github.com/ckh7488/showcase`이고 GitHub Pages(ckh7488.github.io/showcase)입니다. 보고서는 `reports\` 아래에 있습니다.
- `build\r5-v2\RELEASE-DONE`이 생길 때까지 2분마다 확인합니다(최대 3시간). 생기면 시작합니다.
- showcase 저장소를 clone(또는 기존 clone을 pull)하고, R5 해골 헤드 보고서를 찾습니다.
  - 있으면 V2로 갱신하고, 없으면 `reports\r5-skull-head-v2\`를 새로 만듭니다.
- 보고서 내용은 아래 순서입니다(고등학생도 읽히게, 짧게, 그림 위주).
  1. 무엇을 만드나: 지나가는 사람을 눈으로 따라보고, 깜빡이고, 목을 돌리고, 턱을 딱딱거리는 1.3배 해골
  2. 왜 V2를 다시 짰나: 1.3배로 키운 빈 해골에 맞춰 안쪽 기구를 "움직임 먼저" 새로 설계
  3. 과정: 공간 지도 → 구조 후보 → MuJoCo 치수 탐색 → 장면 시뮬 6개 → CAD 자동 생성 → 통합 검사. 각 단계 그림 1장씩
  4. 결과: 전시 시점 6장, 장면 영상, 3D 뷰어
  5. 남은 것: 시험 출력 1차(턱 처짐, 뼈대 결합, 눈 받침 반입)
- 3D 뷰어 32 MB는 showcase에 직접 넣거나 head 저장소 release 파일로 링크합니다. Pages에서 실제로 열리는 쪽을 고릅니다.
- showcase의 목록 페이지(index)에 보고서 카드를 추가하거나 갱신합니다.
- 페이지를 로컬 서버로 열어 깨진 링크 0개와 뷰어 로딩을 확인한 뒤 commit, push합니다. showcase는 지금까지 main에 바로 push해 왔다면 그대로 하고, 아니면 PR을 엽니다.
- 끝나면 `build\r5-v2\ATLAS-DONE`을 씁니다(페이지 URL 포함).
