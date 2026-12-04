from collections import defaultdict

THEMES = {
 "Fees, charges & redemption": ["exit load","fee","fees","charge","charges","deduct","deduction","stamp duty","stt","expense ratio","redemption","redeem"],
 "SIP, mandate & payments": ["sip","mandate","autopay","upi","installment","payment","bank"],
 "Orders, NAV & settlement": ["nav","order","allotment","settlement","payout","pending","cutoff","cut-off","processing"],
 "Customer support & resolution": ["support","chatbot","chat","ticket","agent","complaint","response","resolved"],
 "App usability & portfolio experience": ["app","interface","ui","dashboard","portfolio","xirr","crash","freeze","slow","easy","smooth"]
}
FEE_TERMS = ["exit load","fee","fees","charge","charges","deduct","deduction","stamp duty","stt","expense ratio","redemption"]

def analyze_reviews(reviews):
    if not reviews: raise ValueError("Upload at least one valid review.")
    buckets = defaultdict(list)
    for r in reviews:
        body = r["text"].lower()
        for name, words in THEMES.items():
            if any(word in body for word in words):
                buckets[name].append(r)
    ranked = sorted(
        [{"name": k, "count": len(v), "share_pct": round(100*len(v)/len(reviews),1)}
         for k,v in buckets.items()],
        key=lambda x: (-x["count"], x["name"])
    )[:5]
    candidates = sorted(reviews, key=lambda r: (r.get("rating") if r.get("rating") is not None else 6, r["date"]))
    quotes, seen = [], set()
    for r in candidates:
        if r["text"] in seen: continue
        seen.add(r["text"])
        quotes.append({"quote":r["text"],"source":r["source"],"date":r["date"],"rating":r.get("rating"),"review_id":r["id"]})
        if len(quotes) == 3: break
    fee = [r for r in reviews if any(w in r["text"].lower() for w in FEE_TERMS)]
    issue = None
    if len(fee) >= 2:
        issue = {"title":"Recurring fee or charge confusion","affected_mentions":len(fee),
                 "evidence_review_ids":[r["id"] for r in fee],
                 "evidence_quotes":[r["text"] for r in fee[:3]],
                 "description":"Multiple uploaded reviews mention fees, charges, deductions or redemption-related costs. Validate the evidence before naming a specific fee mechanism."}
    return {"total_reviews":len(reviews),"date_range":{"start":min(r["date"] for r in reviews),"end":max(r["date"] for r in reviews)},
            "themes":ranked,"top_3_themes":ranked[:3],"quotes":quotes,"identified_fee_issue":issue,
            "method":"Transparent keyword-based multi-label baseline; one review may count toward multiple themes.",
            "limitations":["Keyword matches are not semantic understanding.","Human validation is required.","A recurring fee issue is not asserted with fewer than two matching reviews."]}
