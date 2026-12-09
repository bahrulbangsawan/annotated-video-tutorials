# Skills and commands used

| # | Skill or command | Version / commit | Stage | Flow | Used for | Outcome |
|---|---|---|---|---|---|---|
| 1 | annotated-video-tutorials | 88e2489 + working changes | all | — | the run itself | preview run |
| 2 | agent-browser | 0.43.0 | 1 Setup | — | skill loaded; site mapped (snapshot, selectors) | ok |
| 3 | check_apps.py | bundled | 1, 5 | — | production URL answers | PASS (200) |
| 4 | resource_guard.py | bundled | 1-5 | — | monitor + browser/recorder slots | 3 browser slots, no PAUSE |
| 5 | play_take.mjs --mode rehearse | bundled | 3, 4 | 01, 01-mobile, 02 | round 1 and 2 rehearsals, 3 in parallel | 6 × TAKE OK |
| 6 | review_sheet.py | bundled | 3, 4 | all | round 1 and 2 sheets | 18 steps, 0 wording flags |
| 7 | impeccable detect | npx impeccable (latest) | 3 | home | AI-slop scan desktop + 390x844 | 4 + 5 findings → BUG-001, BUG-002 |
| 8 | validate_scripts.py --strict | bundled | 4 | all | final scripts | 3/3 PASS |
| 9 | play_take.mjs --mode record | bundled | 5 | 01, 02, 01-mobile | HD takes, one at a time | see videos |

Not used in this preview (no source code, read-only production target): 100x, /goal, emilkowalski skills (break-ui is never run on production; no motion or layout fixes possible without the site's code), learn-taste, TTS.
