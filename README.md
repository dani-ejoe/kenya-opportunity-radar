# Kenya Opportunity Radar 🇰🇪

A free-first Python job discovery tool focused on opportunities relevant to applicants in Kenya.

## Sources

- **AjiraPlex Kenya**: public JSON partner feed with stable job IDs, structured country, publication and deadline fields. AjiraPlex attribution and supplied job links are preserved.
- **MyJobMag Kenya**: the publisher's public detailed RSS feed for Kenya vacancies. Job links, categories, descriptions and publication dates are retained. The source is explicitly scoped to Kenya.
- **Arbeitnow**: public job-board JSON API. Location eligibility is assessed from available listing text and may remain unknown.
- **Remote OK**: public job-board JSON API. A generic remote label is not treated as proof that Kenyan applicants are accepted.

## Features

- Prioritises teaching/education, NGO/youth programmes, AI training/data annotation, school operations, and remote online work.
- Applies transparent category and skill scoring.
- Deduplicates using stable source IDs when available, otherwise job URLs.
- Exports CSV and JSON.
- Labels Kenya eligibility as `eligible`, `not_eligible`, or `unknown`.
- Parses closing dates when a source provides them and excludes listings with clearly expired deadlines.
- GitHub Actions runs Monday, Wednesday and Friday at 08:00 East Africa Time (05:00 UTC).

## Run locally

Requires Python 3.10+.

```bash
git clone https://github.com/dani-ejoe/kenya-opportunity-radar.git
cd kenya-opportunity-radar
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python radar.py
```

## Eligibility interpretation

- **eligible**: a structured source field identifies Kenya, or the listing mentions Kenya or a Kenyan location. This is a geographic signal, not a legal guarantee.
- **not_eligible**: current rules detect a clear restriction naming another country.
- **unknown**: the available evidence is insufficient. Manually check hiring country, residency, work authorisation, timezone and location restrictions.

For remote roles, always confirm that the employer accepts applicants living in Kenya. Check the original advert before applying; listings can close or change after a feed update. Date parsing is heuristic, and missing or unrecognised deadlines are not treated as proof that a job is open.

## Attribution and source use

The radar preserves source URLs and attribution text supplied by feeds. When displaying or redistributing results, retain the source attribution and link to the original listing. Respect each publisher's terms, feed guidance and rate limits. Do not scrape pages behind logins or paywalls.

## Results

GitHub Actions uploads CSV/JSON as an artifact after each successful scan. Artifacts are retained for 14 days.

## Roadmap

- [x] Public JSON and RSS source collection
- [x] Kenya eligibility flags and transparent scoring
- [x] Deadline parsing and expired-deadline filtering
- [x] Deduplication and CSV/JSON export
- [x] Automated tests and scheduled workflow
- [ ] More verified Kenya-focused sources
- [ ] Optional Telegram notifications
- [ ] Ranked web dashboard and saved search profiles

MIT License.
