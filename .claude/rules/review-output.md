---
paths:
  - "reviewbot/review.py"
  - "reviewbot/recheck.py"
  - "reviewbot/output/**"
  - "reviewbot/github/**"
  - "reviewbot/config.py"
---

# 최종 판단과 게시

판단 조건과 게시 규칙은 [`docs/review-flow.md`](../../docs/review-flow.md)에 있다.

## 지킬 것

- 최종 판단(①②③)은 `review.decide`에서만 정한다. 리뷰(`Review.verdict`)와 recheck가 함께 쓴다. 모델 출력이 판단을 바꾸지 못한다.
- 인라인은 `INLINE_SEVERITIES`(Critical·High)이면서 diff의 추가·문맥 줄일 때만 단다. 리뷰 이벤트는 `COMMENT`만 쓴다. 승인·변경 요청은 하지 않는다.
- 인라인 게시가 실패해도 요약과 체크는 남긴다.
- 체크 이름 `pr-review`, 지적 마커 `<!-- pr-review severity=… rule=… run=… -->`, 요약 마커 `<!-- pr-review-summary … -->`는 형식을 바꾸지 않는다. 재리뷰 때 기존 요약을 찾는 데 쓰고, recheck가 요약 마커의 `sha`·`allowed`·`serious`·`skipped`를 읽고, Rule 개선 스킬이 수집할 때 읽는다. 바꿔야 하면 기존 마커도 함께 읽도록 하고 `docs/decisions.md`에 남긴다.
- 재리뷰 트리거 문구 `@리뷰매숑이 review`는 앱 레포 워크플로 조건과 요약 footer 두 곳에 있다.
- `render.py`에는 GitHub에 쓰는 코드를 넣지 않는다. 게시는 `publish.py`에서만 한다.
- 게시 경로(`publish`)는 dry-run으로 확인되지 않는다. 바꿨으면 그 사실을 결과 보고에 적는다.
- 새 GitHub API 엔드포인트를 쓰면 [`docs/setup.md`](../../docs/setup.md#github-app)의 App 권한 안에 있는지 확인한다. 권한 밖이면 App 설정 변경과 설치 org의 재승인이 필요하므로, 코드보다 먼저 사용자에게 알리고 권한 표도 함께 고친다. dry-run은 개인 `gh` 토큰으로 돌아서 권한 부족이 드러나지 않는다.

## 함께 고칠 곳

| 바꾸는 것 | 함께 고칠 곳 |
|---|---|
| 최종 판단 조건 | `review.py`(`decide`) ↔ `docs/review-flow.md` "최종 판단" |
| 요약 형식 | `output/render.py` ↔ `docs/review-flow.md` 예시. 03·② 줄 접두어(`VERDICT_PREFIX`, `CI_PREFIX`)를 바꾸면 이미 게시된 요약을 recheck가 못 찾는다 |
| 필수 체크 이름·판정 | `config.REQUIRED_CHECKS`, `github/checks.py` ↔ 앱 레포 ruleset 필수 체크 ↔ `docs/review-flow.md` "② 판정 세부" |
