import csv, io
from datetime import datetime

def parse_reviews_csv(raw: bytes) -> dict:
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV must be UTF-8 encoded.") from exc
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        raise ValueError("CSV is missing a header row.")
    lookup = {h.strip().lower(): h for h in reader.fieldnames}
    aliases = {
        "date": ["date", "created_at", "timestamp"],
        "text": ["text", "review", "content", "comment", "feedback"],
        "source": ["source", "platform", "store"],
        "rating": ["rating", "score", "stars"],
        "author": ["author", "user", "username", "name"],
        "id": ["id", "review_id"],
    }
    def get(row, field, default=""):
        for key in aliases[field]:
            if key in lookup and str(row.get(lookup[key], "")).strip():
                return str(row[lookup[key]]).strip()
        return default
    reviews, rejected = [], 0
    for n, row in enumerate(reader, start=2):
        text, raw_date = get(row, "text"), get(row, "date")
        try:
            parsed = datetime.fromisoformat(raw_date[:10]).date().isoformat()
        except ValueError:
            rejected += 1
            continue
        if not text:
            rejected += 1
            continue
        rating = None
        try:
            rating = int(float(get(row, "rating")))
            if rating not in range(1, 6): rating = None
        except ValueError:
            pass
        reviews.append({
            "id": get(row, "id", f"csv_{n}"), "date": parsed,
            "source": get(row, "source", "CSV Upload"), "rating": rating,
            "author": get(row, "author", "Anonymous"), "text": text
        })
    if not reviews:
        raise ValueError("No valid reviews. Include date and text/review columns.")
    dates = [r["date"] for r in reviews]
    return {"reviews": reviews, "total_count": len(reviews), "rejected_rows": rejected,
            "date_range": {"start": min(dates), "end": max(dates)},
            "window_note": "Use a consistent 8–12 week window. Date filtering is not silently applied."}
