# 内容生产 Agent Team MVP

## 项目概述
基于 Claude Agent SDK 的多 agent 内容生产流水线。
架构：1 个 orchestrator + 4 个 subagents (topic_planner → researcher → writer → editor) + 3 个 MCP 工具。

## 快速启动
```bash
pip install -r requirements.txt
python main.py "你的主题"
```

## 目录结构
- `orchestrator.py` — 主调度器，配置所有 agent 和工具
- `schemas.py` — Pydantic 数据模型（Brief, ResearchNotes, Draft, ReviewResult, FinalPackage）
- `tools/` — 3 个 MCP 工具（topic_research, style_lookup, save_draft）
- `prompts/` — 4 个 subagent 的 system prompt
- `output/` — 生成的内容保存位置
- `.env` — 百炼 API key（不进 git）

## 通用约束
- 不编造事实，未确认的数据标注"待核实"
- 先输出结构（Brief），再输出正文
- 平台改写保留中心论点
- 小红书版本：口语化、短段落、emoji
- 公众号版本：结构化、有小标题、1000-2000 字

## SDK 关键模式
- `allowed_tools` 必须包含 `"Agent"` 才能委派 subagent
- MCP 工具命名：`mcp__content_tools__<tool_name>`
- `AgentDefinition` 的 `description` 引导调度顺序
- `ClaudeSDKClient` 作为 async context manager 使用
- `ClaudeAgentOptions.env` 透传环境变量给 Claude CLI 子进程

## 第三方 API 接入
项目支持通过环境变量切换 Anthropic 兼容的第三方 API（如百炼/DashScope）。
`orchestrator.py` 中的 `_build_sdk_env()` 会自动转发以下变量到 Claude CLI：

```bash
# 默认：使用 Anthropic 原生（通过 claude login 认证）
python main.py "你的主题"

# 百炼/DashScope（中国区）
ANTHROPIC_BASE_URL=https://dashscope.aliyuncs.com/apps/anthropic \
ANTHROPIC_API_KEY=sk-你的百炼key \
ANTHROPIC_MODEL=qwen3.5-plus \
python main.py "你的主题"

# Web 服务器方式
ANTHROPIC_BASE_URL=https://dashscope.aliyuncs.com/apps/anthropic \
ANTHROPIC_API_KEY=sk-你的百炼key \
uvicorn server:app --reload --port 8001
```

支持的环境变量：`ANTHROPIC_BASE_URL`、`ANTHROPIC_API_KEY`、`ANTHROPIC_AUTH_TOKEN`、`ANTHROPIC_MODEL`

## 输出格式
所有最终结果汇总为 `FinalPackage` JSON，定义见 `schemas.py`。
