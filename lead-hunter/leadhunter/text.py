"""Text helpers: strip HTML, find emails / social links, parse pay into USD."""
from __future__ import annotations

import hashlib
import html as _html
import re

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"[ \t\r\f\v]+")


def strip_html(s: str | None) -> str:
    if not s:
        return ""
    s = _html.unescape(_html.unescape(s))  # Greenhouse double-escapes
    s = re.sub(r"<\s*(br|/p|/li|/h\d|/div)\s*/?>", "\n", s, flags=re.I)
    s = _TAG.sub(" ", s)
    s = _WS.sub(" ", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


def first_sentence(s: str, limit: int = 220) -> str:
    s = s.strip().replace("\n", " ")
    m = re.match(r"(.{30,%d}?[.!?])(\s|$)" % limit, s)
    return (m.group(1) if m else s[:limit]).strip()


def key_for(company: str, title: str) -> str:
    norm = lambda x: re.sub(r"[^a-z0-9]+", " ", (x or "").lower()).strip()
    return hashlib.sha1(f"{norm(company)}|{norm(title)}".encode()).hexdigest()[:16]


_CO_SUFFIX = re.compile(r"\b(inc|llc|ltd|limited|gmbh|ag|co|corp|corporation|agency|media|studios?|labs?|hq|the)\b")


def company_keys(company: str) -> list[str]:
    """Hashes of a company name, normalised so "Naïve (YC, $28.5M)" and "naive" match.
    "Electrify / Fireship" gives one key per part."""
    import unicodedata
    out = []
    for part in re.split(r"[/|]", company or ""):
        n = unicodedata.normalize("NFKD", re.sub(r"\(.*?\)", " ", part)).encode("ascii", "ignore").decode().lower()
        n = _CO_SUFFIX.sub(" ", re.sub(r"[^a-z0-9 ]+", " ", n))
        n = " ".join(n.split())
        if n:
            out.append("c" + hashlib.sha1(n.encode()).hexdigest()[:15])
    return out


def url_key(url: str) -> str:
    return hashlib.sha1((url or "").split("?")[0].rstrip("/").lower().encode()).hexdigest()[:16]


# ---------- contacts ----------
EMAIL = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}(?![\w-])")
_BAD_EMAIL = re.compile(
    r"(sentry|wixpress|example\.|domain\.com|email\.com|yourcompany|\.png|\.jpe?g|\.gif|\.webp|\.svg|"
    r"@2x|godaddy|cloudflare|noreply|no-reply|donotreply|privacy@|abuse@|webmaster@|dpo@|gdpr@|legal@|"
    r"unsubscribe|bounce|mailer-daemon|sentry\.io|u003e|%20)",
    re.I,
)
SOCIAL = {
    "linkedin": re.compile(r"https?://(?:[a-z]{2,3}\.)?linkedin\.com/(?:company|in|school)/[A-Za-z0-9_\-%.]+/?", re.I),
    "x": re.compile(r"https?://(?:www\.)?(?:twitter|x)\.com/(?!intent|share|home|search|hashtag)[A-Za-z0-9_]{2,15}/?(?=[\"'\s<?#]|$)", re.I),
    "instagram": re.compile(r"https?://(?:www\.)?instagram\.com/(?!p/|reel/|explore)[A-Za-z0-9_.]{2,30}/?", re.I),
    "youtube": re.compile(r"https?://(?:www\.)?youtube\.com/(?:@[A-Za-z0-9_.\-]+|c/[A-Za-z0-9_\-]+|channel/[A-Za-z0-9_\-]+)", re.I),
    "threads": re.compile(r"https?://(?:www\.)?threads\.(?:net|com)/@[A-Za-z0-9_.]+", re.I),
    "tiktok": re.compile(r"https?://(?:www\.)?tiktok\.com/@[A-Za-z0-9_.]+", re.I),
}


def find_emails(s: str, prefer_domain: str = "") -> list[str]:
    out = []
    for e in EMAIL.findall(s or ""):
        e = e.strip(".").lower()
        if _BAD_EMAIL.search(e) or e in out:
            continue
        out.append(e)
    if prefer_domain:
        d = prefer_domain.lower().removeprefix("www.")
        out.sort(key=lambda e: (not e.endswith("@" + d) and not e.endswith("." + d), _role_rank(e)))
    else:
        out.sort(key=_role_rank)
    return out[:5]


