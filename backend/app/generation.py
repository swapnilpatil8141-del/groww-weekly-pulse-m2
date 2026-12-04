from datetime import date

def generate_pulse(intel):
    lines = ["Weekly Product Pulse — Groww Mutual Funds", "", "Top themes:"]
    for t in intel.get("top_3_themes", []):
        lines.append(f"- {t['name']}: {t['count']} mentions ({t['share_pct']}% of uploaded reviews).")
    lines += ["", "Supporting user quotes:"]
    for q in intel.get("quotes", []):
        lines.append(f"- “{q['quote']}” ({q['source']}, {q['date']})")
    issue = intel.get("identified_fee_issue")
    lines += ["", "Key observation:", issue["description"] if issue else
              "The uploaded reviews do not contain enough repeated fee-related mentions to establish a recurring fee confusion."]
    lines += ["", "Three actions for the product team:",
              "1. Validate the highest-volume theme against the affected user journey.",
              "2. Reproduce the reported friction using the supporting review evidence.",
              "3. Track the theme and related support contacts in the next review window."]
    text = "\n".join(lines)
    if len(text.split()) > 250:
        text = " ".join(text.split()[:250])
    return {"pulse_markdown":text,"word_count":len(text.split()),"max_words":250}

def generate_explainer(issue, sources):
    bullets = [
      "The issue was flagged because multiple uploaded reviews mention fees, charges, deductions or redemption costs.",
      "App reviews describe customer perceptions; they do not establish the applicable charge or scheme rule.",
      "Exit loads and other scheme-level charges, where applicable, must be checked against the relevant scheme documents.",
      "Check current official disclosures and the specific scheme before explaining an individual transaction.",
      "Do not treat statutory levies, fund-level charges and platform fees as interchangeable.",
      "Escalate unclear or disputed deductions for a transaction-level review."
    ] if issue else [
      "The uploaded review set does not provide enough repeated fee-related evidence to support a recurring issue.",
      "Do not infer a specific fee rule from app reviews alone.",
      "Check applicable scheme documents and official disclosures before responding to an individual customer."
    ]
    return {"fee_issue_title":issue["title"] if issue else "No recurring fee issue established",
            "bullets":bullets[:6],"source_links":sources[:2],"last_checked":date.today().isoformat(),
            "evidence_status":"review-derived; official source content requires human verification" if issue else "insufficient"}
