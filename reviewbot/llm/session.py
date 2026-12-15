"""LLM 호출 루프. 도구 호출을 처리하고 결과 JSON을 돌려준다."""

from __future__ import annotations

import json

import anthropic

from ..config import EFFORT, FALLBACK_BETA, MAX_TOKENS, MAX_TURNS, MODEL, SEVERITIES
from ..github.client import GitHub
from ..github.pull_request import ChangedFile, PullRequest
from ..review import ReviewSkipped
from .prompt import build_system, build_user_message, fetch_rules
from .tools import TOOLS, RepoSnapshot, run_tool
from .usage import Usage

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "enum": list(SEVERITIES)},
                    "path": {"type": "string"},
                    "line": {"type": "integer"},
                    "body": {"type": "string"},
                    "rule": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                },
                "required": ["severity", "path", "line", "body", "rule"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "findings"],
    "additionalProperties": False,
}


def call_llm(gh: GitHub, pr: PullRequest, files: list[ChangedFile], usage: Usage) -> dict:
    client = anthropic.Anthropic()
    repo = RepoSnapshot(gh, pr.head_sha)
    system = build_system(fetch_rules(gh, pr.base), [f.path for f in pr.files])
    messages: list[dict] = [{"role": "user", "content": build_user_message(pr, files)}]

    for turn in range(MAX_TURNS):
        last_turn = turn == MAX_TURNS - 1
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            betas=[FALLBACK_BETA],
            fallbacks="default",
            thinking={"type": "adaptive"},
            output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
            cache_control={"type": "ephemeral"},
            system=system,
            tools=TOOLS,
            # 마지막 턴에는 도구를 막아 결과를 내게 한다
            tool_choice={"type": "none"} if last_turn else {"type": "auto"},
            messages=messages,
        )
        usage.add(response.usage)
        print(f"[llm] turn {turn + 1}: stop={response.stop_reason} model={response.model} {usage}")

        if response.stop_reason == "refusal":
            category = getattr(response.stop_details, "category", None) if response.stop_details else None
            raise ReviewSkipped(f"모델이 리뷰를 거절했다(category={category})")
        if response.stop_reason == "max_tokens":
            raise ReviewSkipped("응답이 출력 한도에서 잘렸다")
        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                output, is_error = run_tool(repo, block.name, block.input)
                arg = block.input.get("path", block.input.get("pattern", ""))
                print(f"[tool] {block.name}({arg}) error={is_error} chars={len(output)}")
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": output, "is_error": is_error})
            messages.append({"role": "user", "content": results})
            continue

        text = next((b.text for b in reversed(response.content) if b.type == "text"), None)
        if text is None:
            raise ReviewSkipped(f"결과 JSON이 없다(stop={response.stop_reason})")
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ReviewSkipped(f"결과 JSON을 읽지 못했다: {e}") from e

    raise ReviewSkipped(f"{MAX_TURNS}턴 안에 리뷰를 끝내지 못했다")
