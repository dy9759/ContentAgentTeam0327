"""MCP tool: save_draft — persist generated content to the output directory."""

import json
import os
from datetime import datetime
from claude_agent_sdk import tool


@tool(
    "save_draft",
    "Save a finished article draft to the output directory. Returns the file path of the saved draft.",
    {"title": str, "content": str},
)
async def save_draft(args: dict) -> dict:
    title = args["title"]
    content = args["content"]

    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)

    # Generate filename from title
    slug = title.replace(" ", "_").replace("/", "_")[:50]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{slug}_{timestamp}.md"
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n")
        f.write(f"> Generated at {datetime.now().isoformat()}\n\n")
        f.write(content)

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    {"saved_to": filepath, "filename": filename},
                    ensure_ascii=False,
                ),
            }
        ]
    }
