import argparse, csv, json, re, sqlite3
from datetime import datetime, timezone
from pathlib import Path
import requests

SKILLS = ["english","literature","teaching","education","youth","mentorship","research","data annotation","computer","school","classroom","curriculum","programme coordination","administration"]
CATEGORIES = {
 "teaching & education": ["teacher","teaching","education","school","tutor","curriculum","english","literature","learning","classroom"],
 "NGO & youth programmes": ["ngo","youth","community","mentor","wellbeing","humanitarian","child protection","programme assistant","project assistant"],
 "AI training & data annotation": ["data annotation","annotator","ai trainer","ai training","llm","machine learning","data labeling"],
 "school administration & operations": ["school administrator","school operations","school management","admissions","education operations","school system"],
 "remote online jobs": ["virtual assistant","customer support","content moderator","research assistant","remote"]
}
KENYA = [r"\bkenya\b",r"\bnairobi\b",r"\bkiambu\b",r"\bruiru\b",r"\bmombasa\b",r"\bkisumu\b",r"\bnakuru\b"]
EXCLUDED = [r"only.{0,30}(?:us|united states|uk|canada)",r"must be based in.{0,30}(?:us|united states|uk|canada)",r"residents of.{0,30}(?:us|united states|uk|canada)"]
HEADERS={"User-Agent":"KenyaOpportunityRadar/0.2 (+https://github.com/dani-ejoe/kenya-opportunity-radar)"}

def _request_json(url):
    response=requests.get(url,headers=HEADERS,timeout=25)
    response.raise_for_status()
    return response.json()

def _date_value(value):
    if not value: return None
    try:
        parsed=datetime.fromisoformat(str(value).replace("Z","+00:00"))
        if parsed.tzinfo is None: parsed=parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError,ValueError):
        return None

def _normalise_ajiraplex(item, source):
    title=str(item.get("title") or "").strip()
    job_url=str(item.get("url") or item.get("canonicalUrl") or "").strip()
    if not title or not job_url: return None
    return {
      "title":title,"company":item.get("company") or "Not listed","url":job_url,
      "canonical_url":item.get("canonicalUrl") or job_url,
      "location":item.get("locationLabel") or item.get("location") or "",
      "country_code":item.get("country") or "",
      "description":str(item.get("summary") or "")[:12000],
      "source":source["name"],"source_id":str(item.get("id") or ""),
      "source_category":item.get("category") or "",
      "employment_type":item.get("employmentType") or "",
      "experience_level":item.get("experienceLevel") or "",
      "remote":bool(item.get("remote",False)),
      "posted_at":str(item.get("publishedAt") or ""),
      "deadline":str(item.get("deadline") or ""),
      "attribution":"Jobs supplied by AjiraPlex. Link each item to its AjiraPlex URL."
    }

def fetch(source):
    kind=source["type"]
    if kind=="ajiraplex":
        jobs=[]; next_url=source["url"]; seen_pages=set()
        for _ in range(5):
            if not next_url or next_url in seen_pages: break
            seen_pages.add(next_url)
            data=_request_json(next_url)
            if not isinstance(data,dict) or not isinstance(data.get("jobs"),list):
                raise ValueError("AjiraPlex response did not contain a jobs array")
            for item in data["jobs"]:
                job=_normalise_ajiraplex(item,source)
                if job: jobs.append(job)
            next_url=data.get("next")
        return jobs
    data=_request_json(source["url"])
    if kind=="arbeitnow": items=data.get("data",[]) if isinstance(data,dict) else []
    elif kind=="remoteok": items=data[1:] if isinstance(data,list) else []
    else: raise ValueError("Unsupported source: "+kind)
    jobs=[]
    for item in items:
        title=str(item.get("title") or "").strip()
        url=str(item.get("url") or item.get("apply_url") or "").strip()
        if not title or not url: continue
        jobs.append({"title":title,"company":item.get("company") or item.get("company_name") or "Not listed","url":url,"location":item.get("location") or item.get("candidate_required_location") or "","description":str(item.get("description") or item.get("tags") or "")[:12000],"source":source["name"],"posted_at":str(item.get("created_at") or item.get("date") or ""),"deadline":""})
    return jobs

