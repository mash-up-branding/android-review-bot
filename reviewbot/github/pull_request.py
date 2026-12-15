"""PR과 변경 파일 수집."""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass

from ..config import EXCLUDED_FROM_SIZE
from .client import GitHub

HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


@dataclass
class ChangedFile:
    path: str
    status: str
    additions: int
    deletions: int
    patch: str | None
    previous_path: str | None = None

    @property
    def changed_lines(self) -> int:
        return self.additions + self.deletions

    @property
    def excluded_from_size(self) -> bool:
        return self.patch is None or any(fnmatch.fnmatch(self.path, p) for p in EXCLUDED_FROM_SIZE)

    def commentable_lines(self) -> set[int]:
        """PR head 기준으로 인라인 코멘트를 달 수 있는 줄(diff hunk의 추가·문맥 줄)."""
        lines, current = set(), 0
        for row in (self.patch or "").splitlines():
            if match := HUNK_HEADER.match(row):
                current = int(match.group(1))
            elif row.startswith("-") or row.startswith("\\"):
                continue
            else:
                lines.add(current)
                current += 1
        return lines

    def diff_rows(self) -> list[str]:
        return [row[1:] for row in (self.patch or "").splitlines()
                if row[:1] in "+-" and not HUNK_HEADER.match(row)]


@dataclass
class PullRequest:
    number: int
    title: str
    body: str
    author: str
    base: str
    head: str
    head_sha: str
    files: list[ChangedFile]


def fetch_pull_request(gh: GitHub, number: int) -> PullRequest:
    pr = gh.get(f"pulls/{number}").json()
    files = [
        ChangedFile(
            path=f["filename"],
            status=f["status"],
            additions=f["additions"],
            deletions=f["deletions"],
            patch=f.get("patch"),
            previous_path=f.get("previous_filename"),
        )
        for f in gh.get_all(f"pulls/{number}/files")
    ]
    return PullRequest(
        number=number,
        title=pr["title"],
        body=pr.get("body") or "",
        author=pr["user"]["login"],
        base=pr["base"]["ref"],
        head=pr["head"]["ref"],
        head_sha=pr["head"]["sha"],
        files=files,
    )
