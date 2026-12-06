# lead-hunter

Finds foreign clients who are hiring a **freelance short-form** video editor right now (contract work only, Reels/TikTok/Shorts/short ads only), checks they fit what you sell and
pay well, finds who to contact, and drafts a pitch for each one. Freelance marketplaces (Upwork,
Fiverr, Freelancer, PeoplePerHour, OnlineJobs) are excluded on purpose.

## How it runs

1. **Twice a day** a scheduled Claude session follows [`CLAUDE_RUN.md`](CLAUDE_RUN.md):
   - runs the pipeline below
   - searches the web for freelance, short-form-only job posts
   - checks each lead by hand
   - finds the decision maker
   - writes a tailored pitch
2. You get a push notification in the Claude app. The run's session lists every new lead with its
   contacts and pitch.
3. When the run has the artifact tools, leads also go to your private **Lead Board**:
   https://claude.ai/artifact/2ow7m5sE3U8tE3Por7cobF. Each lead has its contacts, its pitch with
   Copy buttons, a status (New, Pitched, Replied, Won, Skip) and notes.

## The pipeline (`run.py`)

```bash
python3 lead-hunter/run.py --dry        # look without updating state
python3 lead-hunter/run.py              # normal run
python3 lead-hunter/run.py --only workable,hn --max 10
```

| Step | File | What it does |
|---|---|---|
| Sources | `leadhunter/sources.py` | Pulls direct company postings: Workable-hosted careers pages, Himalayas, the HN "Who is hiring" thread, Remotive, RemoteOK, Jobicy, We Work Remotely, and the Greenhouse, Ashby and Lever boards of video-heavy startups (`sources.toml`). |
| Score | `leadhunter/score.py` | Scores fit against `profile.toml` (skills, pay floors, eligibility from India). Drops India-only, offshore-priced, LATAM-only, pay-per-view, other-language and 3D/on-set roles. |
| Contacts | `leadhunter/enrich.py` | Reads the company's own home, contact and about pages for business emails and social links, and adds a LinkedIn people-search link. It never guesses addresses. |
| Pitch | `leadhunter/pitch.py` | Drafts a pitch by angle (short-form, product/launch, ads, YouTube, medical). The scheduled Claude run rewrites these by hand. |
| Repeats | `seen.py` | `check` / `add` company names against the hashed seen-list, so no company is pitched twice. |
| Output | `leadhunter/output.py` | Writes `out/digest.md`, `out/leads.json` and `out/board_ops.json` (git-ignored), updates `state/seen.txt`, and sends optional notifications. |

## Make it yours

- **`profile.toml`**: your proof lines, rate floors, skip list and keywords. This repo is public, so
  keep your name, portfolio link and email out of it. Set them as `LH_NAME`, `LH_PORTFOLIO` and
  `LH_EMAIL` environment variables where you run it.
- **`sources.toml`**: search phrases and the startups whose job boards are watched.

## Optional instant alerts when you run it yourself

Set any of these and `run.py` also messages you:

| Variables | Where it sends |
|---|---|
| `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` | Telegram |
| `DISCORD_WEBHOOK_URL` or `SLACK_WEBHOOK_URL` | Discord or Slack |
| `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `NOTIFY_EMAIL` | Email (SSL, port 465) |

## Privacy

Git holds only hashes of leads already seen (`state/seen.txt`). Lead details live in `out/`
(git-ignored) and on your private board.
