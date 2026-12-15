# 리뷰매숑이 (android-review-bot)

Claude API로 Android PR을 리뷰하는 GitHub Actions 봇이다. 모델은 결과를 JSON으로만 돌려주고, 검증·게시·최종 판단은 봇 코드가 한다. 설계는 [docs/](docs/README.md)에 있다.

| 파일 | 역할 |
|---|---|
| `action.yml` | 앱 레포 워크플로가 부르는 composite action. App 토큰 발급 → Python 설치 → `review.py` 실행 |
| `review.py` | 진입점. `reviewbot.cli.main`을 부른다 |
| `reviewbot/cli.py` | 인자·환경 변수 처리, 리뷰/재판정·dry-run/게시 분기 |
| `reviewbot/pipeline.py` | PR 수집 → 사전 판정 → LLM 호출 → 결과 정리 흐름 |
| `reviewbot/recheck.py` | CI 완료 후 ②만 다시 읽어 최종 판단과 체크 갱신(Claude 호출 없음) |
| `reviewbot/config.py` | 모델, 한도, 심각도 같은 튜닝 값 |
| `reviewbot/github/client.py` | GitHub API 클라이언트 |
| `reviewbot/github/pull_request.py` | PR·변경 파일 수집 |
| `reviewbot/github/checks.py` | ② 필수 체크(CI) 상태 |
| `reviewbot/triage.py` | ① 허용 변경 유형 판정 |
| `reviewbot/llm/prompt.py` | 시스템 프롬프트(프롬프트 문서 + Rule)와 사용자 메시지 조립 |
| `reviewbot/llm/tools.py` | 모델이 PR head를 읽는 도구(`read_file`, `list_dir`, `find_files`, `search_code`) |
| `reviewbot/llm/session.py` | LLM 호출 루프와 출력 스키마 |
| `reviewbot/llm/usage.py` | 토큰 사용량과 추정 비용 |
| `reviewbot/llm/errors.py` | API 에러를 요약 코멘트 문장으로 바꾸기 |
| `reviewbot/review.py` | 지적·리뷰 결과 모델과 최종 판단(`decide`) |
| `reviewbot/output/render.py` | 요약·인라인 코멘트 마크다운 렌더링 |
| `reviewbot/output/publish.py` | GitHub 게시와 dry-run 출력 |
| `prompts/prompt.md` | 시스템 프롬프트 |
| `prompts/severity.md` | 심각도 기준과 허용 변경 유형. 시스템 프롬프트에 함께 들어간다 |

리뷰 대상 레포의 `.claude/rules/*.md`도 PR base 브랜치 기준으로 읽어 시스템 프롬프트에 붙인다. frontmatter에 `paths`가 있는 Rule은 변경 파일 경로에 맞을 때만 붙인다.

## 앱 레포에서 쓰기

앱 레포 워크플로에서 이 레포를 composite action으로 부른다. 액션을 부르면 그 커밋의 봇 코드가 함께 내려오므로 봇 레포를 따로 checkout하지 않는다. 액션은 PR 코드를 checkout하거나 실행하지 않고 GitHub API로만 읽는다.

```yaml
name: PR Review

on:
  pull_request:
    types: [opened, ready_for_review]
  issue_comment:
    types: [created]
  workflow_run:
    workflows: [Android CI, Lint Check]
    types: [completed]

permissions: {}  # 쓰기는 모두 App 토큰으로 한다

jobs:
  review:
    # PR: draft·fork·봇 작성 PR 제외 / 코멘트: PR에 달린 재리뷰 요청만
    if: >-
      (github.event_name == 'pull_request'
        && !github.event.pull_request.draft
        && github.event.pull_request.head.repo.full_name == github.repository
        && github.event.pull_request.user.type != 'Bot')
      || (github.event_name == 'issue_comment'
        && github.event.issue.pull_request
        && github.event.comment.user.login == 'JaesungLeee'
        && startsWith(github.event.comment.body, '@리뷰매숑이 review'))

    # 워크플로우 단위로 걸면 조건에 안 맞는 PR 코멘트도 진행 중인 리뷰를 취소하므로 job 단위로 건다.
    concurrency:
      group: pr-review-${{ github.event.pull_request.number || github.event.issue.number }}
      cancel-in-progress: true

    runs-on: ubuntu-latest
    timeout-minutes: 20

    steps:
      - uses: mash-up-branding/android-review-bot@<커밋 SHA>  # main
        with:
          pr-number: ${{ github.event.pull_request.number || github.event.issue.number }}
          client-id: ${{ vars.REVIEW_BOT_CLIENT_ID }}
          private-key: ${{ secrets.REVIEW_BOT_PRIVATE_KEY }}
          anthropic-api-key: ${{ secrets.ANTHROPIC_API_KEY }}
          api-key-expires-at: ${{ vars.ANTHROPIC_API_KEY_EXPIRES_AT }}

  # CI가 끝나면 ②만 다시 읽어 최종 판단과 체크를 갱신한다. Claude를 호출하지 않으므로 API 키를 넘기지 않는다
  recheck:
    if: >-
      github.event_name == 'workflow_run'
      && github.event.workflow_run.event == 'pull_request'
      && github.event.workflow_run.head_repository.full_name == github.repository
    concurrency:
      group: pr-review-${{ github.event.workflow_run.pull_requests[0].number || github.event.workflow_run.head_sha }}
      cancel-in-progress: false
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: mash-up-branding/android-review-bot@<커밋 SHA>
        with:
          mode: recheck
          head-sha: ${{ github.event.workflow_run.head_sha }}
          client-id: ${{ vars.REVIEW_BOT_CLIENT_ID }}
          private-key: ${{ secrets.REVIEW_BOT_PRIVATE_KEY }}
```

