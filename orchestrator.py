"""Content production orchestrator — 1 lead agent + 4 subagents + 3 MCP tools.

All SDK imports are deferred to function bodies so the module can be imported
even when claude_agent_sdk is not installed (e.g. during server startup).
"""

from __future__ import annotations

import os
from pathlib import Path


def _load_prompt(name: str) -> str:
    """Load a subagent prompt from the prompts/ directory."""
    return (Path(__file__).parent / "prompts" / f"{name}.txt").read_text(encoding="utf-8")


def build_agents():
    """Define the 4 subagents with their roles, tools, and models."""
    from claude_agent_sdk import AgentDefinition

    return {
        "topic_planner": AgentDefinition(
            description=(
                "Use this agent FIRST to brainstorm and clarify the content topic. "
                "It researches trending angles and returns a structured Brief JSON."
            ),
            prompt=_load_prompt("topic_planner"),
            tools=["mcp__content_tools__topic_research"],
            model="sonnet",
        ),
        "researcher": AgentDefinition(
            description=(
                "Use AFTER topic_planner to gather supporting research material. "
                "It searches for facts, examples, and data. Returns ResearchNotes JSON."
            ),
            prompt=_load_prompt("researcher"),
            tools=["mcp__content_tools__topic_research"],
            model="sonnet",
        ),
        "writer": AgentDefinition(
            description=(
                "Use AFTER researcher to write the article draft. "
                "It consults style guidelines and produces a Draft JSON with "
                "titles, body, platform variants, and image prompts."
            ),
            prompt=_load_prompt("writer"),
            tools=["mcp__content_tools__style_lookup"],
            model="sonnet",
        ),
        "editor": AgentDefinition(
            description=(
                "Use AFTER writer as the FINAL step to review, polish, and save. "
                "It scores quality, flags issues, and persists the final version. "
                "Returns ReviewResult JSON."
            ),
            prompt=_load_prompt("editor"),
            tools=["mcp__content_tools__save_draft"],
            model="sonnet",
        ),
    }


def build_mcp_server():
    """Create an in-process MCP server with our 3 content tools."""
    from claude_agent_sdk import create_sdk_mcp_server

    from tools.topic_research import topic_research
    from tools.style_lookup import style_lookup
    from tools.save_draft import save_draft

    return create_sdk_mcp_server(
        name="content_tools",
        version="1.0.0",
        tools=[topic_research, style_lookup, save_draft],
    )


def _build_sdk_env() -> dict[str, str]:
    """Build environment variables to forward to the Claude CLI subprocess.

    Supports third-party Anthropic-compatible API endpoints (e.g. Bailian/DashScope)
    by forwarding ANTHROPIC_BASE_URL, ANTHROPIC_API_KEY, and ANTHROPIC_MODEL
    if they are set in the current process environment.

    Usage examples:
        # Use Anthropic directly (default, via `claude login`):
        python main.py "topic"

        # Use Bailian/DashScope:
        ANTHROPIC_BASE_URL=https://dashscope.aliyuncs.com/apps/anthropic \\
        ANTHROPIC_API_KEY=sk-your-bailian-key \\
        ANTHROPIC_MODEL=qwen3.5-plus \\
        python main.py "topic"
    """
    env: dict[str, str] = {}
    for var in ("ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_MODEL"):
        val = os.getenv(var)
        if val:
            env[var] = val
    return env


def build_options():
    """Assemble the full orchestrator configuration."""
    from claude_agent_sdk import ClaudeAgentOptions

    return ClaudeAgentOptions(
        system_prompt=(
            "你是内容生产调度器（Content Orchestrator）。\n\n"
            "你管理一条 4 步流水线：topic_planner → researcher → writer → editor。\n"
            "严格按顺序执行，将每一步的输出传递给下一步作为输入。\n\n"
            "规则：\n"
            "- 不要跳过 brief 阶段\n"
            "- 不要让 researcher 写正文\n"
            "- 不要让 writer 编造未经调研的数据\n"
            "- editor 必须将未确认的声明标记为'待核实'\n"
            "- 只在 subagent 的专业能力有价值时才委派，简单任务自己做\n\n"
            "最终输出：将所有步骤的结果汇总成一个完整的 FinalPackage JSON。"
        ),
        permission_mode="bypassPermissions",
        allowed_tools=[
            "Agent",  # Required for subagent delegation
            "mcp__content_tools__topic_research",
            "mcp__content_tools__style_lookup",
            "mcp__content_tools__save_draft",
        ],
        agents=build_agents(),
        mcp_servers={"content_tools": build_mcp_server()},
        env=_build_sdk_env(),  # Forward third-party API config to Claude CLI
        max_turns=30,
        model="sonnet",
    )


