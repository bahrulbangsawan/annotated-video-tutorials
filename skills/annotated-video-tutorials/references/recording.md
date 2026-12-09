# Stages 3-5: data, clean screen, overlay, takes

## Contents
1. Data and accounts
2. Clean screen and recording mode
3. Tour config (one style for all videos)
4. Overlay motion and the review-animations gate
5. Throwaway take and Method A / B
6. Recording a flow
7. Checking a take
8. Re-records

## 1. Data and accounts

- `TARGET=localhost`: local database only. Prove it: print the database
  host/URL with credentials masked (e.g. `localhost:5432/app_dev`).
  `TARGET=production`: no database access; only the records `PLAN.md`
  approved, created through the UI as the tutorial accounts, cleaned up after
  each take (`targets.md`).
- Every dropdown and select a flow uses must have realistic options before
  the first screenshot round (`design-review.md`, forms and data).
- Capture every `empty` route screenshot (Stage 6 rules) BEFORE seeding.
- Seed through the UI, the API or the project's seed scripts so lists, tables
  and charts look lived-in: 8-40 realistic rows, a mix of statuses, dates
  spread over recent weeks, amounts in the locale's currency format.
- One account per role, each with a realistic fictional name. Every flow runs
  as the role that really performs it, never with the highest-privilege
  account for convenience.
- Data a rehearsal creates (and all `break-ui` data) is reset before the take,
  so the take starts from the state the script expects. Write a small reset
  (SQL via the project's tooling, an API call, or the seed script) and reuse it.
- Tokens or API keys shown on screen are created for the take and revoked
  afterwards; note both in the final report.

## 2. Clean screen and recording mode

Find every development-only surface on every front end: framework dev
indicators and error overlays (Next.js dev indicator, Vite/webpack overlay),
query/router/state devtools (TanStack Query/Router devtools, Redux/Pinia
devtools), debug toolbars (Django/Laravel/Rails), profiler bars, dev sign-in
or persona panels, feature-flag panels, hot-reload badges, "preview" banners,
feedback/annotation toolbars (Vercel toolbar, Agentation, etc.).

Hide each one, in this order of preference, and log which method in the
final report:

1. **The tool's own switch**: config or env (e.g. `devIndicators: false` in
   Next config only when a recording env var is set, devtools component
   rendered only when not recording).
2. **A project recording-mode flag** that works only in non-production
   builds: a `?record=1` query param or `RECORDING=1` env var read in dev
   code paths guarded by the framework's dev check. Pass
   `--record-param record=1` to `play_take.mjs` so every navigation keeps it.
   Keep it tiny and dev-guarded; it is part of what GOAL CHECK line 7 scans.
3. **Last resort**: the `hide` list in `.work/tour-config.json` (CSS
   `display:none` injected by the overlay). Never for anything that is part
   of the flow and never to hide a bug.

Hidden tools stay usable by you (a hidden dev sign-in panel can still be
driven by selector, off camera).

Also: close cookie banners, chat teasers, toasts and popups that are not part
of the flow (accept the cookie banner once in the session before recording);
no devtools window, no automation infobar (agent-browser headless has none),
no permission bubble left open. Grant permissions up front where possible.

Verify the clean screen: open each front end in recording mode, take a
screenshot, look at it, and run `agent-browser eval` checks for the known
dev-surface selectors returning 0 visible elements. The contact sheet of
every take is checked again for dev surfaces.

Sign in before recording (`agent-browser` session keeps cookies between
commands), except for sign-up and login flows. `--session <name>` per role
keeps role logins apart; `--restore` or `state save/load` can persist them.

## 3. Tour config (one style for all videos)

Create `OUTPUT_DIR/.work/tour-config.json` once, from the app's own design
tokens (read the CSS variables, Tailwind config or theme file):

```json
{
  "theme": {
    "font": "",                      
    "surface": "#ffffff", "text": "#0f172a", "muted": "#475569",
    "accent": "<app primary>", "dim": "rgba(2,6,23,0.58)",
    "radius": 14, "spotRadius": 10, "spotPadding": 8
  },
  "motion": {},
  "hide": []
}
```

- `font` empty = the app's body font, read live. Set it only if cards should
  use another of the app's own families.
