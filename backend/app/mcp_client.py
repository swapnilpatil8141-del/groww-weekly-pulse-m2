import os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

async def preview_actions(intel, pulse, explainer, recipient):
    urls = [s["url"] for s in explainer.get("source_links", [])]
    return {"approval_required":True,"status":"pending_approval","queued_actions":[
      {"tool":"append_to_notes_doc","arguments":{
       "date":explainer.get("last_checked",""),"top_themes":[x["name"] for x in intel.get("top_3_themes",[])],
       "weekly_pulse":pulse["pulse_markdown"],"identified_fee_issue":explainer.get("fee_issue_title",""),
       "explanation_bullets":explainer["bullets"],"source_links":urls}},
      {"tool":"create_email_draft","arguments":{
       "subject":"Groww Mutual Funds — Weekly Product Pulse","weekly_pulse":pulse["pulse_markdown"],
       "explanation_bullets":explainer["bullets"],"source_links":urls,
       "last_checked":explainer.get("last_checked",""),"to_email":recipient}}]}


async def execute_actions(actions):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server.server"],
        cwd=str(ROOT),
        env=os.environ.copy()
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            available = {x.name for x in (await session.list_tools()).tools}
            results = []

            for action in actions:
                if action["tool"] not in available:
                    raise RuntimeError("Required MCP tool missing: " + action["tool"])

                response = await session.call_tool(
                    action["tool"],
                    arguments=action["arguments"]
                )
                results.append(
                    response.content[0].text if response.content else ""
                )

            return results