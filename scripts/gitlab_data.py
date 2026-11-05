import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

ROOT = "https://gitlab.com/api/v4"
RETRYABLE = {429, 500, 502, 503, 504}
ATTEMPTS = 4
MAX_WAIT = 120


def retry_delay(err, attempt):
    value = err.headers.get("Retry-After", "").strip() if err.headers else ""
    if value.isdecimal():
        return max(1, int(value))
    if value:
        try:
            return max(1, parsedate_to_datetime(value).timestamp() - time.time())
        except (TypeError, ValueError, OverflowError):
            pass
    return 60 if err.code == 429 else 2 ** attempt


def request(path, params=None):
    url = ROOT + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "GitLab-profile-assets/1.0"})
    if token := os.environ.get("GITLAB_TOKEN"):
        req.add_unredirected_header("Authorization", f"Bearer {token}")
    for attempt in range(ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=40) as reply:
                return json.load(reply), reply.headers
        except urllib.error.HTTPError as err:
            if err.code not in RETRYABLE or attempt == ATTEMPTS - 1:
                raise
            delay = retry_delay(err, attempt)
            if delay > MAX_WAIT:
                raise
            print(f"GitLab API returned HTTP {err.code} for {path}; retrying in {delay:.0f}s.", flush=True)
            err.close()
            time.sleep(delay)
        except (TimeoutError, urllib.error.URLError):
            if attempt == ATTEMPTS - 1:
                raise
            time.sleep(2 ** attempt)


def pages(path, params=None):
    query = dict(params or {}, per_page=100, page=1)
    seen = set()
    while True:
        data, headers = request(path, query)
        if not isinstance(data, list):
            raise ValueError(f"Expected a list from {path}")
        yield from data
        next_page = headers.get("X-Next-Page", "")
        if not next_page:
            break
        if next_page in seen:
            raise ValueError(f"Repeated pagination cursor from {path}")
        seen.add(next_page)
        query["page"] = int(next_page)


def visible(project, user):
    return (
        project.get("visibility") == "public"
        and project.get("namespace", {}).get("full_path", "").casefold() == user.casefold()
    )


def projects(config):
    user = config["username"]
    found = list(pages(f"/users/{urllib.parse.quote(user, safe='')}/projects"))
    if not found:
        print("Profile project list is private; using the public project registry.", flush=True)
        try:
            found = list(pages("/projects", {"search": user, "search_namespaces": "true"}))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
            print("Namespace search unavailable; using the configured project IDs.", flush=True)
    result = {p["id"]: p for p in found if visible(p, user)}
    for pid in sorted(set(config["projects"]) - result.keys()):
        try:
            project = request(f"/projects/{pid}")[0]
        except urllib.error.HTTPError as err:
            if err.code == 404:
                continue
            raise
        if visible(project, user):
            result[pid] = project
    if not result:
        raise ValueError("No public projects found; keeping the previous deployment")
    return [result[pid] for pid in sorted(result)]


def daily(events, user, today, zone):
    start = today - dt.timedelta(days=364)
    counts = {str(start + dt.timedelta(days=i)): 0 for i in range(365)}
    seen = set()
    for event in events:
        if event.get("author_username", "").casefold() != user.casefold():
            continue
        if event["id"] in seen:
            continue
        seen.add(event["id"])
        stamp = dt.datetime.fromisoformat(event["created_at"].replace("Z", "+00:00"))
        day = str(stamp.astimezone(zone).date())
        if day in counts:
            counts[day] += 1
    return counts


def streaks(counts, today):
    run = best = 0
    for day in sorted(counts):
        run = run + 1 if counts[day] else 0
        best = max(best, run)
    end = today if counts.get(str(today), 0) else today - dt.timedelta(days=1)
    current = 0
    while counts.get(str(end), 0):
        current += 1
        end -= dt.timedelta(days=1)
    return current, best


def collect(config, today=None):
    zone = ZoneInfo(config["timezone"])
    today = today or dt.datetime.now(zone).date()
    repos = projects(config)
    start = today - dt.timedelta(days=366)

    langs = Counter()
    events = []
    for project in repos:
        pid = project["id"]
        lang = request(f"/projects/{pid}/languages")[0]
        if not isinstance(lang, dict):
            raise ValueError(f"Invalid language data for project {pid}")
        items = list(pages(f"/projects/{pid}/events", {"after": str(start), "sort": "desc"}))
        print(f"Read {project['path_with_namespace']}: {len(items)} public events", flush=True)
        if lang:
            langs[max(lang, key=lang.get)] += 1
        events.extend(items)
    counts = daily(events, config["username"], today, zone)
    current, longest = streaks(counts, today)
    return {
        "username": config["username"],
        "timezone": config["timezone"],
        "date": str(today),
        "source": "GitLab public project events",
        "projects": len(repos),
        "stars": sum(p["star_count"] for p in repos),
        "forks": sum(p["forks_count"] for p in repos),
        "languages": dict(sorted(langs.items(), key=lambda p: (-p[1], p[0]))),
        "daily": counts,
        "current_streak": current,
        "longest_streak": longest,
        "active_days": sum(n > 0 for n in counts.values()),
        "events": sum(counts.values()),
    }
