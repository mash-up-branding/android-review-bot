"""API 에러를 요약 코멘트 문장으로 바꾼다."""

from __future__ import annotations

import anthropic


def explain_api_error(error: anthropic.APIError) -> str:
    """API 에러를 요약 코멘트에 남길 문장으로 바꾼다."""
    if isinstance(error, anthropic.AuthenticationError):
        return "API 키 인증 실패(키 폐기 등 확인 필요)"
    if isinstance(error, anthropic.PaymentRequiredError):
        return "API 크레딧 부족으로 리뷰 생략"
    if isinstance(error, (anthropic.EnforcedSpendLimitReachedError, anthropic.ContractSpendLimitReachedError)):
        return "API 사용 한도 초과로 리뷰 생략"
    if isinstance(error, anthropic.BadRequestError):
        # workspace spend limit과 크레딧 부족은 400 invalid_request_error로 온다
        message = str(error).lower()
        if "spend limit" in message or "credit" in message:
            return "API 사용 한도·크레딧 부족으로 리뷰 생략"
        return f"API 요청 오류: {error.message}"
    if isinstance(error, anthropic.RateLimitError):
        return "API 요청 한도 초과. 잠시 뒤 재리뷰를 요청한다"
    if isinstance(error, anthropic.APIStatusError):
        return f"API 오류({error.status_code}). 잠시 뒤 재리뷰를 요청한다"
    return "API 연결 실패. 잠시 뒤 재리뷰를 요청한다"
