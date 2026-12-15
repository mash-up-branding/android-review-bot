"""CI가 끝난 뒤 ②만 다시 읽어 요약의 03 최종 판단과 pr-review 체크를 갱신한다. Claude는 호출하지 않는다."""

from __future__ import annotations

import re

from .config import CHECK_NAME, SUMMARY_MARKER
from .github.checks import ci_status
from .github.client import GitHub
from .output.publish import find_summary_comment, publish_recheck
from .output.render import CI_PREFIX, CI_TEXT, VERDICT_PREFIX
from .review import decide

MARKER_VALUE = re.compile(r"(\w+)=(\S+)")


def read_marker(body: str) -> dict[str, str]:
    line = body[body.rindex(SUMMARY_MARKER):].split("-->", 1)[0]
    return dict(MARKER_VALUE.findall(line))


def replace_line(body: str, prefix: str, line: str) -> str:
    """prefix로 시작하는 마지막 줄을 바꾼다. 01·02에 같은 문장이 있어도 03 쪽만 바뀐다."""
    rows = body.split("\n")
    for i in range(len(rows) - 1, -1, -1):
        if rows[i].startswith(prefix):
            rows[i] = line
            return "\n".join(rows)
    raise ValueError(f"요약에서 '{prefix.strip()}' 줄을 찾지 못했다")


def recheck(gh: GitHub, sha: str, dry_run: bool = False) -> None:
    pulls = [p for p in gh.get_all(f"commits/{sha}/pulls")
             if p["state"] == "open" and p["head"]["sha"] == sha]
    if not pulls:
        print(f"[recheck] {sha[:7]}이 head인 열린 PR이 없어 종료")
        return
    for pr in pulls:
        number = pr["number"]
        comment = find_summary_comment(gh, number)
        if not comment:
            print(f"[recheck] #{number} 요약 코멘트가 없어 종료")
            continue
        old = comment["body"]
        values = read_marker(old)
        if values.get("sha") != sha:
            print(f"[recheck] #{number} 요약 기준 커밋({values.get('sha', '-')[:7]})이 {sha[:7]}과 달라 종료")
            continue

        ci = ci_status(gh, sha)
        verdict, conclusion = decide(values.get("allowed") == "1", int(values.get("serious", "0")),
                                     ci, values.get("skipped") == "1")
        body = replace_line(old, VERDICT_PREFIX, f"{VERDICT_PREFIX}{verdict}")
        body = replace_line(body, CI_PREFIX, f"{CI_PREFIX}{CI_TEXT[ci]}")
        print(f"[recheck] #{number} ci={ci} → {verdict} ({conclusion})")
        if body == old:
            print(f"[recheck] #{number} 판단이 바뀌지 않아 게시하지 않는다")
            continue
        if dry_run:
            print(f"\n=== 요약 코멘트 #{number} ===\n{body}")
            print(f"\n=== {CHECK_NAME} 체크: {conclusion} ({verdict}) ===")
        else:
            publish_recheck(gh, comment["id"], sha, verdict, conclusion, body)
