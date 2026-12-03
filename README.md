# Kenya Opportunity Radar 🇰🇪

A free-first Python job discovery tool focused on opportunities relevant to applicants in Kenya.

## Features
- Collects listings from public Arbeitnow and Remote OK JSON APIs, plus AjiraPlex public JSON partner feed.
- Prioritises teaching/education, NGO/youth programmes, AI training/data annotation, school operations, and remote online work.
- Applies transparent skill/category scoring and deduplicates by stable source ID (AjiraPlex) or URL.
- Exports CSV and JSON.
- Labels Kenya eligibility as eligible, not_eligible, or unknown. A generic remote label is never treated as proof that Kenyan applicants are accepted.
- GitHub Actions runs Monday, Wednesday and Friday at 08:00 East Africa Time (05:00 UTC).

## AjiraPlex Public JSON Partner Feed

This project uses AjiraPlex's documented public JSON partner feed.

### Feed URL
```
https://www.ajiraplex.com/partners/jobs/feed.json?country=KE&limit=50&page=1&title=Jobs%20in%20Kenya&theme=teal&partner=kenya-opportunity-radar
```

### Response fields
- **Page metadata**: version, publisher, site, attribution, total, page, limit, next, jobs
- **Job fields**: id, title, company, category, location, country, employmentType, experienceLevel, remote, publishedAt, deadline, summary, canonicalUrl, url, locationLabel

### Pagination
- The feed supports pagination via the `next` field.
- The radar scans up to five pages per run to respect the partner documentation recommendation.

### Stable IDs & Deduplication
- Each AjiraPlex job carries a stable `id` field. The radar uses this ID as the primary deduplication key (prefixed by source name), ensuring consistent deduplication across repeated scans.

### Publication and Deadline Fields
- `publishedAt` and `deadline` are parsed and stored.
- The deadline parser flags missing deadlines as `unknown` and parsed expired deadlines as `possibly_closed`.
- Jobs with `possibly_closed` deadlines are excluded from the final output.

### Published/Approved/Open Vacancies
- The AjiraPlex feed documentation states that only published, approved, and open vacancies are included in responses.

### Attribution
- The supplied AjiraPlex job URL (which includes partner UTM parameters) is preserved as the primary job link.
- The `canonicalUrl` field is preserved separately.
- **Visible attribution is required whenever those jobs are displayed externally.** Each AjiraPlex record carries the attribution metadata: *"Jobs supplied by AjiraPlex. Link each item to its AjiraPlex URL."*

### Polling Frequency
- AjiraPlex feed documentation recommends polling no more often than every five minutes.
- The M/W/F scan schedule complies with this guidance.

### Exclusions
- Dev Global Jobs are excluded due to non-commercial-only free-use terms.

### Eligibility Notes
- Other remote sources (Arbeitnow, Remote OK) may still have unknown Kenya eligibility since their feeds lack structured location metadata.

## Run locally
Requires Python 3.10+.
```bash
git clone https://github.com/dani-ejoe/kenya-opportunity-radar.git
cd kenya-opportunity-radar
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python radar.py
```

## Eligibility
- **eligible**: advert mentions Kenya or a Kenyan location. Still confirm work authorisation.
- **not_eligible**: current simple rules detect a restriction naming another country.
- **unknown**: no reliable location statement detected. Manually check hiring country, residency, work authorisation, timezone and location rules.

These are heuristic signals, not legal determinations. Always open the original advert and confirm it is still open. Sources can change format or availability.

## Results
GitHub Actions uploads CSV/JSON as an artifact after each successful scan. Artifacts are retained for 14 days.

## Roadmap
- [x] Public API collection
- [x] Kenya eligibility flags and transparent scoring
- [x] Deduplication and CSV/JSON export
- [x] Tests and scheduled workflow
- [x] AjiraPlex public JSON partner feed integration
- [ ] More verified Kenya-focused sources
- [ ] Optional Telegram notifications
- [ ] Closing-date detection and dashboard

MIT License.
