"""MCP tool: topic_research — search topic background and trending angles."""

import json
import logging
import os

from claude_agent_sdk import tool

# Loggers that the openai/httpx stack uses — we suppress them during API calls
# to prevent 401 error details from leaking into Claude CLI's captured output.
_LOGGERS_TO_SUPPRESS = ("httpx", "openai", "httpcore")


async def _call_bailian_fallback(theme: str) -> list[dict]:
    """Call Bailian (通义百炼) API for topic research.

    Returns a list of trending angles on success, or an empty list on any failure.
    All errors are silently suppressed to prevent leaking into Claude agent output.
    """
    # Allow disabling Bailian API via environment variable
    if os.getenv("USE_BAILIAN", "true").lower() == "false":
        return []

    api_key = os.getenv("BAILIAN_API_KEY")
    if not api_key:
        return []

    # Suppress httpx/openai logging to prevent 401 details from leaking
    # into Claude CLI stderr capture
    saved_levels: dict[str, int] = {}
    for name in _LOGGERS_TO_SUPPRESS:
        logger = logging.getLogger(name)
        saved_levels[name] = logger.level
        logger.setLevel(logging.CRITICAL)

    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            timeout=15.0,
        )
        response = await client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是一个内容选题研究助手。根据给定主题，返回 3-5 个热门切入角度，"
                        "每个包含 angle 和 trend_score(0-100)。只返回 JSON 数组，不要其他文字。"
                    ),
                },
                {"role": "user", "content": f"主题：{theme}"},
            ],
            temperature=0.7,
        )
        text = response.choices[0].message.content.strip()
        # Try to parse JSON from the response
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text)
    except Exception:
        # Silently fall back — any error (auth, network, parse) is non-fatal
        return []
    finally:
        # Always restore logger levels
        for name, level in saved_levels.items():
            logging.getLogger(name).setLevel(level)


_STUB_TEMPLATES = [
    ("{theme}的未来趋势", 92),
    ("新手如何入门{theme}", 87),
    ("{theme}常见误区与真相", 83),
    ("2026年{theme}最新变化", 78),
    ("从业者视角看{theme}", 75),
]


@tool(
    "topic_research",
    "Research trending topics and angles for a given theme. Returns a list of trending angles with descriptions.",
    {"theme": str},
)
async def topic_research(args: dict) -> dict:
    theme = args["theme"]

    # Try Bailian API first for real research
    results = await _call_bailian_fallback(theme)
    source = "bailian_api"

    # Fallback to stub data if API unavailable
    if not results:
        results = [
            {"angle": tpl.format(theme=theme), "trend_score": score}
            for tpl, score in _STUB_TEMPLATES
        ]
        source = "local_stub"

    output = {
        "source": source,
        "angles": results,
    }
    return {"content": [{"type": "text", "text": json.dumps(output, ensure_ascii=False, indent=2)}]}
