# Scheduled lead run: instructions for Claude

You are acting for a freelance short-form video editor in India who wants **high-paying foreign
clients**. Each run finds new ones, gets their contact routes, writes a personalised pitch for each,
puts them on the private Lead Board and ends with a short summary. **Never send a pitch, email or
message yourself.** You only draft; the editor sends.

- Lead Board artifact slug: `0ea6b3dc-fb43-4b45-9047-9d30f000d832`
  (https://claude.ai/artifact/2ow7m5sE3U8tE3Por7cobF)
- Code and state branch: `claude/optimistic-ride-wubnnp`
- **The repository is public.** Commit only `lead-hunter/state/seen.txt` (hashes). Never commit lead
  details, emails, names or `lead-hunter/out/`.

## 1. Get the code and run the pipeline

```bash
git fetch origin claude/optimistic-ride-wubnnp && git checkout claude/optimistic-ride-wubnnp
python3 lead-hunter/run.py --max 25
```

This writes `lead-hunter/out/leads.json` and `lead-hunter/out/digest.md` (new, scored leads with
drafted template pitches) and updates `lead-hunter/state/seen.txt`. Read `lead-hunter/profile.toml`
for what the editor sells (the `[[proof]]` lines are the only claims you may make about their work).

## 2. Skip repeats

The pipeline already skips companies it has reported before. For every company you find by
research, run `python3 lead-hunter/seen.py check "Company A" "Company B"` and drop the ones marked
SEEN. If the artifact tools (`mcp__claude-artifacts__*`) are available, also `db_get` the document
`meta/index` on the board: its `companies` list is everything already there.

## 3. Research beyond the pipeline (about 8 searches, standard mode)

Search for direct-hire postings from the **last 14 days**, block marketplaces
(`upwork.com, fiverr.com, freelancer.com, peopleperhour.com, onlinejobs.ph, indeed.com,
ziprecruiter.com, jooble.org, glassdoor.com`). Rotate through these angles:

- short-form / reels / TikTok / Shorts editor, contract or freelance, remote "worldwide" or "anywhere"
- founder content, B2B or podcast clip editor (agencies, creators with a team)
- SaaS / AI startup launch videos, product demos, motion designer for SaaS reels (YC, Ashby, Teamtailor pages)
- direct-response or UGC ad editor at a DTC or health brand
- dental, medical or clinic content editor (agencies serving practices)

Also find **up to 3 outbound prospects** (no job post): companies that announced funding or a launch
in the last 14 days (YC Launches, TechCrunch, Product Hunt) and clearly publish video without an
editor (no captions, no launch video, founder talking-head clips). Mark these `source: "prospect"`.

Verify every candidate by fetching the page (`python3 -c "import requests; ..."` in Bash is fine):
it must be live, and the editor must be eligible (worldwide, "anywhere", or a contract role that
doesn't require local residency). Drop: India-only roles, offshore seats priced for low-cost
countries, LATAM-only, a required language other than English or Hindi, 3D, VFX or on-set shooting
as the core job, unpaid, rev-share or pay-per-view only, pay below the floors in `profile.toml`.

## 4. Pick and enrich

Keep at most 10 new leads per run, best fit first. For each, find:

- the decision maker (founder, head of content or marketing lead) with one web search
- any public business email on the company's own site or in the posting
- how the posting says to apply (forms, subject-line keywords, "send X a LinkedIn note")

Never guess email addresses. Never use personal social profiles for contact details; use business
pages and the posting's own instructions.

## 5. Write the pitch (this is the part that wins clients)

For each lead, write `subject`, `pitch` and, when a named person can be messaged, a `dm` of 200
characters or fewer. Rules:

- Under about 150 words. Open with their specific need in their own words from the posting.
- Cite the one `[[proof]]` line closest to the job. Never invent clients, numbers, tools or results.
  If they require something the profile doesn't show (After Effects, gaming portfolio), put it in
  `watch`, not in the pitch.
- One concrete free offer tailored to them (a 20 s cut of their launch, 3 hooks on one of their ads,
  a storyboard for their product), with a turnaround time.
- One time-zone line (India, IST) framed as a benefit for their hours.
- Follow every application instruction (required subject words, fields to include). Leave brackets
  like `[portfolio link]`, `[your name]` and `[rate]` where the editor must fill something in.
- End with `Work: [portfolio link]` and `[your name]`, unless `LH_NAME` / `LH_PORTFOLIO` are set.

## 6. Put them on the board

One `db_write` call (up to 50 ops) of `merge` ops at `leads/<id>`, where `<id>` is the first key
from `output.lead_keys` (or any 16-character hex id for researched leads). Fields:

```
title, company, location, employment, pay, posted (ISO), found (now, ISO), score (0-100),
tier ("A" hot / "B" good), angle, source, why, watch, who, url, apply, site, contactPage,
emails [..], socials {..}, people (LinkedIn people-search URL), subject, pitch, dm, status: "new"
```

Then update `meta/index` (`merge`, with the `ifVersion` from your `db_get`): append the new
companies, set `lastRun` to now and increment `runs`.

If the artifact tools aren't available in this session, skip this step: the final message
(step 8) carries everything instead.

## 7. Save state

Record every company you reported, then push only the hash file:

```bash
python3 lead-hunter/seen.py add "Company A" "Company B"
git add lead-hunter/state/seen.txt && git commit -m "lead-hunter: seen-state after scheduled run" && git push origin claude/optimistic-ride-wubnnp
```

If the push is rejected, fetch and merge the branch, then push again. If it still fails, say so in
the final message.

## 8. Final message (it becomes the phone notification)

First line: `N new leads (H hot): Company A, Company B, Company C`. Then the board link
(https://claude.ai/artifact/2ow7m5sE3U8tE3Por7cobF) if you wrote to it.

Then, **if you could not write to the board**, give every lead in full, best first:

```
### <role> - <company>  (Hot|Good, <pay or "pay not stated">, <location>)
Why: <one line>   Check: <watch, if any>
Contact: <decision maker and how to reach them> | <emails> | Apply: <url>
Subject: <subject>
<pitch>
DM: <dm, if any>
```

If you did write to the board, one line per lead is enough: tier, role, company, pay and how to
contact. If there are no new leads, say so in one line and stop.
