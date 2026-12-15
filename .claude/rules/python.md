---
paths:
  - "**/*.py"
  - "requirements.txt"
---

# Python 코드

- 주변 코드에 맞춘다. 모듈 docstring 한 줄, `from __future__ import annotations`, dataclass를 쓴다.
- 주석, docstring, 로그, 사용자에게 보이는 문장은 한국어로 쓴다. 로그는 `[collect]`, `[llm]`, `[tool]`, `[usage]`, `[publish]`처럼 단계 태그를 앞에 붙인다.
- 튜닝 값은 모듈에 흩지 않고 `reviewbot/config.py`에 둔다.
- 의존성은 `requirements.txt`에 `==`로 고정한다. 액션은 Python 3.15로 실행한다.

## 실패 처리

- 리뷰를 못 하는 경우는 `ReviewSkipped`를 던진다. 메시지가 요약 코멘트에 그대로 들어가므로 사용자가 읽을 한국어 문장으로 쓴다.
- 리뷰 단계(크기 확인, 키 확인, LLM 호출)의 실패는 `ReviewSkipped`로 바꿔 요약 코멘트와 `neutral` 체크를 남긴다. 새 실패 경로도 같은 방식을 쓴다.
- PR 수집과 게시 단계의 GitHub API 오류는 지금 잡지 않으므로 워크플로가 실패로 끝난다.
