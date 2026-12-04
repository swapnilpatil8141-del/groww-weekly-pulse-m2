from app.ingestion import parse_reviews_csv
from app.intelligence import analyze_reviews
from app.generation import generate_pulse,generate_explainer

def test_csv_and_quotes_verbatim():
    raw=b"date,source,rating,author,text\n2026-10-01,Google Play,1,A,Unexpected exit load deducted\n2026-10-02,App Store,2,B,Why this redemption fee\n2026-10-03,Google Play,5,C,Great app\n"
    parsed=parse_reviews_csv(raw)
    result=analyze_reviews(parsed["reviews"])
    assert result["total_reviews"]==3
    assert result["quotes"][0]["quote"]=="Unexpected exit load deducted"
    assert result["identified_fee_issue"]["affected_mentions"]==2

def test_no_invented_fee_issue():
    parsed=parse_reviews_csv(b"date,text\n2026-10-01,App is smooth\n2026-10-02,Great dashboard\n")
    result=analyze_reviews(parsed["reviews"])
    assert result["identified_fee_issue"] is None
    assert generate_pulse(result)["word_count"]<=250
    assert generate_explainer(None,[{"title":"SEBI","url":"https://www.sebi.gov.in"}])["evidence_status"]=="insufficient"

def test_theme_and_bullet_caps():
    reviews=[{"id":str(i),"date":"2026-10-01","source":"CSV","rating":3,"author":"x","text":"SIP payment support NAV fee app portfolio"} for i in range(10)]
    result=analyze_reviews(reviews)
    assert len(result["themes"])<=5 and len(result["top_3_themes"])<=3
    assert len(generate_explainer(result["identified_fee_issue"],[])["bullets"])<=6
