"""리뷰 결과 모델과 최종 판단(③)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import INLINE_SEVERITIES, MAX_FINDING_BODY_CHARS, SEVERITIES
from .github.pull_request import ChangedFile, PullRequest


class ReviewSkipped(Exception):
    """리뷰를 하지 못한 경우. 메시지가 요약 코멘트에 그대로 들어간다."""


@dataclass
class Finding:
    severity: str
    path: str
    line: int
    body: str
    rule: str | None
    inline: bool = False


@dataclass
class Review:
    pr: PullRequest
    run_id: str
    allowed: bool
    allowed_reason: str
    ci: str = "pending"
    summary: str = ""
    findings: list[Finding] = field(default_factory=list)
    skipped: str | None = None
    notices: list[str] = field(default_factory=list)

    @property
    def serious(self) -> int:
        return sum(f.severity in INLINE_SEVERITIES for f in self.findings)

    @property
    def verdict(self) -> tuple[str, str]:
        return decide(self.allowed, self.serious, self.ci, bool(self.skipped))


def decide(allowed: bool, serious: int, ci: str, skipped: bool) -> tuple[str, str]:
    """①②③으로 (최종 판단, check 결과)를 정한다. 리뷰와 recheck가 함께 쓴다."""
    if skipped:
        return "본인 재확인", "neutral"
    if serious or ci == "fail":
        return "수정 필요", "failure"
    if allowed and ci == "pass":
        return "머지 가능", "success"
    return "본인 재확인", "neutral"


def place_findings(raw: list[dict], files: list[ChangedFile]) -> list[Finding]:
    """심각도와 diff 위치를 확인해 인라인으로 남길 지적을 고른다."""
    lines_by_path = {f.path: f.commentable_lines() for f in files}
    findings = []
    for item in raw:
        if item.get("severity") not in SEVERITIES:
            continue
        body = str(item.get("body", "")).strip()
        if not body:
            continue
        if len(body) > MAX_FINDING_BODY_CHARS:
            body = body[:MAX_FINDING_BODY_CHARS] + " …"
        finding = Finding(
            severity=item["severity"],
            path=str(item.get("path", "")),
            line=int(item.get("line") or 0),
            body=body,
            rule=item.get("rule") or None,
        )
        finding.inline = (finding.severity in INLINE_SEVERITIES
                          and finding.line in lines_by_path.get(finding.path, set()))
        findings.append(finding)
    findings.sort(key=lambda f: SEVERITIES.index(f.severity))
    return findings
