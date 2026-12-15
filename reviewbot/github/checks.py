"""② 자동 검사: 필수 체크(CI) 상태."""

from __future__ import annotations

from ..config import REQUIRED_CHECKS
from .client import GitHub


def ci_status(gh: GitHub, sha: str) -> str:
    """필수 체크 결과. 'pass' | 'fail' | 'pending'."""
    runs = gh.get_all(f"commits/{sha}/check-runs", key="check_runs")
    states = []
    for name in REQUIRED_CHECKS:
        matched = [r for r in runs if r["name"] == name]
        if not matched:
            states.append("pending")
            continue
        latest = max(matched, key=lambda r: r["id"])
        if latest["status"] != "completed":
            states.append("pending")
        elif latest["conclusion"] in ("success", "skipped", "neutral"):
            states.append("pass")
        else:
            states.append("fail")
    if "fail" in states:
        return "fail"
    return "pending" if "pending" in states else "pass"
