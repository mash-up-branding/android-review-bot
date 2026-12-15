---
paths:
  - "reviewbot/llm/**"
  - "prompts/prompt.md"
  - "reviewbot/config.py"
---

# Claude 호출

설계는 [`docs/llm.md`](../../docs/llm.md), 보안 전제는 [`docs/security.md`](../../docs/security.md)에 있다.

## 지킬 것

- 모델은 JSON(`summary`, `findings`)만 돌려준다. 인라인 여부, 마커, 최종 판단은 코드가 정한다. 이 판단을 프롬프트로 옮기지 않는다.
- 모델에게 쓰기 도구를 주지 않는다. 도구는 PR head 기준 읽기 전용이고, 경로는 `safe_repo_path`를 거친다.
- PR 코드는 GitHub API(contents, tree, tarball)로만 읽는다. tarball은 메모리에서 텍스트만 꺼내고 디스크에 풀거나 실행하지 않는다.
- PR 내용은 데이터 태그 안에만 넣는다. 새 태그를 추가하면 `as_data`의 태그 목록에도 넣는다.
- Rule(`.claude/rules`)은 PR **base** 브랜치에서 읽는다. head에서 읽으면 PR이 자기 리뷰 기준을 바꿀 수 있다.
- 캐시 경계(`cache_control`)는 공통 시스템 프롬프트 끝에 둔다. PR마다 달라지는 내용(경로별 Rule, diff)을 그 앞에 넣지 않는다.
- 도구나 Rule 읽기에 새 GitHub API 엔드포인트를 쓰면 App 권한을 확인한다. 방법은 [`review-output.md`](review-output.md)에 있다.
- 도구 실행 오류는 리뷰를 멈추지 않는다. `run_tool`이 잡아 `(메시지, True)`로 모델에 돌려준다.
- Claude API 파라미터(모델 ID, beta, effort, 출력 형식, fallback)를 바꿀 때는 기억에 의존하지 말고 최신 문서를 확인한다.

## 함께 고칠 곳

| 바꾸는 것 | 함께 고칠 곳 |
|---|---|
| 도구 추가·변경 | `tools.py`(`TOOLS`, `run_tool`) ↔ `prompts/prompt.md` "도구" ↔ `docs/llm.md` "도구" |
| 출력 필드 | `session.py`(`OUTPUT_SCHEMA`) ↔ `reviewbot/review.py`(`place_findings`) ↔ `prompts/prompt.md` "출력" ↔ `docs/llm.md` "출력" |
| 입력 태그 | `prompt.py`(`build_user_message`, `as_data`) ↔ `prompts/prompt.md` "입력" |
| API 에러 처리 | `errors.py` ↔ `docs/llm.md` "실패 처리" |
| 모델, effort, 턴, 한도 | `config.py` ↔ `docs/llm.md` 표 ↔ `docs/cost.md` |
| 단가 | `config.PRICE_*` ↔ `docs/cost.md` |
