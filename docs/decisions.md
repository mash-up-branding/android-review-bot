# 결정 사항

| 항목 | 결정 | 이유 |
|---|---|---|
| 방식 | 봇 코드 + Claude API, Actions에서 실행 | [overview.md](overview.md#방식-선택) |
| 봇 위치 | 별도 봇 레포, 앱 레포가 composite action으로 커밋 SHA 고정 호출 | [overview.md](overview.md#봇-레포-분리) |
| 트리거 | `pull_request` | public 레포에서 `pull_request_target`이 기본 정책으로 막힌다([security.md](security.md#pull_request를-쓰는-이유)) |
| CI 완료 후 판단 | `workflow_run`으로 ②만 다시 읽어 요약 03 줄과 체크를 갱신. Claude 호출 없음 | 리뷰가 CI보다 먼저 끝나 `본인 재확인`으로 남는 경우가 많다. push마다 리뷰하지 않는 원칙은 지키고 비용 없이 판단만 맞춘다 |
| 봇 이름 | 리뷰매숑이 | 재리뷰 트리거는 `@리뷰매숑이 review` |
| 체크·마커 이름 | `pr-review` | 앱 레포 워크플로 이름(`pr-review.yml`, PR Review)에 맞춘다 |
| 모델 | Opus 5.5, effort `high` | 2주 운영 후 Sonnet 5.5와 품질·비용을 비교해 정한다 |
| 도구 | 읽기 4종(`read_file`, `list_dir`, `find_files`, `search_code`) | diff 밖의 호출부·참조를 디렉터리를 하나씩 열지 않고 찾게 한다([llm.md](llm.md#도구)) |
| 허용 변경 유형 | 코드로 확인되는 유형만 | Claude 판단 유형은 오판 위험이 있어 운영 후 추가한다([review-flow.md](review-flow.md#최종-판단)) |
| write 권한 | 정리하지 않음 | 위험은 받아들이고 spend limit으로 피해를 묶는다([security.md](security.md)) |
| 리뷰 지침 공개 | 공개 (`prompts/prompt.md`를 공개 봇 레포에 둔다) | `.claude/rules`는 작성 AI도 읽어야 해서 어차피 공개된다. 지침만 숨겨서 얻는 이득이 작다. 지침이 공개돼 인젝션을 시도하기 쉬워져도 모델에 쓰기 권한이 없고 체크가 비필수라 피해가 작다 |

## 진행 상황

| 순서 | 범위 | 상태 |
|---|---|---|
| 봇 | 봇 코드, `prompt.md`, `severity.md`, composite action | 완료 (이 레포) |
| 앱 레포 연결 | `pr-review.yml` | 완료 |
| CI 완료 후 재판정 | 봇 `mode: recheck`([review-flow.md](review-flow.md#ci-완료-후-재판정)), 앱 레포 `pr-review.yml`의 `recheck` job | 봇 완료, 앱 레포 진행 중 |
| 기준 문서 | 앱 레포 `AGENTS.md`, `CLAUDE.md`, `docs/ai/` | 예정 |
| Rule 개선 | `rule-report` 스킬, 과거 리뷰 첫 수확으로 만든 초기 Rule | 예정 |
| 운영 | 2주 실측 후 모델·effort·한도 조정. `ai-feedback` 수집으로 운영하고, 필요하면 경로별 Rule을 늘린다 | 예정 |

## 아직 하지 않은 것

- **Claude 판단 허용 유형.** 실험 분기 정리처럼 Claude가 판단해야 하는 허용 변경 유형([review-flow.md](review-flow.md#최종-판단)).

## 범위 밖

- AI 승인(`APPROVE`)·변경 요청(`REQUEST_CHANGES`) 리뷰, ruleset의 승인 조건 변경. 세 조건은 최종 판단에만 쓴다.
- `pr-review`를 필수 체크로 등록. 오탐이나 API 장애가 생기면 admin 우회 없이는 풀 수 없다.
- fork PR 리뷰.

## 다시 검토할 조건

| 조건 | 검토할 것 |
|---|---|
| 다른 레포에도 봇을 쓰고 싶을 때 | 지금도 레포마다 `pr-review.yml`을 두고 액션을 부르면 된다. 레포가 많아지면 웹훅 서버 방식 |
| 리뷰 지침을 비공개로 해야 할 때 | `prompt.md`만 private 레포로 옮겨 App 토큰으로 읽기. 또는 웹훅 서버 방식 |
| 월 비용이 $30을 자주 넘을 때 | effort 낮추기, Sonnet 5.5로 변경, 크기 제한 조정 |
| 2주 운영 후 리뷰 판단이 안정적일 때 | Claude 판단 허용 유형(실험 분기 정리) 추가 |

## 참고

- [Claude API 가격](https://platform.claude.com/docs/en/about-claude/pricing)
- [Claude API rate limits / spend limits](https://platform.claude.com/docs/en/api/rate-limits)
- [GitHub Apps 권한](https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps)
- [actions/create-github-app-token](https://github.com/actions/create-github-app-token)
- [`pull_request_target` 보안 주의사항](https://securitylab.github.com/resources/github-actions-preventing-pwn-requests/)
