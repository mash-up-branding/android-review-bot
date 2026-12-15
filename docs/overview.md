# 개요

## 배경

앱 레포는 이제 **1인 프로젝트**다.

- 리뷰를 기다릴 사람이 없다. 대신 **내 코드를 봐줄 사람도 없다.**
- 코드는 주로 AI로 작성한다. 작성하는 AI와 리뷰하는 AI가 **같은 기준**을 읽어야 일관성이 유지된다.
- 과거 팀(2022~2026, 9명)이 남긴 리뷰 코멘트 약 580개가 앱 레포에 있다. 일부에는 `P0`~`P3` 태그가 붙어 있다.

앱 레포 상태(기획 시점)

| 항목 | 상태 |
|---|---|
| `develop` ruleset | 승인 필요 0건, rebase 머지만 허용, 필수 체크는 `build`·`lint` |
| 공개 여부 | PUBLIC |
| AI용 문서 | `.claude/rules/`의 Git 관련 Rule뿐 |
| CI 감지 필터 | `*.md`, `**/*.py`, `.claude/**`만 바뀌면 build/lint를 건너뛰고 통과 처리한다([`detect-changes.yml`](https://github.com/mash-up-branding/mashup_Android/blob/develop/.github/workflows/detect-changes.yml)) |

앱 레포는 2026-12-15에 `mash-up-kr`에서 `mash-up-branding`으로 옮겼다.

## 목표

1. **노이즈 적은 리뷰:** 심각도 기준을 적용해, 혼자서도 따로 걸러낼 필요가 없는 리뷰를 받는다.
2. **같은 기준:** 코드 작성 AI와 리뷰 AI가 같은 Rule 문서를 읽는다.
3. **기준이 자라는 구조:** 리뷰에서 반복된 판단을 Rule 후보로 만들고, 사람이 고른 것만 반영한다.
4. **정해진 비용:** 사람이 따로 관리하지 않아도 리뷰 비용이 한도를 넘지 않는다.

| 단계 | 내용 | 설계 |
|---|---|---|
| 1단계: 리뷰 | 심각도 기준으로 리뷰하고, 세 조건으로 "머지 가능" 여부를 판단한다. 승인(`APPROVE`)은 하지 않는다. `develop`은 승인이 필요 없어서 승인으로 얻는 게 없다 | [review-flow.md](review-flow.md) |
| 2단계: 기준 문서 | 기준을 Rule·Guide·ADR 문서로 남기고, 작성 AI와 리뷰 AI가 함께 읽는다 | [criteria.md](criteria.md) |
| 3단계: 기준 개선 | 처음에는 과거 팀 리뷰를 한 번 수확하고, 이후에는 AI 리뷰에 대한 내 반응을 모아 Rule 후보를 만든다 | [criteria.md](criteria.md#rule-개선-스킬) |

## 방식 선택

**채택: 직접 만든 GitHub App이 GitHub Actions에서 Claude API를 호출하는 방식(B).** 모델은 리뷰 결과를 JSON으로만 돌려주고, 검증과 게시는 봇 코드가 한다.

| 방식 | 내용 | 결과 |
|---|---|---|
| A. `claude-code-action` + App 토큰 | Claude Code 에이전트가 GitHub 도구로 직접 코멘트를 단다. 구독 토큰을 쓸 수 있다 | 채택 안 함 |
| **B. 봇 코드 + Claude API** | 모델은 결과만 내고, 코드가 검증·게시한다. API 키 종량제 | **채택** |
| B'. B를 웹훅 서버로 운영 | 서버가 GitHub 이벤트를 받는다 | 채택 안 함 |

**B를 고른 이유**

- Critical·High만 인라인에 남기는 것과 숨은 마커를 항상 같은 형식으로 붙이는 것을 **코드가 강제**할 수 있다. A는 프롬프트로 부탁할 수만 있다. 마커가 하나라도 빠지면 3단계 수집이 깨진다.
- 모델에게 GitHub 쓰기 권한이 없다([security.md](security.md)).
- 로컬 Claude Code 구독 사용량과 리뷰 사용량이 섞이지 않는다.

**감수하는 것**

- API 비용이 든다([cost.md](cost.md)).
- 봇 코드를 직접 유지보수해야 한다.
- 모델은 봇이 준 읽기 도구로만 코드를 탐색한다. 경로 glob과 정규식 검색은 있지만 Claude Code만큼 자유롭지는 않다([llm.md](llm.md#도구)).

**웹훅 서버(B')를 쓰지 않는 이유**

- PR 이벤트와 코멘트 이벤트는 Actions 트리거가 이미 받는다.
- 코멘트 작성자 이름은 서버가 아니라 App에서 나온다. Actions에서 실행해도 봇 계정으로 달린다.
- 서버를 두면 호스팅, 웹훅 서명 검증, 키 보관, 장애 대응이 따로 생긴다. 공개 레포라 Actions 실행 시간은 무료다.
- 서버가 필요해지는 경우는 [decisions.md](decisions.md#다시-검토할-조건)에 정리했다.

## 봇 레포 분리

처음에는 봇 코드를 앱 레포의 `.github/review-bot/`에 두고 `develop` 브랜치 버전을 checkout해 실행하려 했다. 지금은 봇 코드를 이 레포로 옮기고, 앱 레포 워크플로가 composite action으로 부른다.

- 앱 레포 워크플로는 `uses: mash-up-branding/android-review-bot@<커밋 SHA>`로 봇을 부른다. 액션을 부르면 그 커밋의 봇 코드가 함께 내려오므로 봇 레포를 따로 checkout하지 않는다.
- 브랜치·태그가 아니라 커밋 SHA로 고정한다. 워크플로는 시크릿을 가진 채 돌기 때문에, 고정하지 않으면 봇 레포 변경이 앱 레포에 바로 들어간다. 봇을 올릴 때는 SHA를 바꾸는 PR을 앱 레포에 연다.
- 리뷰 전용 기준(`prompts/prompt.md`, `prompts/severity.md`)은 봇 레포에 두고, 앱 레포의 Rule(`.claude/rules/*.md`)은 PR base 브랜치에서 API로 읽는다.
