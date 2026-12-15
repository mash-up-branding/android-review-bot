"""① 허용 변경 유형 판정. LLM 호출 전에 한다."""

from __future__ import annotations

import re

from .github.pull_request import ChangedFile

VERSION_LINE = re.compile(r"^\s*(versionCode|versionName)\b")

# LLM 호출 없이 판정할 수 있는 유형
NO_LLM_TYPES = {"docs", "version", "rename"}
TYPE_LABELS = {
    "docs": "문서만 변경",
    "version": "버전 업",
    "rename": "이름 변경·이동",
    "removed": "파일 삭제",
    "test": "테스트만 변경",
}


def classify(file: ChangedFile) -> str | None:
    """허용 변경 유형(severity.md)을 돌려준다. 해당 없으면 None."""
    path = file.path
    if path.endswith(".md") or path.startswith(("docs/", ".claude/")):
        return "docs"
    if path == "app/build.gradle" and file.diff_rows() and all(VERSION_LINE.match(r) for r in file.diff_rows()):
        return "version"
    if file.status == "renamed" and file.changed_lines == 0:
        return "rename"
    if file.status == "removed":
        return "removed"
    if "/src/test/" in f"/{path}" or "/src/androidTest/" in f"/{path}":
        return "test"
    return None
