import radar


def test_unknown_is_not_assumed_eligible():
    job = radar.enrich({"title": "Remote analyst", "description": "Work from anywhere", "location": ""})
    assert job["kenya_eligibility"] == "unknown"


def test_kenya_mention():
    job = radar.enrich({"title": "English teacher", "description": "Nairobi, Kenya", "location": "Nairobi"})
    assert job["kenya_eligibility"] == "eligible"


def test_country_code_ke_is_eligible():
    job = radar.enrich({"title": "Teacher", "description": "Teach learners", "location": "Kiambu", "country_code": "KE"})
    assert job["kenya_eligibility"] == "eligible"


def test_country_restriction():
    job = radar.enrich({"title": "Remote role", "description": "Must be based in the United States", "location": ""})
    assert job["kenya_eligibility"] == "not_eligible"


def test_category_and_score():
    job = radar.enrich({"title": "English Teacher", "description": "School role", "location": ""})
    assert "teaching & education" in job["categories"]
    assert job["score"] > 0


def test_deadline_status_open_and_expired():
    from datetime import datetime, timedelta, timezone
    future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    past = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    assert radar.enrich({"title": "Teacher", "description": "Kenya", "deadline": future})["deadline_status"] == "open"
    assert radar.enrich({"title": "Teacher", "description": "Kenya", "deadline": past})["deadline_status"] == "possibly_closed"


def test_rss_parser_maps_job_fields_and_country_scope():
    xml = b"""&lt;?xml version="1.0"?>
    &lt;rss version="2.0">&lt;channel>&lt;item>
      &lt;title>English Teacher&lt;/title>
      &lt;link>https://example.org/jobs/english-teacher&lt;/link>
      &lt;guid>job-123&lt;/guid>
      &lt;category>Education / Teaching&lt;/category>
      &lt;pubDate>Wed, 02 Dec 2026 12:00:00 GMT&lt;/pubDate>
      &lt;description>Teach English in Nairobi.&lt;/description>
    &lt;/item>&lt;/channel>&lt;/rss>"""
    source = {"name": "MyJobMag Kenya", "country_code": "KE"}
    job = radar._parse_rss(xml, source)[0]
    assert job["title"] == "English Teacher"
    assert job["source_id"] == "job-123"
    assert job["country_code"] == "KE"
    assert radar.enrich(job)["kenya_eligibility"] == "eligible"


def test_rss_parser_skips_items_without_links():
    xml = b"&lt;rss>&lt;channel>&lt;item>&lt;title>Missing link&lt;/title>&lt;/item>&lt;/channel>&lt;/rss>"
    assert radar._parse_rss(xml, {"name": "Test"}) == []


def test_ajiraplex_normalisation_preserves_attribution_and_url():
    source = {"name": "AjiraPlex Kenya"}
    item = {
        "id": "abc-123", "title": "English Teacher", "company": "Example School",
        "country": "KE", "locationLabel": "Kiambu, Kenya", "summary": "Teach English",
        "publishedAt": "2026-12-01T08:00:00Z", "deadline": "2026-12-31T20:59:59Z",
        "canonicalUrl": "https://www.ajiraplex.com/jobs/example",
        "url": "https://www.ajiraplex.com/jobs/example?utm_source=kenya-opportunity-radar",
        "category": "Education", "employmentType": "FULL_TIME",
        "experienceLevel": "Entry level", "remote": False
    }
    job = radar._normalise_ajiraplex(item, source)
    assert job["source_id"] == "abc-123"
    assert job["url"].endswith("utm_source=kenya-opportunity-radar")
    assert job["canonical_url"] == "https://www.ajiraplex.com/jobs/example"
    assert "AjiraPlex" in job["attribution"]
    assert radar.enrich(job)["kenya_eligibility"] == "eligible"
