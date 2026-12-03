import argparse, csv, json, re, sqlite3
from pathlib import Path
import requests

SKILLS = ["english", "literature", "teaching", "education", "youth", "mentorship", "research", "data annotation", "computer", "school"]
CATEGORIES = {
 "teaching & education": ["teacher","teaching","education","school","tutor","curriculum","english","literature"],
 "NGO & youth programmes": ["ngo","youth","community","mentor","wellbeing","humanitarian","child protection"],
 "AI training & data annotation": ["data annotation","annotator","ai trainer","ai training","llm","machine learning","data labeling"],
 "school administration & operations": ["school administrator","school operations","school management","admissions","education operations"],
 "remote online jobs": ["virtual assistant","customer support","content moderator","research assistant","remote"]
}
KENYA = [r"\bkenya\b",r"\bnairobi\b",r"\bkiambu\b",r"\bruiru\b",r"\bmombasa\b",r"\bkisumu\b",r"\bnakuru\b"]
EXCLUDED = [r"only.{0,30}(?:us|united states|uk|canada)",r"must be based in.{0,30}(?:us|united states|uk|canada)",r"residents of.{0,30}(?:us|united states|uk|canada)"]

def fetch(source):
    response=requests.get(source["url"],headers={"User-Agent":"KenyaOpportunityRadar/0.1"},timeout=25)
    response.raise_for_status()
    data=response.json()
    if source["type"]=="arbeitnow": items=data.get("data",[])
    elif source["type"]=="remoteok": items=data[1:] if isinstance(data,list) else []
    else: raise ValueError("Unsupported source: "+source["type"])
    jobs=[]
    for x in items:
        title=str(x.get("title") or "").strip()
        url=str(x.get("url") or x.get("apply_url") or "").strip()
        if not title or not url: continue
        jobs.append({"title":title,"company":x.get("company") or x.get("company_name") or "Not listed","url":url,"location":x.get("location") or x.get("candidate_required_location") or "","description":str(x.get("description") or x.get("tags") or "")[:12000],"source":source["name"],"posted_at":str(x.get("created_at") or x.get("date") or "")})
    return jobs

def enrich(job):
    text=" ".join(str(job.get(k,"")) for k in ("title","location","description")).lower()
    job["categories"]=[c for c,terms in CATEGORIES.items() if any(t in text for t in terms)] or ["other"]
    kenya=any(re.search(p,text,re.I) for p in KENYA)
    blocked=any(re.search(p,text,re.I) for p in EXCLUDED)
    if blocked and not kenya:
        job["kenya_eligibility"]="not_eligible"; job["eligibility_evidence"]="A country restriction naming another country was detected. Verify the complete advert."
    elif kenya:
        job["kenya_eligibility"]="eligible"; job["eligibility_evidence"]="Kenya or a Kenyan location is mentioned. Confirm work authorisation with the employer."
    else:
        job["kenya_eligibility"]="unknown"; job["eligibility_evidence"]="No clear Kenya eligibility statement detected. Check hiring country, residency, work authorisation, timezone and location restrictions."
    job["remote_status"]="remote" if any(t in text for t in ("remote","work from home","distributed")) else "unspecified"
    matches=[s for s in SKILLS if s in text]
    priority=max([5 if c=="teaching & education" else 4 if c=="NGO & youth programmes" else 3 if c=="AI training & data annotation" else 2 if c=="school administration & operations" else 1 for c in job["categories"]],default=0)
    job["matched_skills"]=matches
    job["score"]=max(0,min(100,min(60,len(matches)*10)+priority*5+(10 if job["kenya_eligibility"]=="eligible" else -30 if job["kenya_eligibility"]=="not_eligible" else 0)))
    return job

def run(config_path="config.json"):
    config=json.loads(Path(config_path).read_text(encoding="utf-8"))
    jobs=[]; errors=[]
    for source in config["sources"]:
        try: jobs.extend(fetch(source))
        except (requests.RequestException,ValueError,KeyError,TypeError) as e: errors.append(f'{source["name"]}: {e}')
    terms=[x.lower() for x in config["keywords"]]
    selected=[]
    for raw in jobs:
        j=enrich(raw)
        hay=" ".join(str(j.get(k,"")) for k in ("title","description","location")).lower()
        if any(t in hay for t in terms) or j["kenya_eligibility"]=="eligible": selected.append(j)
    unique={j["url"]:j for j in selected}
    selected=sorted(unique.values(),key=lambda j:(j["score"],j["posted_at"]),reverse=True)[:int(config.get("max_results",20))]
    Path("data").mkdir(exist_ok=True); Path("outputs").mkdir(exist_ok=True)
    with sqlite3.connect("data/radar.sqlite3") as db:
        db.execute("CREATE TABLE IF NOT EXISTS jobs(url TEXT PRIMARY KEY,payload TEXT NOT NULL)")
        for j in selected: db.execute("INSERT OR IGNORE INTO jobs VALUES(?,?)",(j["url"],json.dumps(j)))
    Path("outputs/opportunities.json").write_text(json.dumps(selected,indent=2,ensure_ascii=False),encoding="utf-8")
    fields=["score","title","company","categories","location","remote_status","kenya_eligibility","eligibility_evidence","posted_at","source","url","matched_skills"]
    with open("outputs/opportunities.csv","w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader()
        for j in selected:
            row=dict(j); row["categories"]="; ".join(j["categories"]); row["matched_skills"]="; ".join(j["matched_skills"]); w.writerow(row)
    print(f"Fetched {len(jobs)} | Relevant {len(selected)}")
    for e in errors: print("WARNING:",e)
    return selected

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--config",default="config.json"); run(p.parse_args().config)