def enrich(job):
    text=" ".join(str(job.get(k,"")) for k in ("title","location","description","source_category")).lower()
    job["categories"]=[category for category,terms in CATEGORIES.items() if any(term in text for term in terms)] or ["other"]
    kenya=job.get("country_code","").upper()=="KE" or any(re.search(pattern,text,re.I) for pattern in KENYA)
    blocked=any(re.search(pattern,text,re.I) for pattern in EXCLUDED)
    if blocked and not kenya:
 job["kenya_eligibility"]="not_eligible"
 job["eligibility_evidence"]="A country restriction naming another country was detected. Verify the complete advert."
    elif kenya:
 job["kenya_eligibility"]="eligible"
 job["eligibility_evidence"]="The listing identifies Kenya or a Kenyan location. Confirm any role-specific work-authorisation requirements."
    else:
 job["kenya_eligibility"]="unknown"
 job["eligibility_evidence"]="No clear Kenya eligibility statement detected. Check hiring country, residency, work authorisation, timezone and location restrictions."
 is_remote=job.get("remote") is True or any(term in text for term in ("remote","work from home","distributed"))
 job["remote_status"]="remote" if is_remote else "onsite_or_unspecified"
 deadline=_date_value(job.get("deadline"))
 job["deadline_status"]="unknown" if not job.get("deadline") else ("open" if deadline and deadline>=datetime.now(timezone.utc) else "possibly_closed")
 matches=[skill for skill in SKILLS if skill in text]
 priority=max([5 if c=="teaching & education" else 4 if c=="NGO & youth programmes" else 3 if c=="AI training & data annotation" else 2 if c=="school administration & operations" else 1 for c in job["categories"]],default=0)
 job["matched_skills"]=matches
 job["score"]=max(0,min(100,min(60,len(matches)*8)+priority*5+(10 if job["kenya_eligibility"]=="eligible" else -30 if job["kenya_eligibility"]=="not_eligible" else 0)))
    return job

def run(config_path="config.json"):
 config=json.loads(Path(config_path).read_text(encoding="utf-8"))
 raw=[]; errors=[]
    for source in config["sources"]:
        try: raw.extend(fetch(source))
        except (requests.RequestException,ValueError,KeyError,TypeError) as error: errors.append(f'{source["name"]}: {error}')
 terms=[term.lower() for term in config["keywords"]]
 selected=[]
    for item in raw:
 job=enrich(item)
 haystack=" ".join(str(job.get(key,"")) for key in ("title","description","location","source_category")).lower()
        if any(term in haystack for term in terms) or job["kenya_eligibility"]=="eligible":
            if job["deadline_status"]!="possibly_closed": selected.append(job)
 unique={ (f'{job["source"]}:{job["source_id"]}' if job.get("source_id") else job["url"]):job for job in selected}
 selected=sorted(unique.values(),key=lambda job:(job["score"],job.get("posted_at","")),reverse=True)[:int(config.get("max_results",20))]
    Path("data").mkdir(exist_ok=True); Path("outputs").mkdir(exist_ok=True)
    with sqlite3.connect("data/radar.sqlite3") as db:
 db.execute("CREATE TABLE IF NOT EXISTS jobs (dedupe_key TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        for job in selected:
 key=f'{job["source"]}:{job["source_id"]}' if job.get("source_id") else job["url"]
 db.execute("INSERT OR IGNORE INTO jobs VALUES (?,?)",(key,json.dumps(job,ensure_ascii=False)))
    Path("outputs/opportunities.json").write_text(json.dumps(selected,indent=2,ensure_ascii=False),encoding="utf-8")
 fields=["score","title","company","categories","location","remote_status","kenya_eligibility","eligibility_evidence","deadline_status","deadline","employment_type","experience_level","posted_at","source","source_id","source_category","attribution","url","canonical_url","matched_skills"]
    with open("outputs/opportunities.csv","w",newline="",encoding="utf-8") as handle:
 writer=csv.DictWriter(handle,fieldnames=fields,extrasaction="ignore"); writer.writeheader()
        for job in selected:
 row=dict(job)
            for key in ("categories","matched_skills"): row[key]="; ".join(job.get(key,[]))
 writer.writerow(row)
    print(f"Fetched: {len(raw)} | Relevant/open: {len(selected)}")
    for error in errors: print("WARNING:",error)
    return selected

if __name__=="__main__":
 parser=argparse.ArgumentParser(); parser.add_argument("--config",default="config.json"); run(parser.parse_args().config)
