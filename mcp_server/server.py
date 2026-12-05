from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
import json
from mcp.server.fastmcp import FastMCP

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"
LEDGER = OUTPUTS / "mcp_idempotency.json"
mcp = FastMCP("groww-weekly-pulse")


def _load_ledger():
    if not LEDGER.exists():
        return {}
    try:
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        # Fail closed rather than risk duplicating an action when the ledger is unreadable.
        raise RuntimeError("The MCP execution ledger is unreadable; inspect outputs/mcp_idempotency.json before retrying.")


def _record_action(action_id: str, result: str):
    ledger = _load_ledger()
    ledger[action_id] = {"result": result, "completed_at": datetime.now().isoformat(timespec="seconds")}
    temp = LEDGER.with_suffix(".tmp")
    temp.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    temp.replace(LEDGER)


@mcp.tool()
def append_to_notes_doc(action_id: str, date: str, top_themes: list[str], weekly_pulse: str,
                        identified_fee_issue: str, explanation_bullets: list[str],
                        source_links: list[str]) -> str:
    """Append an approved pulse once. Repeated requests with the same action_id are safely skipped."""
    if not action_id.strip():
        raise ValueError("action_id is required for duplicate protection.")
    OUTPUTS.mkdir(exist_ok=True)
    ledger = _load_ledger()
    if action_id in ledger:
        return "Already applied; duplicate Notes append skipped. " + ledger[action_id]["result"]

    path = OUTPUTS / "notes_doc.md"
    if not path.exists():
        path.write_text("# Groww Weekly Pulse & Fee Log\\n", encoding="utf-8")
    entry = (
        f"\\n\\n---\\n\\n## Entry — {date}\\n\\n"
        f"**Top themes:** {', '.join(top_themes)}\\n\\n"
        f"**Fee issue:** {identified_fee_issue}\\n\\n"
        f"### Weekly pulse\\n{weekly_pulse}\\n\\n### Fee clarification\\n"
    )
    entry += "\\n".join(f"- {b}" for b in explanation_bullets) + "\\n\\n### Official sources\\n"
    entry += "\\n".join(f"- {u}" for u in source_links)
    with path.open("a", encoding="utf-8") as f:
        f.write(entry)
    result = f"Appended approved entry to {path}"
    _record_action(action_id, result)
    return result


@mcp.tool()
def create_email_draft(action_id: str, subject: str, weekly_pulse: str,
                       explanation_bullets: list[str], source_links: list[str],
                       last_checked: str, to_email: str = "") -> str:
    """Create a local .eml draft once per action_id. This tool never sends email."""
    if not action_id.strip():
        raise ValueError("action_id is required for duplicate protection.")
    OUTPUTS.mkdir(exist_ok=True)
    ledger = _load_ledger()
    if action_id in ledger:
        return "Already applied; duplicate email draft creation skipped. " + ledger[action_id]["result"]

    msg = EmailMessage()
    if to_email.strip():
        msg["To"] = to_email.strip()
    msg["Subject"] = subject
    msg["X-Unsent"] = "1"
    body = weekly_pulse + "\\n\\nFEE CLARIFICATION\\n" + "\\n".join(f"- {b}" for b in explanation_bullets)
    body += "\\n\\nOfficial sources:\\n" + "\\n".join(source_links) + f"\\n\\nLast checked: {last_checked}\\n"
    msg.set_content(body)
    path = OUTPUTS / f"weekly_pulse_draft_{action_id[:16]}.eml"
    if path.exists():
        return "Draft file already exists; duplicate creation skipped at " + str(path)
    path.write_bytes(msg.as_bytes())
    result = f"Created local email draft {path}; email was NOT sent."
    _record_action(action_id, result)
    return result


if __name__ == "__main__":
    mcp.run(transport="stdio")