- Minimums enforced by the overlay's audit: card body ≥ 18 px desktop,
  ≥ 15 px mobile. Keep contrast of `text`/`muted` on `surface` ≥ 4.5:1
  (check it; the app's dark theme may need a dark card).
- Every take passes `--theme OUTPUT_DIR/.work/tour-config.json`. One file, so
  every video looks the same.

The overlay (`assets/tour/tour.js`) is injected by `play_take.mjs` through
`agent-browser eval`; nothing is added to the app's code or bundle. It is
re-injected automatically after full page loads (it fades back in on the new
page; SPA navigations keep it). Its API, if you need to drive it by hand:

```js
await __tour.configure({ theme, motion, hide, mobile })
await __tour.scrollTo(sel)                    // smooth, waits until settled
await __tour.step({ id, target, counter, title, body, avoid, placement })
await __tour.center({ id, eyebrow, title, body, lines })
await __tour.clear()
__tour.audit()      // { ok, warnings: [card-covers-target, card-clipped-by-viewport, target-clipped-by-viewport, card-text-too-small, card-text-overflow, card-covers-avoid-element, card-cannot-avoid-target] }
__tour.events       // what was shown, with timestamps
```

Behaviour you can rely on: the overlay never takes pointer events (real
clicks reach the app); the spotlight tracks its target every frame (scroll,
layout shift); the card picks the side with most free space (only above or
below on mobile), never covers the target or `avoid` elements, and re-places
itself if a result appears under it; centred cards reuse the spotlight, which
morphs into the card's box; agent-browser's pointer sits above the overlay.

## 4. Overlay motion and the review-animations gate

`tour.js` defines motion once in `MOTION` (spotlight travel 520 ms,
ease-in-out `cubic-bezier(.65,0,.35,1)` because the spotlight moves between
two on-screen points; card enter 260 ms ease-out `cubic-bezier(.23,1,.32,1)`
from 8 px toward the target; exit 160 ms; the card waits for the spotlight to
land). Before the first real take:

1. Read `emil-design-eng`, `animate` and `choreograph`; check these values
   against them. Change values only through `tour-config.json` → `motion`, so
   they stay shared by every video. Log the decision in SKILLS_USED.md.
2. Test on one desktop page and one mobile page (even if `VIEWPORTS` is
   desktop only): card readable, nothing clipped, target never covered,
   pointer visible above the dim, clicking the spotlighted element works.
   Use `mobile-native` to review the mobile result.
3. Record a short motion sample at `--fps 60` and run `review-animations` on
   it and on `tour.js`. Fix every finding, re-run until clean.

If a take shows dropped frames or stutter (`record stop --json` reports
`frames` and `capturedFrames`; a low captured count on a busy page, or visible
judder), run `animation-performance`, fix the cause (overlay or app), re-take.

## 5. Throwaway take and Method A / B

Before the first real take, record one throwaway take of a short flow with
`--shots` (screenshots during the take). Extract frames around a screenshot
moment:

```bash
ffmpeg -v error -ss <card start + hold - 0.5> -i take.mp4 -t 1.5 -vf fps=30 OUTPUT_DIR/.work/throwaway/f_%03d.png
```

Look for a flash, a stall (identical frames for > 0.3 s), dropped frames or a
pointer jump. None → **Method A** (screenshots during the recorded take,
`--shots` on record). Any → **Method B** (screenshots during the rehearsal
with `--mode rehearse --shots`, reset the data the rehearsal created, then
record without `--shots`). Use the same method for every flow and state it
in the final report with the evidence.

Carry the throwaway take through captions, guide and (if `SOUND=on`) the mux,
so the whole pipeline is proven early (100x Core). Delete its media after.

## 6. Recording a flow

```bash
AVT=<skill dir>; OUT=tutorials; L=en; F=03-add-user
# rehearsal first (both bug gates; see bug-gates.md)
node $AVT/scripts/play_take.mjs --script $OUT/scripts/$F.$L.json --base-url http://localhost:3000 \
  --mode rehearse --session admin --theme $OUT/.work/tour-config.json --record-param record=1 \
  --timings $OUT/.work/rehearsal/$L/$F.json [--shots $OUT/screenshots/steps/$L/$F]   # Method B
# reset data created by the rehearsal, then the take
node $AVT/scripts/play_take.mjs --script $OUT/scripts/$F.$L.json --base-url http://localhost:3000 \
  --mode record --session admin --theme $OUT/.work/tour-config.json --record-param record=1 \
  --video $OUT/videos/$L/$F.mp4 \            # $F.silent.mp4 when SOUND=on
  --timings $OUT/.work/timings/$L/$F.json --contact-sheet --contact-dir $OUT/.work/contact/$L \
  [--shots $OUT/screenshots/steps/$L/$F]     # Method A
```

- `--session` = an agent-browser session already signed in as the flow's
  role. For sign-up/login flows, start signed out.
- The driver sets the viewport (1920x1080 or 390x844, scale 1, and refuses
  anything else), opens `startUrl`, waits for network idle and fonts, injects
  the overlay, starts recording with `--fps 30 --cursor`, puts the pointer on
  screen, then plays opening → steps → closing → clear → stop.
- Pointer actions glide the pointer to the target and press there (the
  `--cursor` overlay only draws real mouse movement). Typing is character by
  character (`--type-delay`, default 70 ms).
- Exit code 2 = take failed (page error, overlay audit warning, missing
  target, wait timeout). The video is not usable: fix and re-record.
- Mobile takes use the `-mobile` script and video names.

## 7. Checking a take

Every accepted take needs all of these, printed:

1. `python3 $AVT/scripts/probe_videos.py --out-dir $OUT --sound <off|on>` row PASS.
2. `python3 $AVT/scripts/contact_sheet.py --video ... --timings ... --out $OUT/.work/contact/$L/$F.png`
   and agent-browser's `<video>.contact-sheet.png`; open both and check by
   eye: every step has the spotlight on the right element and a fully visible
   card; counters run 1..N without gaps; no card covers its target or result;
   no dev surface, error, clipped text, visual bug or wrong data in any frame;
   opening and closing cards present. (`--contact-dir` moves agent-browser's
   sheet out of `videos/`.)
3. Word for word: card text in `timings.shown` equals the script (checked by
   `verify_outputs.py`; run it per flow as you go).
4. `make_vtt.py`, then (SOUND=on) `narration.py mux`, then
   `manifest_tool.py record ...` and a ledger entry.

## 8. Re-records

Any failed check means: fix the cause, re-record the whole flow from the
first frame, recapture its step screenshots, re-run every check. Keep a list
(flow, take number, reason, fix) in `$OUT/.work/retakes.md` for the final
report. Never splice, trim or speed up a take.