def _build_prompt(theme: str) -> str:
    return (
        f"请围绕以下主题完成一套完整的内容生产：\n\n"
        f"主题：{theme}\n\n"
        f"执行步骤：\n"
        f"1. 使用 topic_planner 确定最佳角度并生成 Brief\n"
        f"2. 使用 researcher 收集支撑素材\n"
        f"3. 使用 writer 撰写初稿（含公众号版和小红书版）\n"
        f"4. 使用 editor 审校润色并保存终稿\n\n"
        f"最后，请将全部结果整合为一个 FinalPackage JSON 返回。"
    )


async def run_pipeline(theme: str) -> str:
    """Run the full content production pipeline for a given theme.

    Args:
        theme: The content topic / idea from the user.

    Returns:
        The final assembled text output from the orchestrator.
    """
    collected: list[str] = []
    async for event in run_pipeline_stream(theme):
        if event["type"] == "text":
            collected.append(event["data"])
        elif event["type"] == "error":
            return event["message"]
    return "\n".join(collected)


async def run_pipeline_stream(theme: str):
    """Async generator yielding progress events during pipeline execution.

    Event types:
        {"type": "status", "step": int, "message": str}
        {"type": "text", "data": str}
        {"type": "done"}
        {"type": "error", "message": str}
    """
    from claude_agent_sdk import (
        AssistantMessage,
        CLIConnectionError,
        CLINotFoundError,
        ClaudeSDKClient,
        ProcessError,
        TextBlock,
    )

    yield {"type": "status", "step": 0, "message": "正在初始化流水线…"}

    try:
        options = build_options()
    except Exception as e:
        yield {"type": "error", "message": f"❌ 配置构建失败: {e}"}
        return

    prompt = _build_prompt(theme)
    current_step = 1
    step_keywords = {
        1: ["topic_planner", "Brief", "选题", "brief"],
        2: ["researcher", "Research", "调研", "素材"],
        3: ["writer", "Writer", "撰写", "初稿", "draft"],
        4: ["editor", "Editor", "审校", "终稿", "review"],
    }

    yield {"type": "status", "step": 1, "message": "🗂 topic_planner 分析选题中…"}

    try:
        async with ClaudeSDKClient(options=options) as client:
            await client.query(prompt=prompt)
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            text = block.text
                            # Detect step transitions
                            for step_num in range(current_step + 1, 5):
                                if any(kw in text for kw in step_keywords.get(step_num, [])):
                                    current_step = step_num
                                    labels = {
                                        2: "🔍 researcher 收集素材中…",
                                        3: "✍️ writer 撰写初稿中…",
                                        4: "🎯 editor 审校润色中…",
                                    }
                                    yield {"type": "status", "step": step_num, "message": labels.get(step_num, "")}
                                    break
                            yield {"type": "text", "data": text}
    except CLINotFoundError:
        yield {"type": "error", "message": "❌ Claude CLI 未安装。请运行: pip install claude-agent-sdk"}
        return
    except CLIConnectionError as e:
        yield {"type": "error", "message": f"❌ Claude CLI 连接失败: {e}"}
        return
    except ProcessError as e:
        yield {"type": "error", "message": f"❌ Claude CLI 进程错误 (exit={e.exit_code}): {e.stderr[:500] if e.stderr else str(e)}"}
        return
    except Exception as e:
        yield {"type": "error", "message": f"❌ 流水线异常: {type(e).__name__}: {e}"}
        return

    yield {"type": "status", "step": 5, "message": "✅ 内容生产完成！"}
    yield {"type": "done"}
