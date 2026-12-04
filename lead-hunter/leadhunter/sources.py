"""Lead sources. Each returns a list of normalised lead dicts.

Only sources where a company posts directly (its own ATS page, a hiring thread
it wrote) are used. Freelance marketplaces (Upwork, Fiverr, Freelancer, PPH,
OnlineJobs.ph) are deliberately excluded: no bidding wars.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import xml.etree.ElementTree as ET

from . import net
from .text import first_sentence, parse_pay, pay_from_range, strip_html

TITLE_RX = re.compile(
    r"video|\breels?\b|short[- ]?form|motion (design|graphic)|motion designer|content (creator|producer)|"
    r"post[- ]?production|youtube|tiktok|\bugc\b|multimedia|social (media )?editor|creative producer",
    re.I,
)
MARKETPLACES = re.compile(r"upwork|fiverr|freelancer\.(com|in)|peopleperhour|onlinejobs\.ph|guru\.com|toptal", re.I)


def _lead(**kw) -> dict:
    base = dict(source="", title="", company="", company_url="", url="", apply_url="", location="",
                remote=None, employment="", posted="", pay=None, description="", company_blurb="",
                emails=[], socials={}, people=[])
    base.update(kw)
    return base


def _iso(ts) -> str:
    if ts is None or ts == "":
        return ""
    if isinstance(ts, (int, float)):
        if ts > 1e11:
            ts /= 1000
        return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat()
    return str(ts)


def _warn(name, e):
    print(f"[source:{name}] skipped: {e}", file=sys.stderr)


# ---------------- Workable (jobs.workable.com public search) ----------------
def workable(queries: list[str], pages: int = 2, detail_limit: int = 40) -> list[dict]:
    out, seen = [], set()
    for q in queries:
        token = None
        for _ in range(pages):
            params = {"query": q}
            if token:
                params["pageToken"] = token
            try:
                d = net.get_json("https://jobs.workable.com/api/v1/jobs", params=params)
            except Exception as e:
                _warn("workable", e)
                break
            for j in d.get("jobs", []):
                if j["id"] in seen or not TITLE_RX.search(j.get("title", "")):
                    continue
                seen.add(j["id"])
                c = j.get("company") or {}
                loc = j.get("location") or {}
                out.append(_lead(
                    source="workable", id=j["id"], title=j.get("title", ""), company=c.get("title", ""),
                    company_url=c.get("website") or "", url=j.get("url", ""), apply_url=j.get("url", ""),
                    location=", ".join(j.get("locations") or []) or loc.get("countryName", ""),
                    country=loc.get("countryName", ""),
                    remote=(j.get("workplace") == "remote"), employment=j.get("employmentType", ""),
                    posted=j.get("created", ""), description=strip_html(j.get("description")),
                    company_blurb=strip_html(c.get("description")),
                ))
            token = d.get("nextPageToken")
            if not token:
                break
    # full description + salary for the most recent ones
    out.sort(key=lambda x: x["posted"], reverse=True)
    for lead in out[:detail_limit]:
        try:
            j = net.get_json(f"https://jobs.workable.com/api/v1/jobs/{lead['id']}")
            lead["description"] = strip_html(" ".join(filter(None, [j.get("description"), j.get("requirementsSection"), j.get("benefitsSection")])))
            lead["pay"] = pay_from_range(j.get("salaryFrom"), j.get("salaryTo"), j.get("salaryCurrencyIsoCode"), j.get("salaryFrequency")) or parse_pay(lead["description"])
            if j.get("linkoutUrl"):
                lead["apply_url"] = j["linkoutUrl"]
        except Exception as e:
            _warn("workable-detail", e)
    return out


# ---------------- Himalayas ----------------
def himalayas(queries: list[str]) -> list[dict]:
    out, seen = [], set()
    for q in queries:
        try:
            d = net.get_json("https://himalayas.app/jobs/api/search", params={"q": q})
        except Exception as e:
            _warn("himalayas", e)
            continue
        for j in d.get("jobs", []):
            if j.get("guid") in seen or not TITLE_RX.search(j.get("title", "")):
                continue
            seen.add(j.get("guid"))
            desc = strip_html(j.get("description"))
            out.append(_lead(
                source="himalayas", title=j.get("title", ""), company=j.get("companyName", ""),
                company_url=f"https://himalayas.app/companies/{j.get('companySlug')}",
                url=j.get("applicationLink", ""), apply_url=j.get("applicationLink", ""),
                location=", ".join(j.get("locationRestrictions") or []) or "Worldwide", remote=True,
                employment=j.get("employmentType", ""), posted=_iso(j.get("pubDate")),
                pay=pay_from_range(j.get("minSalary"), j.get("maxSalary"), j.get("currency"), j.get("salaryPeriod")) or parse_pay(desc),
                description=desc, company_blurb=j.get("excerpt", ""),
            ))
    return out


# ---------------- Hacker News "Who is hiring?" ----------------
HN_RX = re.compile(r"video (editor|producer|creator|content)|motion design|content creator|short[- ]form|youtube|creator", re.I)


def hn_who_is_hiring() -> list[dict]:
    try:
        stories = net.get_json("https://hn.algolia.com/api/v1/search_by_date",
                               params={"tags": "story,author_whoishiring", "hitsPerPage": 6})["hits"]
    except Exception as e:
        _warn("hn", e)
        return []
    out = []
    for s in stories:
        if "who is hiring" not in s["title"].lower():
            continue
        for term in ["video", "creator", "content"]:
            try:
                hits = net.get_json("https://hn.algolia.com/api/v1/search",
                                    params={"tags": f"comment,story_{s['objectID']}", "query": term, "hitsPerPage": 100})["hits"]
            except Exception as e:
                _warn("hn", e)
                continue
            for h in hits:
                t = strip_html(h.get("comment_text"))
                if not HN_RX.search(t) or any(o.get("id") == h["objectID"] for o in out):
                    continue
                head = t.split("|")
                out.append(_lead(
                    source="hn", id=h["objectID"], title=first_sentence(t, 120), company=head[0].strip()[:60],
                    url=f"https://news.ycombinator.com/item?id={h['objectID']}",
                    apply_url=f"https://news.ycombinator.com/item?id={h['objectID']}",
                    location=" | ".join(x.strip() for x in head[1:4])[:120], remote=bool(re.search(r"remote", t, re.I)),
                    posted=h.get("created_at", ""), pay=parse_pay(t), description=t,
                ))
        break  # newest thread only
    return out


# ---------------- Remotive / RemoteOK / Jobicy / WeWorkRemotely ----------------
def remotive() -> list[dict]:
    out = []
    for q in ["video editor", "video", "motion designer"]:
        try:
            d = net.get_json("https://remotive.com/api/remote-jobs", params={"search": q})
        except Exception as e:
            _warn("remotive", e)
            continue
        for j in d.get("jobs", []):
            if not TITLE_RX.search(j.get("title", "")) or any(o["url"] == j["url"] for o in out):
                continue
            desc = strip_html(j.get("description"))
            out.append(_lead(source="remotive", title=j["title"], company=j.get("company_name", ""), url=j["url"],
                             apply_url=j["url"], location=j.get("candidate_required_location", ""), remote=True,
                             employment=j.get("job_type", ""), posted=j.get("publication_date", ""),
                             pay=parse_pay(j.get("salary") or "") or parse_pay(desc), description=desc))
    return out


def remoteok() -> list[dict]:
    out = []
    for tag in ["video", "video-editor", "motion-design"]:
        try:
            d = net.get_json("https://remoteok.com/api", params={"tag": tag})
        except Exception as e:
            _warn("remoteok", e)
            continue
        for j in d[1:] if isinstance(d, list) else []:
            if not TITLE_RX.search(j.get("position", "")) or any(o["url"] == j.get("url") for o in out):
                continue
            desc = strip_html(j.get("description"))
            out.append(_lead(source="remoteok", title=j.get("position", ""), company=j.get("company", ""),
                             url=j.get("url", ""), apply_url=j.get("apply_url") or j.get("url", ""),
                             location=j.get("location", ""), remote=True, posted=j.get("date", ""),
                             pay=pay_from_range(j.get("salary_min"), j.get("salary_max"), "USD", "year") or parse_pay(desc),
                             description=desc))
    return out


def jobicy() -> list[dict]:
    out = []
    for tag in ["video editor", "video", "motion"]:
        try:
            d = net.get_json("https://jobicy.com/api/v2/remote-jobs", params={"count": 50, "tag": tag})
        except Exception as e:
            _warn("jobicy", e)
            continue
        for j in d.get("jobs", []):
            if not TITLE_RX.search(j.get("jobTitle", "")) or any(o["url"] == j.get("url") for o in out):
                continue
            desc = strip_html(j.get("jobDescription"))
            out.append(_lead(source="jobicy", title=j.get("jobTitle", ""), company=j.get("companyName", ""),
                             url=j.get("url", ""), apply_url=j.get("url", ""), location=j.get("jobGeo", ""), remote=True,
                             employment=", ".join(j.get("jobType") or []) if isinstance(j.get("jobType"), list) else str(j.get("jobType", "")),
                             posted=j.get("pubDate", ""), description=desc,
                             pay=pay_from_range(j.get("annualSalaryMin"), j.get("annualSalaryMax"), j.get("salaryCurrency"), "year") or parse_pay(desc)))
    return out


def weworkremotely() -> list[dict]:
    out = []
    for feed in ["remote-design-jobs", "remote-sales-and-marketing-jobs", "all-other-remote-jobs"]:
        try:
            root = ET.fromstring(net.get_text(f"https://weworkremotely.com/categories/{feed}.rss"))
        except Exception as e:
            _warn("wwr", e)
            continue
        for it in root.iter("item"):
            title = it.findtext("title") or ""
            if not TITLE_RX.search(title):
                continue
            company, _, role = title.partition(":")
            desc = strip_html(it.findtext("description"))
            out.append(_lead(source="weworkremotely", title=role.strip() or title, company=company.strip(),
                             url=it.findtext("link") or "", apply_url=it.findtext("link") or "",
                             location=it.findtext("region") or "", remote=True, posted=it.findtext("pubDate") or "",
                             pay=parse_pay(desc), description=desc))
    return out


# ---------------- Company ATS watchlist (Greenhouse / Ashby / Lever) ----------------
def ats_watchlist(watch: dict[str, list[str]]) -> list[dict]:
    out = []
    for slug in watch.get("greenhouse", []):
        try:
            d = net.get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", params={"content": "true"})
        except Exception as e:
            _warn(f"greenhouse:{slug}", e)
            continue
        for j in d.get("jobs", []):
            if not TITLE_RX.search(j.get("title", "")):
                continue
            desc = strip_html(j.get("content"))
            out.append(_lead(source="greenhouse", title=j["title"], company=j.get("company_name") or slug,
                             url=j.get("absolute_url", ""), apply_url=j.get("absolute_url", ""),
                             location=(j.get("location") or {}).get("name", ""), posted=j.get("first_published") or j.get("updated_at", ""),
                             pay=parse_pay(desc), description=desc))
    for slug in watch.get("ashby", []):
        try:
            d = net.get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}", params={"includeCompensation": "true"})
        except Exception as e:
            _warn(f"ashby:{slug}", e)
            continue
        for j in d.get("jobs", []):
            if not TITLE_RX.search(j.get("title", "")):
                continue
            desc = j.get("descriptionPlain") or strip_html(j.get("descriptionHtml"))
            comp = (j.get("compensation") or {}).get("compensationTierSummary") or ""
            out.append(_lead(source="ashby", title=j["title"], company=slug, url=j.get("jobUrl", ""),
                             apply_url=j.get("applyUrl") or j.get("jobUrl", ""), location=j.get("location", ""),
                             remote=j.get("isRemote"), employment=j.get("employmentType", ""), posted=j.get("publishedAt", ""),
                             pay=parse_pay(comp) or parse_pay(desc), description=desc))
    for slug in watch.get("lever", []):
        try:
            d = net.get_json(f"https://api.lever.co/v0/postings/{slug}", params={"mode": "json"})
        except Exception as e:
            _warn(f"lever:{slug}", e)
            continue
        for j in d if isinstance(d, list) else []:
            if not TITLE_RX.search(j.get("text", "")):
                continue
            cat = j.get("categories") or {}
            sr = j.get("salaryRange") or {}
            desc = j.get("descriptionPlain") or ""
            out.append(_lead(source="lever", title=j.get("text", ""), company=slug, url=j.get("hostedUrl", ""),
                             apply_url=j.get("applyUrl") or j.get("hostedUrl", ""), location=cat.get("location", ""),
                             employment=cat.get("commitment", ""), posted=_iso(j.get("createdAt")),
                             pay=pay_from_range(sr.get("min"), sr.get("max"), sr.get("currency"), sr.get("interval")) or parse_pay(desc),
                             description=desc))
    return out


def drop_marketplaces(leads: list[dict]) -> list[dict]:
    return [l for l in leads if not MARKETPLACES.search(" ".join([l.get("url", ""), l.get("apply_url", ""), l.get("company", "")]))]
