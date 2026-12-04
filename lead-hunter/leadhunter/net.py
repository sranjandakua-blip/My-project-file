"""Small HTTP helper: one session, polite user agent, retries, hard timeouts."""
from __future__ import annotations

import time

import requests

UA = "Mozilla/5.0 (compatible; lead-hunter/1.0; +https://github.com)"
_session = requests.Session()
_session.headers.update({"User-Agent": UA, "Accept-Language": "en"})


def get(url: str, *, params=None, timeout: float = 20, tries: int = 3, accept: str | None = None):
    headers = {"Accept": accept} if accept else None
    last = None
    for i in range(tries):
        try:
            r = _session.get(url, params=params, timeout=timeout, headers=headers)
            if r.status_code in (429, 500, 502, 503, 504):
                last = RuntimeError(f"{r.status_code} for {url}")
                time.sleep(1.5 * (i + 1))
                continue
            return r
        except requests.RequestException as e:  # network blip: retry
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"GET failed: {url}: {last}")


def get_json(url: str, **kw):
    r = get(url, accept="application/json", **kw)
    r.raise_for_status()
    return r.json()


def get_text(url: str, **kw) -> str:
    r = get(url, **kw)
    r.raise_for_status()
    return r.text
