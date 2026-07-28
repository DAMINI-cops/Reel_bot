# Instagram Reel Auto-Reactor Bot

An automation experiment that scans Instagram DM threads for shared Reels, uses a Gemini-powered "vibe check" to classify each Reel's mood, and likes the underlying Reel — so friends see it engaged with on the post itself, not buried as a DM reaction.

> **Status: incomplete / experimental.** This project didn't reach a finished state, and I'm documenting it honestly rather than pretending otherwise. See [What Didn't Work](#what-didnt-work--known-limitations) below.

## What it does

1. Logs into Instagram via [`instagrapi`](https://github.com/subzeroid/instagrapi) (session-persisted, so it doesn't log in fresh every run).
2. Pulls the last 20 DM threads and scans messages for shared Reels (`clip` / `xma_clip` message types).
3. For each new (not-yet-seen) Reel, fetches its caption, audio track, and top comments.
4. Sends that context to **Gemini 2.0 Flash**, asking it to classify the Reel's vibe into one of 10 categories (funny, wholesome, fire, sad, relatable, wow, love, hype, cringe, cool) and maps that to an emoji.
5. Likes the actual Reel post (not just the DM message) and records it in `reacted.json` so it's never reacted to twice.
6. Rate-limits itself (random delays, capped at 15 reactions per run) to look human and avoid tripping Instagram's automation detection.

## Tech stack

- **Python 3**
- [`instagrapi`](https://github.com/subzeroid/instagrapi) — unofficial Instagram private API client
- **Google Gemini API** (`google-genai`, model: `gemini-2.0-flash`) — Reel vibe classification
- `python-dotenv` — environment/config management
- JSON file storage for session + dedup state (no database)

## Project structure

```
.
├── bot.py              # main bot logic
├── test.py              # scratch script used to inspect raw xma_clip message structure
├── requirements.txt
├── .env.example          # copy to _env / .env and fill in your own credentials
└── reacted.json          # auto-generated — tracks already-reacted media IDs
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example _env   # then fill in your real credentials — never commit this file
python bot.py
```

On first run it'll ask for a 2FA code if your account has it enabled, then cache a session in `session.json` so future runs don't need to log in again.

## What didn't work / known limitations

Being upfront about this because it's more useful than pretending the project is polished:

- **The AI-selected emoji is never actually used.** `analyze_reel()` correctly classifies the vibe and picks an emoji — but the bot only calls `media_like()` on the Reel. The intended feature (reacting to the shared Reel *in the DM thread* with the AI-chosen emoji, not just liking the post) was designed but never wired up, because `instagrapi` doesn't expose a clean, reliable endpoint for posting an emoji reaction to a specific DM item.
- **Fragile media-ID extraction.** For `xma_clip` messages, Instagram doesn't expose the underlying media ID cleanly — the bot regex-matches it out of the raw object dump (`get_media_id_from_xma`). This breaks whenever Instagram changes its internal message schema, which it does often.
- **Built on an unofficial, reverse-engineered API.** `instagrapi` mimics the private mobile app API rather than using Instagram's official Graph API (which doesn't expose DM/Reel-reaction functionality to third-party apps at all). That makes the whole approach inherently unstable and against Instagram's Terms of Service — sessions can be flagged or rate-limited, and behavior can silently break with app updates.
- **No test coverage, no error recovery beyond try/except-and-skip.** Good enough for a personal script, not for anything production-grade.

## What I'd do differently

- Treat the emoji-reaction feature as the actual MVP and validate the DM-reaction API surface *before* building everything else around it.
- Add structured logging instead of print statements, so failures are diagnosable after the fact.
- Move dedup/session state from flat JSON files to something like SQLite once the reacted-list grows.

## Disclaimer

This was a personal automation experiment against my own Instagram account, built for learning purposes (API integration, LLM-assisted classification, human-like rate limiting). It uses an unofficial API and isn't something I'd recommend running against Instagram's current Terms of Service for anything beyond a personal, low-volume experiment.
