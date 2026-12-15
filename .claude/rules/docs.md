---
paths:
  - "docs/**"
  - "README.md"
  - "CLAUDE.md"
  - ".claude/rules/**"
---

# 문서 작성

- **한 내용은 한 곳에만 쓴다.** 아래 원본에 이미 있는 내용이면 다른 문서에서는 링크만 건다. 같은 표나 설명을 복사하지 않는다.
- 코드에 있는 값(한도, 단가, 이름)을 docs에 옮겨 적었으면 그 값이 바뀔 때 함께 고친다. 옮겨 적지 않아도 되면 파일 링크로 둔다.

| 내용 | 원본 |
|---|---|
| 심각도 기준, 판정 원칙, 허용 변경 유형 | [`prompts/severity.md`](../../prompts/severity.md) |
| 모델에게 주는 지침(역할, 입력, 도구 사용법, 출력 형식) | [`prompts/prompt.md`](../../prompts/prompt.md) |
| 튜닝 값(모델, effort, 턴, 크기·도구 한도, 단가) | [`reviewbot/config.py`](../../reviewbot/config.py) |
| 앱 레포 워크플로 예시, 액션 입력, 로컬 dry-run | [`README.md`](../../README.md) |
| 트리거, 실행 흐름, 최종 판단, 게시 규칙 | [`docs/review-flow.md`](../../docs/review-flow.md) |
| Claude 호출, 도구, 실패 처리 | [`docs/llm.md`](../../docs/llm.md) |
| App 권한, 사전 준비 체크리스트 | [`docs/setup.md`](../../docs/setup.md) |
| 보안 위험과 대응 | [`docs/security.md`](../../docs/security.md) |
| 비용 추정, Console·코드·워크플로 한도 | [`docs/cost.md`](../../docs/cost.md) |
| 결정, 진행 상황, 미구현, 다시 검토할 조건 | [`docs/decisions.md`](../../docs/decisions.md) |
| 이 레포 유지보수 지침 | `CLAUDE.md`(항상 로드), `.claude/rules/*.md`(경로별 로드) |

- docs는 **현재 코드 기준**으로 쓴다.
- 처음 기획과 다른 결정을 하면 `docs/decisions.md`에 결정과 이유를 남긴다.
- 아직 없는 기능은 "예정" 또는 `docs/decisions.md`의 "아직 하지 않은 것"에 적는다. 구현된 것처럼 쓰지 않는다.
- 다른 레포 파일을 링크하기 전에 그 파일이 실제로 있는지 `gh api`로 확인한다.
- 문서는 한국어 평서문(`~다`)으로 쓴다.

## 지침 파일

- `CLAUDE.md`에는 모든 작업에 필요한 것만 둔다. 특정 파일을 고칠 때만 필요한 지침은 `.claude/rules/`에 `paths` frontmatter를 붙여 둔다.
- 규칙 파일끼리, 그리고 docs와 같은 내용을 반복하지 않는다. 설명과 이유는 docs에 두고 규칙 파일에서는 링크한다.
- 이 레포의 `.claude/rules/`는 이 레포 작업용이다. 봇이 리뷰할 때 읽는 Rule은 **앱 레포**의 `.claude/rules/`다.
