import radar

def test_unknown_is_not_assumed_eligible():
    j=radar.enrich({"title":"Remote analyst","description":"Work from anywhere","location":""})
    assert j["kenya_eligibility"]=="unknown"

def test_kenya_mention():
    j=radar.enrich({"title":"English teacher","description":"Nairobi, Kenya","location":"Nairobi"})
    assert j["kenya_eligibility"]=="eligible"

def test_country_restriction():
    j=radar.enrich({"title":"Remote role","description":"Must be based in the United States","location":""})
    assert j["kenya_eligibility"]=="not_eligible"

def test_category_and_score():
    j=radar.enrich({"title":"English Teacher","description":"School role","location":""})
    assert "teaching & education" in j["categories"] and j["score"]>0
