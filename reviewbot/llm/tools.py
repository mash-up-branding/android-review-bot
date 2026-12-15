"""모델이 PR head 코드를 읽는 도구. PR 코드는 GitHub API로만 읽고 실행하지 않는다."""

from __future__ import annotations

import base64
import fnmatch
import functools
import posixpath
import re
import tarfile

import requests

from ..config import (
    MAX_FIND_RESULTS,
    MAX_SEARCH_FILE_BYTES,
    MAX_SEARCH_LINE_CHARS,
    MAX_SEARCH_RESULTS,
    MAX_TOOL_OUTPUT_CHARS,
)
from ..github.client import GitHub

TOOLS = [
    {
        "name": "read_file",
        "description": "PR head 커밋 기준으로 파일 내용을 읽는다. path는 레포 루트 기준 상대 경로다.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_dir",
        "description": "PR head 커밋 기준으로 디렉터리 목록을 본다. 레포 루트는 빈 문자열이다.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "find_files",
        "description": (
            "PR head 커밋의 전체 파일 경로에서 glob 패턴에 맞는 경로를 찾는다. "
            "`*`는 `/`를 포함한 모든 문자와 맞는다. 예: `*WebViewViewModel.kt`, `feature/*/build.gradle`, "
            "`*/res/values*/strings.xml`. 파일 내용은 검색하지 않는다."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"pattern": {"type": "string"}},
            "required": ["pattern"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_code",
        "description": (
            "PR head 커밋의 텍스트 파일 내용에서 정규식(Python re)을 찾아 `경로:줄: 내용`으로 돌려준다. "
            "호출부, 참조, 리소스 키를 찾을 때 쓴다. path_glob으로 검색할 파일을 좁힌다(전체는 빈 문자열). "
            "예: pattern `WebViewActivity\\.newIntent`, path_glob `*.kt`."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"pattern": {"type": "string"}, "path_glob": {"type": "string"}},
            "required": ["pattern", "path_glob"],
            "additionalProperties": False,
        },
    },
]


class RepoSnapshot:
    """PR head 커밋 하나의 파일. 리뷰 한 번 동안만 쓰고 무거운 결과는 그 동안만 캐시한다."""

    def __init__(self, gh: GitHub, sha: str):
        self.gh = gh
        self.sha = sha

    @functools.cached_property
    def paths(self) -> tuple[list[str], bool]:
        """전체 파일 경로와 목록이 잘렸는지 여부."""
        tree = self.gh.get(f"git/trees/{self.sha}", params={"recursive": "1"}).json()
        return [e["path"] for e in tree["tree"] if e["type"] == "blob"], tree.get("truncated", False)

    @functools.cached_property
    def texts(self) -> dict[str, str]:
        """소스 압축 파일을 받아 텍스트 파일 내용만 메모리에 둔다. 실행하지 않고 읽기만 한다."""
        response = self.gh.get(f"tarball/{self.sha}", stream=True)
        texts = {}
        with tarfile.open(fileobj=response.raw, mode="r|gz") as archive:
            for member in archive:
                if not member.isfile() or member.size > MAX_SEARCH_FILE_BYTES:
                    continue
                # 압축 파일 안 경로는 `<owner>-<repo>-<sha>/` 아래에 있다
                path = member.name.split("/", 1)[-1]
                data = archive.extractfile(member).read()
                if b"\0" in data:
                    continue
                try:
                    texts[path] = data.decode("utf-8")
                except UnicodeDecodeError:
                    continue
        return texts


def safe_repo_path(path: str) -> str:
    path = path.strip().strip("/")
    if "\\" in path or path.startswith("~"):
        raise ValueError("허용하지 않는 경로다")
    normalized = posixpath.normpath(path) if path else ""
    if normalized in (".", ""):
        return ""
    if normalized.startswith("..") or posixpath.isabs(normalized):
        raise ValueError("레포 밖 경로는 읽을 수 없다")
    return normalized