`workflow_run`은 PR head가 아니라 기본 브랜치의 워크플로 파일로 실행된다. 그래서 `recheck` job은 `develop`에 머지된 뒤부터 돈다. 동작은 [review-flow.md](docs/review-flow.md#ci-완료-후-재판정)에 있다.

트리거는 `pull_request_target`이 아니라 `pull_request`를 쓴다. GitHub는 public 레포에서 `pull_request_target`을 기본 정책으로 막아 워크플로가 `startup_failure`로 끝난다([문서](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target#default-policy-for-pull_request_target)). `pull_request`는 fork PR에 시크릿을 주지 않지만, 위 조건이 같은 레포에서 연 PR만 통과시키므로 시크릿과 App 토큰을 그대로 쓴다.

봇은 브랜치나 태그가 아니라 `@<커밋 SHA>`로 고정한다. 워크플로는 시크릿을 가진 채 돌기 때문에, 고정하지 않으면 봇 레포 변경이 앱 레포에 바로 들어간다. 봇을 올릴 때는 SHA를 바꾸는 PR을 앱 레포에 연다.

| 입력 | 앱 레포 값 | 용도 |
|---|---|---|
| `mode` | `review`(기본) / `recheck` | `recheck`면 Claude 호출 없이 ②만 다시 읽어 최종 판단을 갱신한다 |
| `pr-number` | 이벤트의 PR 번호 | 리뷰할 PR. `review` 모드에서 필요하다 |
| `head-sha` | `workflow_run.head_sha` | CI가 돈 커밋. `recheck` 모드에서 필요하다 |
| `client-id` | Variable `REVIEW_BOT_CLIENT_ID` | App 설치 토큰 발급. 토큰 범위는 호출한 레포 하나다 |
| `private-key` | Secret `REVIEW_BOT_PRIVATE_KEY` | App 설치 토큰 발급 |
| `anthropic-api-key` | Secret `ANTHROPIC_API_KEY` | Claude API 호출. `review` 모드에서 필요하다 |
| `api-key-expires-at` | Variable `ANTHROPIC_API_KEY_EXPIRES_AT` | API 키 만료일(`YYYY-MM-DD`, 선택). 만료 14일 전부터 요약에 경고를 남긴다 |
| `dry-run` | `'true'` / `'false'`(기본) | `'true'`면 게시하지 않고 결과만 로그에 출력한다 |

API 키를 교체할 때는 `ANTHROPIC_API_KEY`와 `ANTHROPIC_API_KEY_EXPIRES_AT`을 **함께** 바꾼다.

## 로컬 dry-run

게시하지 않고 결과만 출력한다. Claude를 호출하는 PR이면 API 비용이 든다.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # ANTHROPIC_API_KEY, GITHUB_TOKEN(`gh auth token` 값)을 채운다
.venv/bin/python review.py --repo mash-up-branding/mashup_Android --pr <번호> --dry-run
.venv/bin/python review.py --repo mash-up-branding/mashup_Android --recheck-sha <커밋 SHA> --dry-run   # 재판정. Claude 호출 없음
```

`.env`는 git에 올리지 않는다. 셸에 같은 이름의 환경 변수가 있으면 그 값이 우선한다. GitHub Actions에서는 `.env` 없이 시크릿이 환경 변수로 들어온다.
