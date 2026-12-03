# Kenya Opportunity Radar 🇰🇪

A free-first Python job discovery tool focused on opportunities relevant to applicants in Kenya.

## Features
- Collects listings from public Arbeitnow and Remote OK JSON APIs.
- Prioritises teaching/education, NGO/youth programmes, AI training/data annotation, school operations, and remote online work.
- Applies transparent skill/category scoring and deduplicates by URL.
- Exports CSV and JSON.
- Labels Kenya eligibility as eligible, not_eligible, or unknown. A generic remote label is never treated as proof that Kenyan applicants are accepted.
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

## Eligibility
- eligible: advert mentions Kenya or a Kenyan location. Still confirm work authorisation.
- not_eligible: current simple rules detect a restriction naming another country.
- unknown: no reliable location statement detected. Manually check hiring country, residency, work authorisation, timezone and location rules.

These are heuristic signals, not legal determinations. Always open the original advert and confirm it is still open. Sources can change format or availability.

## Results
GitHub Actions uploads CSV/JSON as an artifact after each successful scan. Artifacts are retained for 14 days.

## Roadmap
- [x] Public API collection
- [x] Kenya eligibility flags and transparent scoring
- [x] Deduplication and CSV/JSON export
- [x] Tests and scheduled workflow
- [ ] More verified Kenya-focused sources
- [ ] Optional Telegram notifications
- [ ] Closing-date detection and dashboard

MIT License.