def find_files(repo: RepoSnapshot, pattern: str) -> tuple[str, bool]:
    pattern = pattern.strip().lstrip("/")
    if not pattern:
        return "패턴이 비어 있다", True
    paths, truncated = repo.paths
    matched = [p for p in paths if fnmatch.fnmatchcase(p, pattern)]
    if not matched:
        return f"`{pattern}`에 맞는 파일이 없다", False
    lines = matched[:MAX_FIND_RESULTS]
    if len(matched) > MAX_FIND_RESULTS:
        lines.append(f"[{len(matched)}개 중 앞 {MAX_FIND_RESULTS}개만 보여 준다. 패턴을 좁힌다]")
    if truncated:
        lines.append("[레포가 커서 전체 경로 목록이 잘렸다. 일부 파일은 빠졌을 수 있다]")
    return "\n".join(lines), False


def search_code(repo: RepoSnapshot, pattern: str, path_glob: str) -> tuple[str, bool]:
    try:
        regex = re.compile(pattern)
    except re.error as e:
        return f"정규식 오류: {e}", True
    path_glob = path_glob.strip().lstrip("/")
    results, total = [], 0
    for path, text in sorted(repo.texts.items()):
        if path_glob and not fnmatch.fnmatchcase(path, path_glob):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if regex.search(line):
                total += 1
                if len(results) < MAX_SEARCH_RESULTS:
                    results.append(f"{path}:{number}: {line.strip()[:MAX_SEARCH_LINE_CHARS]}")
    if not results:
        return f"`{pattern}`에 맞는 줄이 없다", False
    if total > MAX_SEARCH_RESULTS:
        results.append(f"[{total}건 중 앞 {MAX_SEARCH_RESULTS}건만 보여 준다. 패턴이나 path_glob을 좁힌다]")
    return "\n".join(results), False


def read_path(repo: RepoSnapshot, name: str, raw_path: str) -> tuple[str, bool]:
    """read_file·list_dir. contents API로 경로를 읽는다."""
    path = safe_repo_path(raw_path)
    response = repo.gh.get_optional(f"contents/{path}", params={"ref": repo.sha})
    if response is None:
        return f"없는 경로다: {path or '/'}", True
    data = response.json()
    if name == "list_dir":
        if not isinstance(data, list):
            return f"디렉터리가 아니다: {path}", True
        return "\n".join(f"{e['type']}\t{e['path']}" for e in data), False
    if isinstance(data, list) or data.get("type") != "file":
        return f"파일이 아니다: {path}", True
    if data.get("encoding") == "base64" and data.get("content"):
        raw = base64.b64decode(data["content"])
    else:
        raw = repo.gh.get(f"contents/{path}", params={"ref": repo.sha},
                          headers={"Accept": "application/vnd.github.raw"}).content
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return f"텍스트 파일이 아니다: {path}", True
    if len(text) > MAX_TOOL_OUTPUT_CHARS:
        return text[:MAX_TOOL_OUTPUT_CHARS] + f"\n\n[파일이 길어 앞 {MAX_TOOL_OUTPUT_CHARS}자만 보여 준다]", False
    return text, False


def run_tool(repo: RepoSnapshot, name: str, tool_input: dict) -> tuple[str, bool]:
    """도구를 실행하고 (결과, 오류 여부)를 돌려준다."""
    try:
        if name == "find_files":
            return find_files(repo, tool_input["pattern"])
        if name == "search_code":
            return search_code(repo, tool_input["pattern"], tool_input["path_glob"])
        return read_path(repo, name, tool_input["path"])
    except (ValueError, KeyError) as e:
        return f"잘못된 요청: {e}", True
    except requests.RequestException as e:
        return f"읽기 실패: {e}", True
    except Exception as e:  # tarball 스트림의 urllib3·tarfile 오류
        return f"읽기 실패: {type(e).__name__}: {e}", True
