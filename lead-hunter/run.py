#!/usr/bin/env python3
"""Find high-paying foreign video-editing clients, score them, find contacts, draft pitches.

    python3 lead-hunter/run.py                 # full run, updates state, notifies
    python3 lead-hunter/run.py --dry           # don't touch state, don't notify
    python3 lead-hunter/run.py --only workable,hn

Writes lead-hunter/out/{leads.json, digest.md, board_ops.json} (git-ignored).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import sys
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from leadhunter import enrich, output, pitch, score, sources  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="do not update seen-state or send notifications")
    ap.add_argument("--only", default="", help="comma list of sources")
    ap.add_argument("--max", type=int, default=25, help="max new leads to report per run")
    ap.add_argument("--min-score", type=int, default=40)
    ap.add_argument("--out", default=str(HERE / "out"))
    a = ap.parse_args()

    profile = tomllib.loads((HERE / "profile.toml").read_text())
    cfg = tomllib.loads((HERE / "sources.toml").read_text())
    only = set(filter(None, a.only.split(",")))
    jobs = {
        "workable": lambda: sources.workable(cfg["workable_queries"]),
        "himalayas": lambda: sources.himalayas(cfg["himalayas_queries"]),
        "hn": sources.hn_who_is_hiring,
        "remotive": sources.remotive,
        "remoteok": sources.remoteok,
        "jobicy": sources.jobicy,
        "weworkremotely": sources.weworkremotely,
        "ats": lambda: sources.ats_watchlist(cfg.get("watch", {})),
    }
    t0 = time.time()
    raw, counts = [], {}
    with cf.ThreadPoolExecutor(8) as ex:
        futs = {ex.submit(fn): name for name, fn in jobs.items() if not only or name in only}
        for f in cf.as_completed(futs):
            try:
                got = f.result()
            except Exception as e:
                print(f"[{futs[f]}] failed: {e}", file=sys.stderr)
                got = []
            counts[futs[f]] = len(got)
            raw += got
    raw = sources.drop_marketplaces(raw)

    seen_path = HERE / "state" / "seen.txt"
    seen = output.load_seen(seen_path)
    scored, rejected, dup = [], {}, 0
    batch = set()
    for lead in raw:
        keys = output.lead_keys(lead)
        if any(k in seen or k in batch for k in keys):
            dup += 1
            continue
        batch.update(keys)
        s = score.score(lead, profile, cfg.get("max_age_days", 21))
        if s["score"] < 0:
            rejected[s["reject"].split(" ")[0]] = rejected.get(s["reject"].split(" ")[0], 0) + 1
            continue
        if s["score"] >= a.min_score:
            scored.append(s)
    scored.sort(key=lambda x: -x["score"])
    top = scored[: a.max]

    with cf.ThreadPoolExecutor(8) as ex:
        top = list(ex.map(enrich.enrich, top))
    for l in top:
        l["pitch"] = pitch.draft(l, profile)

    out = Path(a.out)
    stats = {"scanned": len(raw), "rejected": sum(rejected.values()), "dupes": dup, "per_source": counts,
             "reject_reasons": rejected, "seconds": round(time.time() - t0, 1)}
    output.write_json(out / "leads.json", top)
    output.write_json(out / "board_ops.json", output.board_docs(top))
    (out / "digest.md").write_text(output.to_markdown(top, stats))
    output.write_json(out / "stats.json", stats)
    if not a.dry:
        output.save_seen(seen_path, seen, top)
        sent = output.notify(top, out / "digest.md")
        stats["notified"] = sent
    print(f"{len(top)} new leads ({sum(l['tier'] == 'A' for l in top)} hot) from {len(raw)} postings "
          f"in {stats['seconds']}s; per source {counts}; rejected {rejected}; dupes {dup}")
    print(f"digest: {out / 'digest.md'}")


if __name__ == "__main__":
    main()
