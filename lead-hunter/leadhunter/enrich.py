"""Find direct contact routes for a lead: emails and socials on the company's own site.

Only reads public pages a business publishes for contact (home, contact, about,
careers). It never guesses addresses and never touches personal social profiles.
"""
from __future__ import annotations

import re
import urllib.parse as up

from . import net
from .text import find_emails, find_socials

PATHS = ["", "/contact", "/contact-us", "/about", "/careers"]
_URL = re.compile(r"https?://[A-Za-z0-9.-]+\.[a-z]{2,}[^\s)\]>\"']*")
_ATS = re.compile(r"himalayas|workable|greenhouse|lever\.co|ashbyhq|linkedin|indeed|glassdoor|google|youtube|"
                  r"instagram|tiktok|facebook|twitter|x\.com|calendly|typeform|tally\.so|loom\.com|vimeo|drive\.|bit\.ly")


def _domain(url: str) -> str:
    try:
        return up.urlparse(url).netloc.lower().removeprefix("www.")
    except Exception:
        return ""


def enrich(lead: dict, max_pages: int = 4) -> dict:
    site = lead.get("company_url") or ""
    if "himalayas.app/companies" in site:
        # Himalayas company pages are bot-protected: take the first company link in the posting instead
        site = next((u for u in _URL.findall(lead.get("description", "")) if not _ATS.search(u)), "")
        lead["company_url"] = site
    emails = list(lead.get("emails") or []) + find_emails(lead.get("description", ""))
    socials = dict(lead.get("socials") or {})
    socials.update({k: v for k, v in find_socials(lead.get("description", "")).items() if k not in socials})
    contact_page = ""
    if site.startswith("http"):
        root = f"{up.urlparse(site).scheme}://{up.urlparse(site).netloc}"
        dom = _domain(root)
        for p in PATHS[:max_pages]:
            try:
                r = net.get(root + p, timeout=10, tries=1)
            except Exception:
                continue
            if r.status_code != 200 or "text/html" not in r.headers.get("content-type", ""):
                continue
            html = r.text[:600_000]
            mailtos = re.findall(r"mailto:([^\"'?>\s]+)", html, re.I)
            emails += find_emails(" ".join(up.unquote(m) for m in mailtos) + " " + html, dom)
            for k, v in find_socials(html).items():
                socials.setdefault(k, v)
            if p in ("/contact", "/contact-us") and not contact_page:
                contact_page = root + p
            if len(set(emails)) >= 3 and len(socials) >= 2:
                break
        emails = find_emails(" ".join(emails), dom)
    else:
        emails = find_emails(" ".join(emails))
    lead["emails"] = emails
    lead["socials"] = socials
    lead["contact_page"] = contact_page
    q = up.quote(f"{lead['company']} founder OR \"head of marketing\" OR \"content lead\"")
    lead["find_people"] = f"https://www.linkedin.com/search/results/people/?keywords={q}"
    return lead
