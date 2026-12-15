# 리뷰 흐름

## 동작 흐름

```mermaid
flowchart TD
    A["PR 열림 · ready_for_review<br/>또는 '@리뷰매숑이 review' 코멘트"] --> B["앱 레포 pr-review.yml 실행<br/>봇 액션(고정 SHA) 호출"]
    B --> C{"모델 호출 생략 유형?<br/>(문서만, 버전 업, 이름 변경)"}
    C -- 예 --> F
    C -- 아니오 --> D{"크기 제한 초과?"}
    D -- 예 --> S["'리뷰 생략' 요약"]
    D -- 아니오 --> E["Claude 호출<br/>결과를 JSON으로 받음"]
    E --> F["봇 코드가 검증 후 게시<br/>인라인 · 요약 · pr-review 체크"]
    R["CI(Android CI · Lint Check) 완료"] --> G["앱 레포 pr-review.yml recheck job<br/>봇 액션 mode: recheck"]
    G --> H{"이 커밋이 head인 열린 PR,<br/>같은 커밋 기준 요약이 있나?"}
    H -- 아니오 --> X["종료"]
    H -- 예 --> I["②만 다시 읽어<br/>요약 03 · ② 줄과 pr-review 체크 갱신<br/>(Claude 호출 없음)"]
```

## PR에 남는 것

| 위치 | 내용 |
|---|---|
| 인라인 코멘트 | Critical·High 문제만 |
| 요약 코멘트 (PR당 1개, 재리뷰 때 갱신) | 변경 내용, 심각도별 결과, 최종 판단 |
| `pr-review` 체크 | 최종 판단에 따라 `success` / `failure` / `neutral`. 필수 체크는 아니다 |

요약 코멘트 예시:

```markdown
## 리뷰매숑이 AI 리뷰

> ⚠️ API 키 만료 D-10(2026-12-25), 교체 필요

### 01 변경 내용
마이페이지 Fragment를 Compose로 전환한다.

### 02 심각도별 결과
Critical 0 · High 1 · Medium 1 · Low 0
- (High) `feature/mypage/.../ProfileScreen.kt:42` 인라인 코멘트 참고
- (Medium) `feature/mypage/.../ProfileViewModel.kt:18`
  ProfileViewModel이 화면 상태와 이벤트를 한 StateFlow로 섞어 쓴다 …
  <!-- pr-review severity=Medium rule=- run=123 -->

### 03 최종 판단: 수정 필요
- ① 허용 변경: 아니오 (기능 코드 변경)
- ② 자동 검사: 진행 중
- ③ 심각한 문제: Critical·High 1건

<sub>리뷰 기준 커밋 abc1234 · 재리뷰는 `@리뷰매숑이 review` 코멘트로 요청한다</sub>

<!-- pr-review-summary sha=… allowed=0 serious=1 skipped=0 run=123 -->
```

- 경고(`> ⚠️`)는 API 키 만료 임박처럼 리뷰와 별개로 알릴 것이 있을 때만 붙는다.
- 리뷰를 하지 못하면 "02"에 이유를 적고, "③"은 `확인 못 함`이 된다.

## 트리거

