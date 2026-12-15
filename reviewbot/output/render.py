"""리뷰 결과를 코멘트 마크다운으로 만든다. GitHub에 쓰지 않는 순수 함수만 둔다."""

from __future__ import annotations

from ..config import SEVERITIES, SUMMARY_MARKER
from ..review import Finding, Review

# recheck가 이 접두어로 요약의 03·② 줄을 찾아 바꾼다
VERDICT_PREFIX = "### 03 최종 판단: "
CI_PREFIX = "- ② 자동 검사: "
CI_TEXT = {"pass": "통과", "fail": "실패", "pending": "진행 중"}


def marker(**values) -> str:
    return "<!-- pr-review " + " ".join(f"{k}={v}" for k, v in values.items()) + " -->"


def inline_body(review: Review, finding: Finding) -> str:
    rule = f"\n\n근거: `{finding.rule}`" if finding.rule else ""
    return (f"**{finding.severity}** {finding.body}{rule}\n\n"
            + marker(severity=finding.severity, rule=finding.rule or "-", run=review.run_id))


def render_summary(review: Review) -> str:
    verdict, _ = review.verdict
    counts = " · ".join(f"{s} {sum(f.severity == s for f in review.findings)}" for s in SEVERITIES)

    out = ["## 리뷰매숑이 AI 리뷰", ""]
    out += [f"> ⚠️ {n}" for n in review.notices] + ([""] if review.notices else [])
    out += ["### 01 변경 내용", review.summary or "-", "", "### 02 심각도별 결과"]
    if review.skipped:
        out.append(f"자동 리뷰를 하지 못했다: {review.skipped}")
    else:
        out.append(counts)
        for f in review.findings:
            where = f"`{f.path}:{f.line}`" if f.line else f"`{f.path}`"
            if f.inline:
                out.append(f"- ({f.severity}) {where} 인라인 코멘트 참고")
                continue
            rule = f" (근거: `{f.rule}`)" if f.rule else ""
            body = f.body.replace("\n", "\n  ")
            out.append(f"- ({f.severity}) {where}{rule}\n  {body}\n  "
                       + marker(severity=f.severity, rule=f.rule or "-", run=review.run_id))
    serious = "확인 못 함" if review.skipped else (f"Critical·High {review.serious}건" if review.serious else "없음")
    out += [
        "",
        f"{VERDICT_PREFIX}{verdict}",
        f"- ① 허용 변경: {'예' if review.allowed else '아니오'} ({review.allowed_reason})",
        f"{CI_PREFIX}{CI_TEXT[review.ci]}",
        f"- ③ 심각한 문제: {serious}",
        "",
        f"<sub>리뷰 기준 커밋 {review.pr.head_sha[:7]} · 재리뷰는 `@리뷰매숑이 review` 코멘트로 요청한다</sub>",
        "",
        # 재리뷰 때 publish가 기존 요약 코멘트를 찾는 마커. recheck는 sha와 ①③ 판정 값을 읽는다
        f"{SUMMARY_MARKER} sha={review.pr.head_sha} allowed={int(review.allowed)} "
        f"serious={review.serious} skipped={int(bool(review.skipped))} run={review.run_id} -->",
    ]
    return "\n".join(out)
