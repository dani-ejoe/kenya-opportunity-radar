import radar


def test_unknown_is_not_assumed_eligible():
    assert radar.enrich({"title": "Remote analyst", "description": "Work from anywhere"})["kenya_eligibility"] == "unknown"


def test_kenya_mention():
    assert radar.enrich({"title": "English teacher", "description": "Nairobi, Kenya"})["kenya_eligibility"] == "eligible"


def test_country_code_ke_is_eligible():
    assert radar.enrich({"title": "Teacher", "location": "Kiambu", "country_code": "KE"})["kenya_eligibility"] == "eligible"


def test_country_restriction():
    assert radar.enrich({"title": "Remote role", "description": "Must be based in the United States"})["kenya_eligibility"] == "not_eligible"


def test_category_and_score():
    job = radar.enrich({"title": "English Teacher", "description": "School role"})
    assert "teaching & education" in job["categories"] and job["score"] > 0


def test_deadline_status_open_and_expired():
    from datetime import datetime, timedelta, timezone
    future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    past = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    assert radar.enrich({"title": "Teacher", "deadline": future})["deadline_status"] == "open"
    assert radar.enrich({"title": "Teacher", "deadline": past})["deadline_status"] == "possibly_closed"


def test_rss_parser_maps_fields_and_country_scope():
    xml = b'''<?xml version="1.0"?><rss version="2.0"><channel><item><title>English Teacher</title><link>https://example.org/jobs/english-teacher</link><guid>job-123</guid><category>Education / Teaching</category><pubDate>Wed, 02 Dec 2026 12:00:00 GMT</pubDate><description>Teach English in Nairobi.</description></item></channel></rss>'''
    job = radar._parse_rss(xml, {"name": "MyJobMag Kenya", "country_code": "KE"})[0]
    assert job["title"] == "English Teacher" and job["source_id"] == "job-123"
    assert radar.enrich(job)["kenya_eligibility"] == "eligible"


def test_rss_parser_skips_items_without_links():
    assert radar._parse_rss(b"<rss><channel><item><title>Missing link</title></item></channel></rss>", {"name": "Test"}) == []


def test_ajiraplex_normalisation_preserves_attribution_and_url():
    source = {"name": "AjiraPlex Kenya"}
    item = {"id": "abc-123", "title": "English Teacher", "company": "Example School", "country": "KE",
            "locationLabel": "Kiambu, Kenya", "summary": "Teach English", "publishedAt": "2026-12-01T08:00:00Z",
            "deadline": "2026-12-31T20:59:59Z", "canonicalUrl": "https://www.ajiraplex.com/jobs/example",
            "url": "https://www.ajiraplex.com/jobs/example?utm_source=kenya-opportunity-radar",
            "category": "Education", "employmentType": "FULL_TIME", "experienceLevel": "Entry level", "remote": False}
    job = radar._normalise_ajiraplex(item, source)
    assert job["source_id"] == "abc-123" and job["canonical_url"] == "https://www.ajiraplex.com/jobs/example"
    assert job["url"].endswith("utm_source=kenya-opportunity-radar") and "AjiraPlex" in job["attribution"]
    assert radar.enrich(job)["kenya_eligibility"] == "eligible"


def test_rss_source_fetch_uses_xml_parser(monkeypatch):
    class Response:
        content = b"<rss><channel><item><title>Teacher</title><link>https://example.org/t</link></item></channel></rss>"
        def raise_for_status(self):
            pass
    monkeypatch.setattr(radar, "_get", lambda url: Response())
    jobs = radar.fetch({"name": "Test RSS", "type": "rss", "url": "https://example.org/feed", "country_code": "KE"})
    assert len(jobs) == 1 and jobs[0]["country_code"] == "KE"


def test_dedupe_keeps_distinct_query_job_ids():
    assert radar._dedupe_key({"url": "https://x.test/job?id=1"}) != radar._dedupe_key({"url": "https://x.test/job?id=2"})



def test_selection_keeps_unknown_and_restricted_eligibility():
    jobs = radar.select_open_jobs([
        {"title": "Remote designer", "description": "Work anywhere", "url": "https://x.test/1"},
        {"title": "US-only analyst", "description": "Must be based in the United States", "url": "https://x.test/2"},
        {"title": "Kenya teacher", "location": "Nairobi, Kenya", "url": "https://x.test/3"},
    ])
    assert len(jobs) == 3
    assert {job["kenya_eligibility"] for job in jobs} == {"unknown", "not_eligible", "eligible"}


def test_selection_is_not_capped_at_twenty_or_keyword_filtered():
    raw = [
        {"title": f"Unusual role {i}", "description": "No matching keyword", "url": f"https://x.test/{i}"}
        for i in range(35)
    ]
    assert len(radar.select_open_jobs(raw)) == 35


def test_selection_excludes_expired_deadlines_but_keeps_missing_deadlines():
    from datetime import datetime, timedelta, timezone
    expired = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    jobs = radar.select_open_jobs([
        {"title": "Expired role", "deadline": expired, "url": "https://x.test/old"},
        {"title": "No deadline role", "url": "https://x.test/no-date"},
    ])
    assert len(jobs) == 1 and jobs[0]["title"] == "No deadline role"
