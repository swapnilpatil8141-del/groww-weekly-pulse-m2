import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _stable_id(payload):
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def preview_actions(intel, pulse, explainer, recipient):
    urls = [s["url"] for s in explainer.get("source_links", [])]
    date = explainer.get("last_checked", "")
    themes = [x["name"] for x in intel.get("top_3_themes", [])]
    note_arguments = {
        "date": date,
        "top_themes": themes,
        "weekly_pulse": pulse["pulse_markdown"],
        "identified_fee_issue": explainer.get("fee_issue_title", ""),
        "explanation_bullets": explainer["bullets"],
        "source_links": urls,
    }
    email_arguments = {
        "subject": "Groww Mutual Funds — Weekly Product Pulse",
        "weekly_pulse": pulse["pulse_markdown"],
        "explanation_bullets": explainer["bullets"],
        "source_links": urls,
        "last_checked": date,
        "to_email": recipient,
    }
    note_arguments["action_id"] = _stable_id({"action": "append_notes", **note_arguments})
    email_arguments["action_id"] = _stable_id({"action": "create_email_draft", **email_arguments})
    return {
        "approval_required": True,
        "status": "pending_approval",
        "queued_actions": [
            {"tool": "append_to_notes_doc", "arguments": note_arguments},
            {"tool": "create_email_draft", "arguments": email_arguments},
        ],
    }


async def execute_actions(actions):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.server"],
        cwd=str(ROOT),
        env=os.environ.copy(),
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            available = {x.name for x in (await session.list_tools()).tools}
            results = []
            for action in actions:
                if action["tool"] not in available:
                    raise RuntimeError("Required MCP tool missing: " + action["tool"])
                response = await session.call_tool(action["tool"], arguments=action["arguments"])
                if response.isError:
                    raise RuntimeError(response.content[0].text if response.content else "MCP action failed")
                results.append(response.content[0].text if response.content else "")
            return results
