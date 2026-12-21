import datetime as dt
import json,re,subprocess,urllib.request
from zoneinfo import ZoneInfo
from collections import Counter

def collect(config):
    login=config["username"]
    if not re.fullmatch(r"[a-zA-Z0-9-]+",login):
        raise ValueError("Invalid user")
    today=dt.datetime.now(ZoneInfo(config["timezone"])).date()
    raw=subprocess.check_output(["gh","api","--hostname","github.com","--paginate","--slurp",f"users/{login}/repos?type=owner&per_page=100"])
    repos=[item for page in json.loads(raw) for item in page if not item["private"] and not item["archived"]]
    langs=Counter(r["language"] for r in repos if r["language"])
    url=f"https://github.com/users/{login}/contributions"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"GitHub-Profile-Refresh"}),timeout=30) as res:
        text=res.read().decode()
    days=dict((i,d) for d,i in re.findall(r'data-date="([\d-]+)"[^>]* id="([^"]+)"',text))
    entries=re.findall(r'<tool-tip[^>]* for="([^"]+)"[^>]*>\s*([\d,]+|No) contribution',text)
    totals={days[i]:0 if c=="No" else int(c.replace(",","")) for i,c in entries if i in days}
    if len(totals)<350:
        raise ValueError("GitHub contribution data incomplete")
    counts={str(today-dt.timedelta(days=i)):totals.get(str(today-dt.timedelta(days=i)),0) for i in range(364,-1,-1)}
    run=best=0
    for v in counts.values():
        run=run+1 if v else 0
        best=max(run,best)
    end=today if counts.get(str(today)) else today-dt.timedelta(days=1)
    current=0
    while counts.get(str(end),0):
        current+=1
        end-=dt.timedelta(days=1)
    return dict(username=login,timezone=config["timezone"],date=str(today),source="GitHub public contribution calendar",
        projects=len(repos),stars=sum(p["stargazers_count"] for p in repos),forks=sum(p["forks_count"] for p in repos),
        languages=dict(sorted(langs.items(),key=lambda x:(-x[1],x[0]))),daily=counts,current_streak=current,longest_streak=best,
        active_days=sum(v>0 for v in counts.values()),events=sum(counts.values()))
