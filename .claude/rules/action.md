---
paths:
  - "action.yml"
  - "reviewbot/cli.py"
  - ".env.example"
  - "README.md"
---

# 액션과 실행 환경

사용법은 [`README.md`](../../README.md), 보안 전제는 [`docs/security.md`](../../docs/security.md)에 있다.

## 지킬 것

- 입력값과 경로는 `env`로 넘긴다. `run` 스크립트 안에 `${{ }}`를 쓰지 않는다.
- 서드파티 액션은 커밋 SHA로 고정하고 버전을 주석으로 단다.
- App 토큰 범위는 호출한 레포 하나로 유지한다.
- PR 코드를 checkout하는 단계를 넣지 않는다.
- 앱 레포 워크플로(README 예시와 실제 `pr-review.yml`)에서 아래 조건을 빼지 않는다. 이유는 [`docs/security.md`](../../docs/security.md), 각 조건의 역할은 [`docs/review-flow.md`](../../docs/review-flow.md#트리거)에 있다.
  - fork 제외: `github.event.pull_request.head.repo.full_name == github.repository`
  - 재리뷰 작성자 제한: `github.event.comment.user.login == 'JaesungLeee'`
  - recheck job: `github.event.workflow_run.event == 'pull_request'`, fork 제외 `github.event.workflow_run.head_repository.full_name == github.repository`, `anthropic-api-key`를 넘기지 않음
  - 워크플로 권한: `permissions: {}`
  - concurrency는 job 단위로 건다

## 함께 고칠 곳

| 바꾸는 것 | 함께 고칠 곳 |
|---|---|
| 액션 입력 | `action.yml` ↔ `README.md` 입력 표·워크플로 예시 |
| 환경 변수 | `cli.py` docstring ↔ `.env.example` ↔ `action.yml` env |
| 앱 레포 워크플로 예시 | `README.md` ↔ 앱 레포의 실제 `.github/workflows/pr-review.yml` (`gh api`로 확인) |

## 배포

- 앱 레포 `pr-review.yml`이 이 레포를 `@<커밋 SHA>`로 고정해 부른다. 이 레포 `main`에 머지해도 앱 레포에는 반영되지 않는다.
- 반영하려면 앱 레포에 SHA를 바꾸는 PR을 연다. `pull_request`는 PR head의 워크플로로 실행되므로, 그 PR 자체가 새 봇 버전으로 리뷰된다.
