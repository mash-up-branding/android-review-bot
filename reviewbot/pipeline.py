"""리뷰 한 건의 흐름: PR 수집 → 사전 판정(①②) → LLM 호출 → 결과 정리(③)."""

from __future__ import annotations

import datetime as dt
import os

import anthropic

from .llm.errors import explain_api_error
from .llm.session import call_llm
from .llm.usage import Usage
from .config import KEY_EXPIRY_WARN_DAYS, KST, MAX_CHANGED_FILES, MAX_CHANGED_LINES
from .github.checks import ci_status
from .github.client import GitHub
from .github.pull_request import fetch_pull_request
from .review import Review, ReviewSkipped, place_findings
from .triage import NO_LLM_TYPES, TYPE_LABELS, classify


def key_expiry_notice(review: Review) -> None:
    """만료일 variable로 키 만료를 판정한다. 만료됐으면 ReviewSkipped."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise ReviewSkipped("ANTHROPIC_API_KEY 시크릿이 없어 리뷰 생략")
    raw = os.environ.get("ANTHROPIC_API_KEY_EXPIRES_AT", "").strip()
    if not raw:
        return
    try:
        expires = dt.date.fromisoformat(raw)
    except ValueError:
        review.notices.append(f"ANTHROPIC_API_KEY_EXPIRES_AT 형식이 잘못됐다: {raw}")
        return
    days = (expires - dt.datetime.now(KST).date()).days
    if days <= 0:
        raise ReviewSkipped(f"API 키 만료({raw})로 리뷰 생략. 키와 만료일 variable을 함께 교체한다")
    if days <= KEY_EXPIRY_WARN_DAYS:
        review.notices.append(f"API 키 만료 D-{days}({raw}), 교체 필요")


def review_pull_request(gh: GitHub, number: int, run_id: str) -> Review:
    pr = fetch_pull_request(gh, number)
    types = [classify(f) for f in pr.files]
    allowed = bool(types) and all(types)
    if allowed:
        reason = ", ".join(sorted({TYPE_LABELS[t] for t in types}))
    else:
        reason = "기능 코드 변경"
    review = Review(pr=pr, run_id=run_id, allowed=allowed, allowed_reason=reason)
    review.ci = ci_status(gh, pr.head_sha)

    if allowed and set(types) <= NO_LLM_TYPES:
        review.summary = f"{reason}. 자동 리뷰 대상이 아니다."
        return review

    files = [f for f in pr.files if not f.excluded_from_size]
    changed = sum(f.changed_lines for f in files)
    print(f"[collect] files={len(pr.files)} reviewed={len(files)} changed_lines={changed} ci={review.ci}")
    try:
        if len(files) > MAX_CHANGED_FILES or changed > MAX_CHANGED_LINES:
            raise ReviewSkipped(f"범위가 커서 자동 리뷰 생략(파일 {len(files)}개, {changed}줄)")
        key_expiry_notice(review)
        usage = Usage()
        try:
            result = call_llm(gh, pr, files, usage)
        except anthropic.APIError as e:
            print(f"[llm] {type(e).__name__}: {e}")
            raise ReviewSkipped(explain_api_error(e)) from e
        finally:
            print(f"[usage] {usage}")
        review.summary = str(result.get("summary", "")).strip()
        review.findings = place_findings(result.get("findings", []), pr.files)
    except ReviewSkipped as e:
        review.skipped = str(e)
    # 리뷰 도중 CI가 끝났을 수 있으니 게시 직전에 ②를 다시 읽는다
    review.ci = ci_status(gh, pr.head_sha)
    print(f"[collect] ci={review.ci} (게시 직전)")
    return review