def _role_rank(e: str) -> int:
    local = e.split("@")[0]
    order = ["founder", "ceo", "hiring", "jobs", "careers", "talent", "hr", "creative", "marketing",
             "content", "hello", "hi", "team", "contact", "info", "support", "help"]
    for i, w in enumerate(order):
        if local.startswith(w):
            return i
    return 3  # a person's name: rank right after founder/ceo/hiring


def find_socials(s: str) -> dict[str, str]:
    out = {}
    for k, rx in SOCIAL.items():
        m = rx.search(s or "")
        if m:
            out[k] = m.group(0).rstrip("/")
    return out


# ---------- pay ----------
FX = {"USD": 1.0, "$": 1.0, "EUR": 1.08, "€": 1.08, "GBP": 1.27, "£": 1.27, "CAD": 0.73,
      "AUD": 0.66, "NZD": 0.6, "SGD": 0.75, "CHF": 1.13, "AED": 0.27, "SEK": 0.095, "NOK": 0.093,
      "DKK": 0.145, "INR": 0.012, "PHP": 0.017, "PKR": 0.0036}

_MONEY = re.compile(
    r"(?P<cur>US\$|USD|\$|€|EUR|£|GBP|CAD|AUD|A\$|C\$)\s?(?P<a>\d[\d,]*(?:\.\d+)?)\s?(?P<ak>[kK])?"
    r"(?:\s?(?:-|–|to)\s?(?:US\$|USD|\$|€|£)?\s?(?P<b>\d[\d,]*(?:\.\d+)?)\s?(?P<bk>[kK])?)?"
    r"\s?(?:/|per|an|a)?\s?(?P<per>hour|hr|h\b|year|yr|annum|annual|month|mo|week|wk|video|reel|edit|clip|project)?",
    re.I,
)


def parse_pay(text: str) -> dict | None:
    """Best-effort: find the first money figure and normalise it to USD per period."""
    if not text:
        return None
    for m in _MONEY.finditer(text):
        cur = m.group("cur").upper().replace("US$", "USD").replace("A$", "AUD").replace("C$", "CAD")
        rate = FX.get(cur, 1.0)
        a = float(m.group("a").replace(",", "")) * (1000 if m.group("ak") else 1)
        b = m.group("b")
        b = float(b.replace(",", "")) * (1000 if m.group("bk") else 1) if b else None
        per = (m.group("per") or "").lower()
        if a < 5 and not b:
            continue
        if not per or per in ("h",):
            tail = text[m.end():m.end() + 40].lower()
            unit = re.search(r"\b(video|reel|clip|short|edit|hour|hr|month|year|week)", tail)
            if unit:
                per = {"reel": "video", "clip": "video", "short": "video", "edit": "video"}.get(unit.group(1), unit.group(1))
        if not per:
            per = "year" if a >= 15000 else ("hour" if a <= 150 else "")
        per = {"hr": "hour", "h": "hour", "yr": "year", "annum": "year", "annual": "year", "mo": "month",
               "wk": "week", "reel": "video", "edit": "video", "clip": "video"}.get(per, per)
        if not per:
            continue
        return {"min_usd": round(a * rate), "max_usd": round(b * rate) if b else None, "per": per,
                "text": m.group(0).strip()}
    return None


def pay_from_range(lo, hi, currency: str | None, period: str | None) -> dict | None:
    if not lo and not hi:
        return None
    rate = FX.get((currency or "USD").upper(), 1.0)
    per = (period or "").lower()
    per = {"hourly": "hour", "yearly": "year", "annually": "year", "annual": "year", "monthly": "month",
           "weekly": "week", "per_hour": "hour", "per_year": "year"}.get(per, per)
    lo = float(lo or hi)
    if not per:
        per = "year" if lo >= 15000 else ("month" if lo >= 800 else "hour")
    return {"min_usd": round(lo * rate), "max_usd": round(float(hi) * rate) if hi else None, "per": per,
            "text": f"{currency or ''} {lo:,.0f}{'-' + format(float(hi), ',.0f') if hi else ''} / {per}".strip()}


def annualise(p: dict | None) -> float | None:
    if not p:
        return None
    mult = {"hour": 1600, "week": 48, "month": 12, "year": 1}.get(p["per"])
    return p["min_usd"] * mult if mult else None
