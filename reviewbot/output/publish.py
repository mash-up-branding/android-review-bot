"""렌더링한 결과를 GitHub에 게시하거나 dry-run으로 출력한다."""

from __future__ import annotations

from ..config import CHECK_NAME, SUMMARY_MARKER
from ..github.client import GitHub
from ..review import Review
from .render import inline_body, render_summary


def publish(gh: GitHub, review: Review) -> None:
    pr = review.pr
    inline = [f for f in review.findings if f.inline]
    if inline:
        try:
            gh.send("POST", f"pulls/{pr.number}/reviews", {
                "commit_id": pr.head_sha,
                "event": "COMMENT",
                "comments": [{"path": f.path, "line": f.line, "side": "RIGHT",
                              "body": inline_body(review, f)} for f in inline],
            })
        except RuntimeError as e:
            print(f"[publish] 인라인 게시 실패, 요약으로 옮긴다: {e}")
            for f in inline:
                f.inline = False

    body = render_summary(review)
    existing = next(
        (c for c in gh.get_all(f"issues/{pr.number}/comments")
         if c["user"]["type"] == "Bot" and SUMMARY_MARKER in (c.get("body") or "")),
        None,
    )
    if existing:
        gh.send("PATCH", f"issues/comments/{existing['id']}", {"body": body})
    else:
        gh.send("POST", f"issues/{pr.number}/comments", {"body": body})

    verdict, conclusion = review.verdict
    gh.send("POST", "check-runs", {
        "name": CHECK_NAME,
        "head_sha": pr.head_sha,
        "status": "completed",
        "conclusion": conclusion,
        "output": {"title": verdict, "summary": body},
    })
    print(f"[publish] 인라인 {sum(f.inline for f in review.findings)}건, 요약 갱신, {CHECK_NAME}={conclusion}")


def print_dry_run(review: Review) -> None:
    verdict, conclusion = review.verdict
    for f in review.findings:
        if f.inline:
            print(f"\n=== 인라인 {f.path}:{f.line} ===\n{inline_body(review, f)}")
    print(f"\n=== 요약 코멘트 ===\n{render_summary(review)}")
    print(f"\n=== {CHECK_NAME} 체크: {conclusion} ({verdict}) ===")