앱 레포의 [`.github/workflows/pr-review.yml`](https://github.com/mash-up-branding/mashup_Android/blob/develop/.github/workflows/pr-review.yml). 전체 예시는 [레포 README](../README.md#앱-레포에서-쓰기)에 있다.

| 이벤트 | 조건 | 하는 일 |
|---|---|---|
| `pull_request`: `opened`, `ready_for_review` | draft 아님, 같은 레포 브랜치(fork 제외), 작성자가 bot 아님 | 리뷰 |
| `issue_comment`: `created` | PR 코멘트, 작성자 `JaesungLeee`, 본문이 `@리뷰매숑이 review`로 시작 | 재리뷰 |
| `workflow_run`: `completed` (`Android CI`, `Lint Check`) | CI 실행 이벤트가 `pull_request`, 같은 레포 브랜치(fork 제외) | [재판정](#ci-완료-후-재판정) |

- `pull_request_target`이 아니라 `pull_request`를 쓴다. GitHub는 public 레포에서 `pull_request_target`을 기본 정책으로 막아 워크플로가 `startup_failure`로 끝난다([문서](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target#default-policy-for-pull_request_target)). 이 선택의 보안 영향은 [security.md](security.md)에 있다.
- **push마다 리뷰하지 않는다**(`synchronize` 미사용). 재리뷰는 코멘트로만 요청한다. 비용이 push 횟수에 비례하지 않게 하기 위해서다.
- 같은 PR에서는 한 번에 하나만 실행한다(`concurrency: pr-review-<PR번호>`, `cancel-in-progress: true`). 워크플로 단위로 걸면 조건에 안 맞는 PR 코멘트도 진행 중인 리뷰를 취소하므로 job 단위로 건다.
- 재판정 job은 같은 그룹을 쓰되 `cancel-in-progress: false`로 둔다. 진행 중인 리뷰를 취소하지 않고 끝나기를 기다린다. `workflow_run.pull_requests`가 비어 있을 때가 있어 그룹 키는 PR 번호가 없으면 head SHA로 대신한다.
- 워크플로 권한은 `permissions: {}`다. 쓰기는 모두 App 토큰으로 한다.
- `@리뷰매숑이 review`는 GitHub 멘션이 아니다. 워크플로 조건이 코멘트 본문 앞부분을 비교하는 방식이라 App 이름과 상관없다.

## 실행 흐름

`action.yml` → `review.py` → `reviewbot/pipeline.py` 순서로 실행한다.

1. App 설치 토큰을 발급한다(`actions/create-github-app-token`). 토큰 범위는 호출한 레포 하나다.
2. Python venv에 의존성을 설치한다. **PR 코드는 checkout하지도 실행하지도 않는다.** 봇은 GitHub API로만 읽는다.
3. GitHub API로 PR 정보, 변경 파일 목록, 파일별 diff(patch)를 읽는다.
4. ①을 판정하고 ② 필수 체크 상태를 읽는다. 모든 파일이 Claude 호출 생략 유형이면 8로 건너뛴다.
5. 크기를 확인한다.
   - 변경이 2,000줄 또는 파일 50개를 넘으면 Claude를 호출하지 않고 "범위가 커서 자동 리뷰 생략" 요약만 남긴다.
   - lock 파일, `build/`·`generated/` 아래 파일, 이미지·폰트, patch가 없는 파일(바이너리 등)은 줄 수 계산과 입력에서 뺀다.
6. API 키를 확인한다. 액션은 review 모드에서 키 입력이 비면 실패한다. 로컬 실행에서 키가 없거나, 만료일 variable 기준으로 만료됐으면 리뷰를 생략한다. 만료 14일 전부터는 요약에 경고를 남긴다.
7. Claude를 호출한다([llm.md](llm.md)).
8. ②를 한 번 더 읽고(리뷰 도중 CI가 끝났을 수 있다) 최종 판단을 정해 결과를 게시한다. `dry-run`이면 게시하지 않고 로그에만 출력한다.

## 최종 판단

요약의 "03 최종 판단"과 `pr-review` 체크 결과는 아래 세 조건으로 정한다. 판정은 모델이 아니라 **봇 코드**가 한다(`reviewbot/review.py`의 `decide`). 리뷰와 재판정이 같은 함수를 쓴다.

| 조건 | 확인 방법 |
|---|---|
| ① 미리 허용한 변경인가 | 모든 변경 파일이 허용 변경 유형 중 하나에 들어간다 |
| ② 자동 검사를 통과했나 | 필수 체크 `build`·`lint`가 통과했다 |
| ③ 심각한 문제가 없나 | Critical·High가 0건이다 |

| 최종 판단 | 조건 | `pr-review` 체크 |
|---|---|---|
| `머지 가능` | ①②③ 모두 만족 | `success` |
| `수정 필요` | ③ 불만족, 또는 ② 실패 | `failure` |
| `본인 재확인` | ②③은 문제없지만 ①이 아님, 또는 ②가 아직 진행 중, 또는 리뷰를 하지 못함 | `neutral` |

기능 개발 PR은 대부분 ①에 해당하지 않아 `본인 재확인`이 된다. 의도한 결과다. `머지 가능`은 사람이 굳이 다시 보지 않아도 되는 변경에만 붙인다.

**② 판정 세부** (`reviewbot/github/checks.py`)

- PR head 커밋의 check run에서 이름이 `build`·`lint`인 것을 찾는다. 같은 이름이 여럿이면 가장 최근 것을 본다.
- 결과가 `success`·`skipped`·`neutral`이면 통과다. CI 감지 필터로 건너뛴 경우도 통과로 본다.
- 체크가 아직 없거나 끝나지 않았으면 진행 중이다.
- 리뷰는 ②를 수집할 때와 게시 직전에 읽는다. 리뷰가 CI보다 먼저 끝나면 판단이 `본인 재확인`(진행 중)으로 남는데, CI가 끝나면 [재판정](#ci-완료-후-재판정)이 갱신한다.

**허용 변경 유형** (`reviewbot/triage.py`)

목록과 확인 방법은 [`prompts/severity.md`](../prompts/severity.md#허용-변경-유형)에 있다. 유형을 추가·변경하면 `triage.py`도 함께 고친다.

- 유형은 파일마다 판정한다. 모든 파일이 어느 한 유형에 들어가면 ①을 만족한다. 유형이 섞여도 된다.
- 처음에는 **코드로 확인되는 유형만** 쓴다. Claude가 판단하는 유형(예: 실험 분기 정리)은 오판 위험이 있어 운영해 본 뒤 추가한다. 추가할 때는 Claude 출력에 `change_type` 필드(해당 유형 또는 null, 판단 이유)를 더한다.
- Claude 호출을 생략하는 유형은 코드 확인만으로 ①을 판정하고, ③은 만족한 것으로 본다.

## 결과 게시

Claude 출력을 봇 코드가 검증한 뒤 게시한다(`reviewbot/review.py`, `reviewbot/output/`).

| 처리 | 내용 |
|---|---|
| 지적 검증 | 심각도가 4단계 중 하나가 아니거나 본문이 비면 버린다. 본문은 4,000자에서 자른다. 심각도 순으로 정렬한다 |
| 위치 검증 | `path`·`line`이 diff hunk의 추가·문맥 줄이 아니면 인라인 대신 요약에 넣는다 |
| 인라인 | Critical·High만 단다. PR review 1건으로 묶어 게시한다(`event: COMMENT`, 승인·변경 요청 없음). 게시가 실패하면 해당 지적을 요약으로 옮긴다 |
| 요약 | PR당 코멘트 1개를 만들고, 재리뷰 때는 같은 코멘트를 고친다. 봇 계정이 쓴 코멘트 중 요약 마커가 있는 것을 찾는다. 인라인으로 단 지적도 요약에 "인라인 코멘트 참고"로 한 줄 남긴다 |
| 지적 마커 | 인라인 코멘트와 요약의 지적마다 `<!-- pr-review severity=High rule=… run=… -->`를 코드가 붙인다. 3단계에서 내 반응과 연결할 때 쓴다 |
| 요약 마커 | 요약 끝에 `<!-- pr-review-summary sha=… allowed=… serious=… skipped=… run=… -->`를 붙인다. 재리뷰 때 기존 요약을 찾고, 재판정이 기준 커밋과 ①③ 값을 읽는다 |
| 체크 | `pr-review` check run을 head 커밋에 만든다. 제목은 최종 판단, 본문은 요약과 같다. 크기 초과·한도 초과·오류로 리뷰를 못 하면 `neutral`이다 |

`run`은 Actions 실행 ID(`GITHUB_RUN_ID`)이고, 로컬 실행이면 `local`이다.

## CI 완료 후 재판정

`reviewbot/recheck.py`. 앱 레포 `pr-review.yml`의 `recheck` job이 `Android CI`·`Lint Check` 완료(`workflow_run`)마다 액션을 `mode: recheck`, `head-sha: <CI가 돈 커밋>`으로 부른다. Claude를 호출하지 않으므로 API 키를 넘기지 않는다.

1. `commits/{sha}/pulls`에서 열린 PR 중 head가 그 커밋인 것을 찾는다. `workflow_run.pull_requests`는 PR 이벤트 실행에서도 비어 있을 때가 있어 쓰지 않는다. 없으면(`develop` push, 이미 새 커밋이 올라온 PR) 종료한다.
2. 봇 요약 코멘트를 찾는다. 없거나 요약 마커의 `sha`가 그 커밋이 아니면 종료한다. 그 커밋은 아직 리뷰하지 않았다.
3. 마커의 `allowed`·`serious`·`skipped`와 다시 읽은 ②로 최종 판단을 정한다.
4. 요약에서 `### 03 최종 판단: …` 줄과 `- ② 자동 검사: …` 줄만 바꾼다. ①③ 줄, 지적 목록, 마커는 그대로 둔다. 바뀐 것이 없으면 게시하지 않는다.
5. 요약 코멘트를 고치고 `pr-review` check run을 새로 만든다. `dry-run`이면 출력만 한다.

CI 두 개가 따로 끝나므로 재판정은 커밋마다 두 번 돈다. 먼저 끝난 쪽에서는 ②가 아직 진행 중일 수 있다.
