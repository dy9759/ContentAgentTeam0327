"""Content Agent Team MVP — CLI entry point."""

import asyncio
import sys

from dotenv import load_dotenv

from orchestrator import run_pipeline


async def main():
    load_dotenv()  # Load .env for BAILIAN_API_KEY etc.

    if len(sys.argv) > 1:
        theme = " ".join(sys.argv[1:])
    else:
        theme = "为什么AI产品经理要学评测体系"

    print(f"🚀 启动内容生产流水线")
    print(f"📝 主题：{theme}")
    print("=" * 60)

    result = await run_pipeline(theme)

    print("\n" + "=" * 60)
    print("📦 最终输出")
    print("=" * 60)
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
