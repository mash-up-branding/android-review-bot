---
paths:
  - "reviewbot/triage.py"
  - "prompts/severity.md"
---

# 허용 변경 유형과 심각도 기준

목록과 기준의 원본은 [`prompts/severity.md`](../../prompts/severity.md)다. 설계는 [`docs/review-flow.md`](../../docs/review-flow.md#최종-판단)에 있다.

- 허용 변경 유형을 바꾸면 `triage.py`(`classify`, `NO_LLM_TYPES`, `TYPE_LABELS`)와 `severity.md` 표를 함께 고친다.
- 유형은 **코드로 확인되는 것만** 둔다. Claude가 판단해야 하는 유형은 `docs/decisions.md`의 "다시 검토할 조건"을 만족한 뒤 추가하고, 그때 출력 스키마에 `change_type` 필드를 더한다.
- `NO_LLM_TYPES`에 넣은 유형은 Claude 없이 ③을 만족한 것으로 본다. 코드가 남은 참조를 놓칠 수 있는 유형(파일 삭제 등)은 넣지 않는다.
- `severity.md`는 시스템 프롬프트에 그대로 들어간다. 고치면 리뷰 결과와 캐시가 바로 바뀌므로, 문장을 다듬는 수준이어도 dry-run으로 결과를 확인한다.
