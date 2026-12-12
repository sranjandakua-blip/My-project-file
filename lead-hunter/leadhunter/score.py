"""Score a lead against the capability profile: fit, pay, geography, freshness."""
from __future__ import annotations

import datetime as dt
import email.utils
import re

from .text import annualise

RECRUITER = re.compile(r"recruit|staffing|talent solutions|outsourc|microsourcing|pavago|hr studio|virtual assistant|remote va|\bva\b|manpower", re.I)
# Only freelance / contract work is wanted.
FREELANCEY = re.compile(r"freelanc|contract(or)?\b|per (video|reel|clip|short|edit|project)|project[- ]based|retainer|\bgig\b", re.I)
FULLTIME = re.compile(r"full[- ]time|permanent|\bemployee\b|\bw-?2\b|salaried", re.I)
EMPLOYEE_PERKS = re.compile(r"401\(?k|paid time off|\bpto\b|health insurance|medical, dental|parental leave|stock options|annual salary", re.I)
# Only short-form video work is wanted.
SHORT = re.compile(r"short[- ]?form|\breels?\b|tiktok|youtube shorts|\bshorts\b|vertical video|9:16|\bugc\b", re.I)
LONG = re.compile(r"long[- ]form|full[- ]length|documentar|full episodes?|podcast episodes?|webinars?|corporate videos?|trailers?|"
                  r"feature film|tutorial videos?|course videos?|\b(10|15|20)\+?[- ]?min(ute)?s?\b|youtube videos", re.I)
REPURPOSE = re.compile(r"(from|into|repurpos\w*|turn\w*|cut\w*( down)?|clip\w*|pull\w*|chop\w*|source)\W+(\w+\W+){0,3}$", re.I)


# Pro desktop software the editor doesn't use. A post that REQUIRES one is dropped;
# "nice to have", "or similar" or "CapCut is fine" posts are kept.
PRO_SOFTWARE = re.compile(r"after ?effects|\bae\b|premiere( pro)?|davinci( resolve)?|final ?cut ?pro|\bfcpx?\b|"
                          r"\bavid\b|media composer|cinema ?4d|\bc4d\b|adobe (creative )?(cloud|suite)|photoshop|illustrator", re.I)
MUST_WORDS = re.compile(r"\bmust\b|required|requirement|mandatory|essential|proficien|expert|mastery|advanced|strong|solid|"
                        r"skilled|fluent|hands[- ]on|deep|extensive|\d\+? years?|experience (with|in)|knowledge of|"
                        r"you (have|know|use)|we (need|require)|only (accept|consider)", re.I)
OPTIONAL_WORDS = re.compile(r"nice[- ]to[- ]have|a plus|\bplus\b|bonus|preferred|ideally|not required|optional|"
                            r"or similar|or equivalent|or any|any (editing )?(software|tool|app)|whatever|capcut|"
                            r"tools? of (your )?choice|doesn'?t matter|such as", re.I)


def software_required(text: str) -> str:
    """The pro software a post makes mandatory, or '' if none is required."""
    for sent in re.split(r"(?<=[.!?;])\s+|\n+|\s+[-•*]\s+", text):
        m = PRO_SOFTWARE.search(sent)
        if m and MUST_WORDS.search(sent) and not OPTIONAL_WORDS.search(sent):
            return m.group(0)
    return ""


def long_form_demanded(text: str) -> str:
    """A long-form deliverable the post asks for (not long-form footage it wants cut into shorts)."""
    for m in LONG.finditer(text):
        before = text[max(0, m.start() - 40):m.start()]
        after = text[m.end():m.end() + 30].lower()
        if REPURPOSE.search(before) or re.match(r"\W*(\w+\W+){0,3}(into|to) (short|clips|reels|vertical)", after):
            continue
        return m.group(0)
    return ""
