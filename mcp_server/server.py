from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
from mcp.server.fastmcp import FastMCP

ROOT=Path(__file__).resolve().parents[1]
OUTPUTS=ROOT/"outputs"
mcp=FastMCP("groww-weekly-pulse")

@mcp.tool()
def append_to_notes_doc(date:str,top_themes:list[str],weekly_pulse:str,identified_fee_issue:str,
                        explanation_bullets:list[str],source_links:list[str])->str:
    """Append an approved pulse and fee clarification to the local Notes Markdown file."""
    OUTPUTS.mkdir(exist_ok=True)
    path=OUTPUTS/"notes_doc.md"
    if not path.exists(): path.write_text("# Groww Weekly Pulse & Fee Log\n",encoding="utf-8")
    entry=f"\n\n---\n\n## Entry — {date}\n\n**Top themes:** {', '.join(top_themes)}\n\n**Fee issue:** {identified_fee_issue}\n\n### Weekly pulse\n{weekly_pulse}\n\n### Fee clarification\n"
    entry+="\n".join(f"- {b}" for b in explanation_bullets)+"\n\n### Official sources\n"
    entry+="\n".join(f"- {u}" for u in source_links)
    with path.open("a",encoding="utf-8") as f: f.write(entry)
    return f"Appended approved entry to {path}"

@mcp.tool()
def create_email_draft(subject:str,weekly_pulse:str,explanation_bullets:list[str],
                       source_links:list[str],last_checked:str,to_email:str="")->str:
    """Create a local .eml draft. This tool never sends email."""
    OUTPUTS.mkdir(exist_ok=True)
    msg=EmailMessage()
    if to_email.strip(): msg["To"]=to_email.strip()
    msg["Subject"]=subject
    msg["X-Unsent"]="1"
    body=weekly_pulse+"\n\nFEE CLARIFICATION\n"+"\n".join(f"- {b}" for b in explanation_bullets)
    body+="\n\nOfficial sources:\n"+"\n".join(source_links)+f"\n\nLast checked: {last_checked}\n"
    msg.set_content(body)
    path=OUTPUTS/f"weekly_pulse_draft_{datetime.now().strftime('%Y%m%d_%H%M%S')}.eml"
    path.write_bytes(msg.as_bytes())
    return f"Created local email draft {path}; email was NOT sent."

if __name__=="__main__": mcp.run(transport="stdio")
