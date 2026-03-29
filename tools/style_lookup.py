"""MCP tool: style_lookup — fetch writing style guidelines by platform and audience."""

import json
from claude_agent_sdk import tool

# Built-in style guides for MVP
STYLE_GUIDES = {
    "xiaohongshu": {
        "tone": "conversational, warm, relatable",
        "voice": "first person, like talking to a friend",
        "length": "300-500 字",
        "format": "短段落，多用 emoji，开头要吸睛，结尾要互动",
        "tips": [
            "标题用数字或疑问句",
            "第一句话决定是否被刷走",
            "每段不超过 3 行",
            "结尾加互动引导（点赞/收藏/评论）",
            "适当使用 emoji 但不要过度",
        ],
    },
    "wechat": {
        "tone": "professional, insightful, structured",
        "voice": "third person or first person, authoritative",
        "length": "1000-2000 字",
        "format": "有小标题，段落清晰，可引用数据和案例",
        "tips": [
            "标题直击痛点或引发好奇",
            "开头 3 句话要留住读者",
            "每个小标题下 2-3 段",
            "适当加粗关键句",
            "结尾有总结和行动号召",
        ],
    },
    "default": {
        "tone": "professional, clear",
        "voice": "third person",
        "length": "800-1500 字",
        "format": "structured with headings",
        "tips": ["清晰的逻辑结构", "事实和观点分开", "有开头有结尾"],
    },
}


@tool(
    "style_lookup",
    "Look up writing style guidelines for a target platform. Returns tone, voice, length, format, and tips.",
    {"platform": str},
)
async def style_lookup(args: dict) -> dict:
    platform = args.get("platform", "default").lower()
    guide = STYLE_GUIDES.get(platform, STYLE_GUIDES["default"])
    return {"content": [{"type": "text", "text": json.dumps(guide, ensure_ascii=False, indent=2)}]}