OPEN_TO_YOU = re.compile(r"worldwide|anywhere|global|\bapac\b|\basia\b|\bindia\b|all countries|any country|any timezone", re.I)
LATAM = re.compile(r"\blatam\b|latin america|south america|\b(argentina|brazil|colombia|mexico|chile|peru)\b", re.I)
LANG = re.compile(r"(fluent|native|bilingual)[^.\n]{0,25}(french|german|spanish|portuguese|italian|dutch|arabic|japanese|korean|mandarin|polish|turkish)", re.I)
NOT_EDITING = re.compile(r"account executive|\bsales\b|engineer|developer|scientist|recruiter|account manager|customer success|\bsdr\b|\bbdr\b", re.I)
DOMESTIC_LANG = re.compile(r"\bttmk\b|telugu|kannada|tamil|hindi|malayalam|marathi|bengali|gujarati|punjabi|odia", re.I)
PERFORMANCE = re.compile(r"performance[- ](based |contract)|per (1,?000|thousand) views|per view|cpm pay|paid on views", re.I)

ANGLES = {
    "product": r"saas|product (video|demo|launch)|launch video|explainer|motion graphic|after effects|animation|demo video|app store|software|startup",
    "ads": r"\bugc\b|\bads?\b|ad creative|paid social|\bdtc\b|d2c|facebook ads|meta ads|\bvsl\b|performance creative|e-?commerce",
    "youtube": r"youtube(?! shorts)|long[- ]form|podcast episode|documentary|vlog",
    "medical": r"dental|dentist|medical|clinic|health ?care|physician|doctor",
    "short_form": r"short[- ]form|reels?|tiktok|shorts|talking[- ]head|captions|founder|linkedin",
}


def _age_days(posted: str) -> float | None:
    if not posted:
        return None
    try:
        d = dt.datetime.fromisoformat(posted.replace("Z", "+00:00"))
    except ValueError:
        try:
            d = email.utils.parsedate_to_datetime(posted)
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return (dt.datetime.now(dt.timezone.utc) - d).total_seconds() / 86400


def pick_angle(text: str) -> str:
    counts = {k: len(re.findall(rx, text, re.I)) for k, rx in ANGLES.items()}
    best = max(counts, key=counts.get)
    return best if counts[best] else "short_form"


