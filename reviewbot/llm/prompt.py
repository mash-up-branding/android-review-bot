"""시스템 프롬프트(prompt.md·severity.md·Rule)와 사용자 메시지를 만든다."""

from __future__ import annotations

import fnmatch
import re

from ..config import PROMPTS_DIR, RULES_DIR
from ..github.client import GitHub
from ..github.pull_request import ChangedFile, PullRequest


def split_frontmatter(text: str) -> tuple[list[str], str]:
    """Rule 문서의 frontmatter에서 paths 목록을 꺼내고 본문을 돌려준다."""
    if not text.startswith("---\n"):
        return [], text
    end = text.find("\n---", 4)
    if end < 0:
        return [], text
    header, body = text[4:end], text[end + 4:].lstrip("\n")
    paths, in_paths = [], False
    for line in header.splitlines():
        if line.startswith("paths:"):
            inline = line[len("paths:"):].strip()
            if inline:
                paths += [p.strip().strip("\"'") for p in inline.strip("[]").split(",") if p.strip()]
            in_paths = not inline
        elif in_paths and line.lstrip().startswith("-"):
            paths.append(line.lstrip()[1:].strip().strip("\"'"))
        else:
            in_paths = False
    return paths, body


def fetch_rules(gh: GitHub, ref: str) -> dict[str, str]:
    """리뷰 대상 레포의 Rule 문서를 base 브랜치 기준으로 읽는다. PR이 고친 Rule은 쓰지 않는다."""
    response = gh.get_optional(f"contents/{RULES_DIR}", params={"ref": ref})
    if response is None:
        return {}
    raw = {"Accept": "application/vnd.github.raw"}
    return {
        entry["path"]: gh.get(f"contents/{entry['path']}", params={"ref": ref}, headers=raw).text
        for entry in sorted(response.json(), key=lambda e: e["path"])
        if entry["type"] == "file" and entry["name"].endswith(".md")
    }


def build_system(rules: dict[str, str], changed_paths: list[str]) -> list[dict]:
    """prompt.md + severity.md + 공통 Rule까지 캐시하고, 경로별 Rule은 그 뒤에 붙인다."""
    common = [
        (PROMPTS_DIR / "prompt.md").read_text(),
        (PROMPTS_DIR / "severity.md").read_text(),
    ]
    scoped = []
    for path, text in rules.items():
        paths, body = split_frontmatter(text)
        section = f"# Rule: {path}\n\n{body}"
        if not paths:
            common.append(section)
        elif any(fnmatch.fnmatch(c, p) for c in changed_paths for p in paths):
            scoped.append(section)
    blocks = [{"type": "text", "text": "\n\n".join(common), "cache_control": {"type": "ephemeral"}}]
    if scoped:
        blocks.append({"type": "text", "text": "\n\n".join(scoped)})
    return blocks


def as_data(text: str) -> str:
    """PR 내용이 입력 태그를 닫지 못하게 한다."""
    return re.sub(r"</(pr_meta|pr_body|changed_files|diff)>", r"<\\/\1>", text)


def build_user_message(pr: PullRequest, files: list[ChangedFile]) -> str:
    meta = f"제목: {pr.title}\n작성자: {pr.author}\nbase: {pr.base}\nhead: {pr.head}"
    listing = "\n".join(
        f"{f.status}\t{f.path}" + (f"\t(이전: {f.previous_path})" if f.previous_path else "")
        for f in pr.files
    )
    diff = "\n\n".join(f"--- {f.path}\n{f.patch}" for f in files if f.patch)
    return (
        f"<pr_meta>\n{as_data(meta)}\n</pr_meta>\n\n"
        f"<pr_body>\n{as_data(pr.body)}\n</pr_body>\n\n"
        f"<changed_files>\n{as_data(listing)}\n</changed_files>\n\n"
        f"<diff>\n{as_data(diff)}\n</diff>"
    )
