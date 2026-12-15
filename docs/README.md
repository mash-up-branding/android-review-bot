# 리뷰매숑이 설계 문서

직접 만든 GitHub App **리뷰매숑이**가 GitHub Actions에서 Claude API로 PR을 리뷰한다. 심각한 문제만 인라인으로 남기고, 나머지는 요약 코멘트 하나에 모은다. 리뷰에서 반복된 지적은 Rule 문서로 쌓아, 코드를 작성하는 AI와 리뷰하는 AI가 같은 기준을 읽게 한다.

처음 기획(2026-12-14)을 현재 코드에 맞춰 고친 문서다. 사용법(앱 레포 워크플로 예시, 입력, 로컬 dry-run)은 [레포 README](../README.md)에 있다.

| 문서 | 내용 |
|---|---|
| [overview.md](overview.md) | 배경, 목표, 방식 선택 |
| [review-flow.md](review-flow.md) | 트리거, 실행 흐름, 최종 판단, 결과 게시 |
| [llm.md](llm.md) | Claude 호출: 프롬프트, 입력·출력, 도구, 실패 처리 |
| [criteria.md](criteria.md) | 리뷰 기준 문서 구조와 Rule 개선 흐름 |
| [setup.md](setup.md) | GitHub App, 시크릿·variable, Console 한도 |
| [security.md](security.md) | 보안 위험과 대응 |
| [cost.md](cost.md) | 예상 비용과 한도 |
| [decisions.md](decisions.md) | 결정 사항, 진행 상황, 범위 밖, 다시 검토할 조건 |

## 용어

| 용어 | 뜻 |
|---|---|
| 앱 레포 | 리뷰 대상 레포 [`mash-up-branding/mashup_Android`](https://github.com/mash-up-branding/mashup_Android) |
| 봇 레포 | 이 레포. 앱 레포 워크플로가 composite action으로 부른다 |
| 인라인 코멘트 | PR의 특정 코드 줄에 다는 코멘트 |
| 요약 코멘트 | PR당 하나만 두고 재리뷰 때 내용을 고치는 코멘트(sticky 코멘트) |
| 마커 | 코멘트 끝에 붙이는 HTML 주석. 화면에는 보이지 않고, 봇과 수집 스크립트가 읽는다 |
| slug | GitHub이 App 이름으로 만드는 영문 식별자. 봇 계정은 `<slug>[bot]`이다 |
| base / head | base는 PR이 머지될 브랜치(`develop`), head는 PR 브랜치 |
| spend limit | Claude Console에서 거는 월 사용 금액 상한. 넘으면 API 호출이 거부된다 |
| effort | Claude가 얼마나 깊게 생각할지 정하는 설정. 높을수록 비싸고 느리다 |