def score(lead: dict, profile: dict, max_age_days: int = 21) -> dict:
    kw = profile["keywords"]
    rates = profile["rates"]
    tg = profile["targets"]
    title = lead["title"].lower()
    body = (lead["description"] + " " + lead.get("company_blurb", "")).lower()
    loc = (lead.get("location", "") + " " + lead.get("country", "")).lower()
    reasons, s = [], 0

    # --- fit ---
    hits = sorted({k for k in kw["strong"] if k in title or k in body})
    fit = sum(6 if k in title else 3 for k in hits) + sum(1 for k in kw["medium"] if k in body)
    fit = min(fit, 45)
    s += fit
    if hits:
        reasons.append("matches: " + ", ".join(hits[:6]))
    if not re.search(r"edit|video|reel|content|motion|post[- ]?production|creative", title):
        s -= 20
    if NOT_EDITING.search(title):
        return {**lead, "score": -1, "reject": "not an editing role"}
    if DOMESTIC_LANG.search(title):
        return {**lead, "score": -1, "reject": "India-only (regional language)"}
    if re.search(r"\b(für|und|mit|pour|avec|para|con|und)\b|[äöüßéèñ]", title):
        return {**lead, "score": -1, "reject": "language requirement (non-English post)"}
    if LANG.search(title + " " + body[:1500]):
        return {**lead, "score": -1, "reject": "language requirement"}
    if PERFORMANCE.search(title + " " + body):
        return {**lead, "score": -1, "reject": "performance-only pay"}
    # --- freelancers only, short-form only ---
    emp_field = (lead.get("employment") or "")
    if FULLTIME.search(emp_field + " " + title) or FULLTIME.search(body[:1500]) or EMPLOYEE_PERKS.search(body):
        return {**lead, "score": -1, "reject": "not-freelance (employee role)"}
    if not (FREELANCEY.search(emp_field + " " + title) or FREELANCEY.search(body)):
        return {**lead, "score": -1, "reject": "not-freelance (no contract/freelance signal)"}
    if not SHORT.search(title + " " + body):
        return {**lead, "score": -1, "reject": "not-short-form"}
    sw = software_required(title + "\n" + lead["description"])
    if sw:
        return {**lead, "score": -1, "reject": f"software-required ({sw})"}
    lf = long_form_demanded(title + " " + body)
    if lf:
        return {**lead, "score": -1, "reject": f"long-form also required ({lf})"}
    no = [k for k in kw["hard_no"] if k in title or k in body]
    if any(k in title for k in no):
        return {**lead, "score": -1, "reject": "needs " + ", ".join(no)}
    if no:
        s -= 15 * len(no)
        reasons.append("check: mentions " + ", ".join(no[:3]))

    # --- pay ---
    p = lead.get("pay")
    if p:
        if p["per"] == "video":
            if p["min_usd"] < rates["min_per_video_usd"] and (p.get("max_usd") or 0) < rates["min_per_video_usd"]:
                return {**lead, "score": -1, "reject": f"pay {p['text']}"}
            s += 15
        else:
            yearly = annualise(p)
            top = annualise({**p, "min_usd": p.get("max_usd") or p["min_usd"]})
            if yearly is not None and (top or yearly) < rates["min_annual_usd"]:
                return {**lead, "score": -1, "reject": f"pay {p['text']}"}
            s += 25 if (yearly or 0) >= 60000 else 15
        reasons.append(f"pay stated: {p['text']}")

    # --- geography / engagement ---
    if re.search(r"\bindia\b", loc) and not any(c in loc for c in tg["high_pay_countries"] if c not in ("remote",)):
        return {**lead, "score": -1, "reject": "India-only (domestic)"}
    low = [m for m in tg["low_pay_markers"] if m in loc]
    high = [c for c in tg["high_pay_countries"] if re.search(r"\b" + re.escape(c) + r"\b", loc)]
    if low and not high:
        return {**lead, "score": -1, "reject": f"offshore seat ({low[0]})"}
    if LATAM.search(title) or (LATAM.search(loc) and not OPEN_TO_YOU.search(loc) and "united states" not in loc):
        return {**lead, "score": -1, "reject": "LATAM-only seat"}
    emp = (lead.get("employment") or "") + " " + title
    if (lead.get("employment") or "").strip():
        freelance_ok = bool(FREELANCEY.search(emp))  # trust the structured field when there is one
    else:
        freelance_ok = bool(FREELANCEY.search(title) or FREELANCEY.search(body[:600]))
    open_to_you = bool(OPEN_TO_YOU.search(loc)) or not loc.strip()
    if open_to_you:
        s += 15
        reasons.append("open to applicants anywhere")
    elif freelance_ok:
        s += 5
        reasons.append(f"contract role listed for {lead.get('location', '')[:40]}: freelancers abroad usually OK, confirm")
    else:
        s -= 25
        reasons.append("full-time seat tied to " + (lead.get("location", "")[:40] or "a country") + ": pitch overflow contract work")
    if high:
        s += 5
    if any(x.lower() in lead["company"].lower() for x in tg.get("skip_companies", [])):
        return {**lead, "score": -1, "reject": "skip-listed company"}
    if RECRUITER.search(lead["company"]):
        s -= 15
        reasons.append("via recruiter")
    if freelance_ok:
        s += 10
        reasons.append("contract / freelance")
    if lead.get("remote") is False and not freelance_ok:
        s -= 15
        reasons.append("on-site or hybrid")
    if lead.get("remote"):
        s += 5
    if lead["source"] == "hn":
        s += 5

    # --- freshness ---
    age = _age_days(lead.get("posted", ""))
    if age is not None:
        if age > max_age_days:
            return {**lead, "score": -1, "reject": f"stale ({age:.0f} days)"}
        s += 10 if age <= 3 else 6 if age <= 7 else 2
        lead["age_days"] = round(age, 1)

    s = max(0, min(100, s))
    tier = "A" if s >= 60 else "B" if s >= 40 else "C"
    return {**lead, "score": s, "tier": tier, "reasons": reasons,
            "angle": pick_angle(title + " " + body)}
