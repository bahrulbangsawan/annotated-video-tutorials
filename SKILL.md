---
name: annotated-video-tutorials
description: Record an annotated HD video tutorial for every user flow and every user role of a web app, product-tour style (dimmed page, spotlight on the element in use, a short written explanation card per step), with agent-browser. Also writes versioned UX flow definitions, a screenshot of every route × state and every tutorial step, captions, one guide per video, optional TTS narration, and a coverage matrix, all inside the project; fixes functional and visual bugs before recording; re-records only changed flows on later runs. Runs inside the 100x workflow with the emilkowalski design skills and a /goal check. Use this whenever someone wants tutorial videos, walkthrough or demo recordings, product-tour videos, onboarding or training videos, a video user manual, "record every flow", screenshot documentation of every page, or to refresh existing tutorials after a UI change, in any language (e.g. "buat video tutorial untuk semua alur aplikasi"), even if they do not say "annotated" or name agent-browser.
---

# Annotated Video Tutorials for Every User Flow

You will produce, for one web project, a complete and versioned tutorial set:
one flow definition, one annotated video and one guide per user flow, covering
every feature, state and role, plus route and step screenshots. Each video is a
single continuous take in which a tour overlay, drawn live in the page, dims
the screen, spotlights the element in use and explains each step in writing,
so a viewer with the sound off who has never seen the app can follow it.

This is a long run (hours, often 100+ turns). It succeeds when the transcript
ends with a `GOAL CHECK` block where every line is PASS and proven by command
output. Read this file fully once, then open each reference when its phase
starts. Everything not stated here is in `references/`.

## How the run is launched

The human normally launches it like this (give them these lines if they ask
how to start, or if something below is missing):

```
npm install -g github:DeadInternetStudios/100x-engineer-skill
100x install && 100x doctor
npx skills@latest add emilkowalski/skills
# start Claude Code in the project in auto mode, run /100x-setup once, then:
/100x <request naming this skill and any parameters>
/goal Claude has printed a section titled "GOAL CHECK" where every line is PASS and each line shows the command output that proves it: (1) `100x doctor` passes and `100x finish` exits 0; (2) every required emilkowalski skill is installed and was invoked at least once, listed with the phase it was used in; (3) flows in manifest.json = videos per language = guides per language = caption files per language; (4) an ffprobe table shows every video at the required resolution, H.264, 30 fps and the required audio stream count; (5) BUGS.md has zero open entries, each one fixed-and-verified or blocked-with-reason; (6) COVERAGE.md has no row without a video, timestamp and route screenshot or a written reason; (7) the production build output contains no tour helper or recording mode. Or stop after 200 turns and print GOAL CHECK with the failing lines marked FAIL.
```

If this skill was triggered without `/100x`, load the `100x` skill yourself
and run this task through its phases. If no `/goal` is active, print the
`/goal` line above, ask the human to send it, and keep working: only the
human can type it.

**The goal evaluator reads only this conversation.** It runs no commands and
opens no files. Every claim you make (installed, passed, matches, fixed) must
be followed by the command output that proves it. A bare "done" counts as
nothing.

## Step 1: Resolve parameters (before any other work)

Take values from the invocation message. Ask for every missing value in ONE
batch (AskUserQuestion, up to 4 questions per call; use two calls back to back
only if needed), then never ask again; use the defaults for anything still
unanswered.

| Parameter | Values | Default |
|---|---|---|
| `LANGUAGE` | `en`, `id`, any BCP-47 code; several allowed (one full set per language) | ask |
| `SOUND` | `off` (written explanations only) or `on` (narration + written) | ask |
| `TTS_PROVIDER` | `elevenlabs` or `gemini` (only if `SOUND=on`) | ask |
| `TTS_VOICE` | voice name/ID per language (only if `SOUND=on`) | provider default for that language |
| `VIEWPORTS` | `desktop` (1920x1080), `mobile` (390x844), or both | `desktop`; add `mobile` for a responsive end-user UI |
| `SCOPE` | `all`, or features, flows, routes | `all` on first run; changed flows when a manifest exists |
| `OUTPUT_DIR` | folder inside the project | `tutorials/` |
| `KEEP_OLD_VERSIONS` | `yes` / `no` | `no` |

## Bundled tools (use them; do not rewrite them)

All paths are relative to this skill's folder. Run them from the project root.
Each was tested end to end with agent-browser 0.43 (real take, captions,
guide, manifest, mux, probes).

| File | Use |
|---|---|
| `assets/tour/tour.js` | The recording-only tour overlay (`window.__tour`). Injected by agent-browser, never bundled into the app, so production cannot contain it. Spotlight + anchored card + centred cards, live tracking, placement that avoids the target and `avoid` elements, self-audit. One motion spec for all videos. |
| `scripts/play_take.mjs` | Plays a step script through agent-browser: viewport, settle, opening card, every step (scroll → spotlight + card → reading hold → action with a visible gliding pointer → result hold), closing card. `--mode rehearse` or `record`. Writes real timings and the text actually shown. Exit 2 = discard the take. |
| `scripts/validate_scripts.py` | Lints step scripts: 40/160 limits, 1-2 sentences, required cards, selectors, placeholder data; prints holds and estimated length. |
| `scripts/visual_checks.js` | In-page scripted visual QA (overflow, off-screen, clipped text, overlapping controls, broken images). `agent-browser eval --stdin < scripts/visual_checks.js` |
| `scripts/contact_sheet.py` | One frame per card (settled + after result) tiled, for review by eye. |
| `scripts/make_vtt.py` | Captions from script + accepted timings, one cue per card, word for word. |
| `scripts/make_guide.py` | Guide from script + timings + manifest (en/id headings built in; `guideLabels` for others). |
| `scripts/narration.py` | `SOUND=on`: `prep` (loudness -16 LUFS, silence/clipping check, durations into script), `mux` (place clips at real card starts, `-c:v copy`, verify hash/streams/duration/audibility). |
| `scripts/manifest_tool.py` | `fingerprint`, `record` (sha256, duration, script hash), `diff` (update runs), `bump` (version + dated changelogs), `refresh-fingerprint`. |
| `scripts/probe_videos.py` | GOAL CHECK line 4 ffprobe table. |
| `scripts/verify_outputs.py` | GOAL CHECK lines 3, 5, 6 + word-for-word + step screenshots. |
| `scripts/check_prod_build.sh` | GOAL CHECK line 7 scan of the production build output. |
| `scripts/preflight.sh` | Phase 0 proof of every tool and version. |
| `assets/templates/` | `flow.md`, `BUGS.md`, `COVERAGE.md`, `SKILLS_USED.md`, `CHANGELOG.md`, `README.md`, `manifest.json`, `step-script.example.json`, `tour-config.example.json`. |

Copy the skill's `scripts/` and `assets/tour/` paths into a shell variable
once (e.g. `AVT=<skill dir>`) and call them by absolute path. Keep working
files (timings, contact sheets, logs) in `OUTPUT_DIR/.work/`.

## Hard rules, and why they exist

1. **Discover, do not assume.** No framework, route, role or run command is
   given. Read README, `CLAUDE.md`/`AGENTS.md`, package scripts, router, auth
   and seed code. Guessing produces videos of flows that do not exist.
2. **agent-browser only** for all browsing, recording and screenshots of the
   tutorials (100x may use its own browser for its review). Run
   `agent-browser --help` and `<cmd> --help` before first use; when a flag
   named here is missing, use the equivalent and list the substitution in the
   final report. Verified commands: `references/agent-browser.md`.
3. **Install what is missing** without asking: the three required skills and
   commands, agent-browser and its browser, ffmpeg/ffprobe, project
   dependencies, TTS needs. If an install needs privileges, credentials or
   human input you lack, stop and report exactly what is missing.
4. **HD quality.** 1920x1080 or 390x844 at device scale factor 1, .mp4,
   H.264, 30 fps, pointer visible. PNG screenshots, never resized, same
   viewport and scale as their video. `ffprobe` every video.
5. **One continuous take, annotated live.** No cuts, trims, joins, speed
   changes or re-encoding. A wrong take (misclick, unplanned error, stall,
   typo, misplaced or clipped card) is discarded and the whole flow is
   recorded again. The only post-processing allowed is the audio mux.
6. **Fix before recording.** Never record a flow with a known functional or
   visual bug, and never hide one with recording-only CSS, a workaround click
   path or a retake that avoids it. The tutorial is a promise that the flow
   works as shown.
7. **No dev tools on screen** (see Clean screen).
8. **Local or disposable dev environment only.** Never create, edit or delete
   production data. If only a production URL is reachable, stop and report.
9. **Project folder only.** Every output under `OUTPUT_DIR`; no uploads.
   Other allowed writes: tool/skill installs, `.100x/`, `verify/ledger.tsv`,
   `DESIGN.md` from `learn-taste`, recording-mode wiring, and bug fixes.
10. **Realistic, fictional data** for the app's domain and locale: plausible
    names, addresses, phone numbers, ID formats, amounts, dates; tidy sample
    documents marked as examples. Never "test", "asdf", "lorem ipsum", "John
    Doe", or a real person's identity. Any token shown is created for the take
    and revoked after.
11. **Human pace.** Type character by character, scroll smoothly, hold cards
    long enough to read (rules in the annotation spec). `play_take.mjs` does this.
12. **Language.** Cards, narration, captions and guides are in `LANGUAGE`. If
    the app supports that locale, switch the UI to it for the take; otherwise
    keep the app's language and quote UI labels exactly as shown.
13. **Fonts ready.** Wait for web fonts and a settled page before every
    screenshot and recording start (`play_take.mjs` awaits `document.fonts.ready`
    and network idle).
14. **No git commits** unless the human asks. Fixes stay uncommitted and are
    listed in the final report. If a 100x step would commit or push, skip it
    and note that.

## Required skills and commands

All three are mandatory; the run is invalid if one is missing, unverified or
unused. Details, install steps and the skill-to-use table:
`references/required-tooling.md`.

- **100x** drives the run. Read its installed skill files and `docs/cli.md`
  before starting and follow its workflow as it defines it. Phase mapping:
  Plan = Phase 0+1 · Core = tour helper, recording mode and one throwaway take
  carried end to end · Build = Phase 2+3 · Polish = both bug gates, contact
  sheets, Phase 4, using emilkowalski skills · Test = every probe, hash, count
  and word check plus the project's tests · Review = second-model review of
  every code change, contact sheets and screenshots · Finish = `100x finish`
  exits 0 · Report = 100x report + this skill's final report. Record every
  verification in `verify/ledger.tsv` the way 100x requires. Resume an
  interrupted run with `/100x-continue`; never redo flows already accepted in
  `manifest.json`.
- **emilkowalski/skills**: `emil-design-eng`, `animate`, `choreograph`,
  `review-animations`, `animation-performance`, `break-ui`, `mobile-native`,
  `apple-design`, `ask-emil`, `learn-taste`. Each must be invoked at least once
  for its stated purpose. They fix defects and shape the overlay; they do not
  license redesigning screens that have no finding in `BUGS.md`.
- **`/goal`**, typed by the human (Claude Code 2.1.139+).

Keep `OUTPUT_DIR/SKILLS_USED.md` from the first minute: one row per skill or
command invocation (name, version or commit, phase, flow, purpose, outcome).
It is the evidence for GOAL CHECK line 2.

At the end of every 100x phase print a `PROGRESS` block (template in
`references/goal-check.md`): done, remaining, counts so far.

## The phases

### Phase 0 — Settings and preflight (100x Plan)
1. Resolve parameters (Step 1).
2. Verify and install the required skills and tools, then run
   `bash $AVT/scripts/preflight.sh [--sound on]` and keep its output in the
   transcript. It must end `preflight PASS`. If `/100x-setup` was never run on
   this machine, stop and ask the human to run it (it needs their answers).
   If emilkowalski skills were installed during this session and are not
   invocable, stop and ask the human to restart the session and resend.
3. Create `OUTPUT_DIR` from `assets/templates/` and start `SKILLS_USED.md`.
4. Start the app locally the way the project documents; prove it responds
   (`curl -sS -o /dev/null -w '%{http_code}' <url>`). Confirm the URL is local
   or a disposable dev environment.
5. Run type: first run (no `manifest.json`) or update run (see Versioning).

### Phase 1 — Routes, roles, states and flows (100x Plan)
Read `references/discovery-and-flows.md`. In short:
- List every route of every front end (including layout, error, not-found and
  permission-denied routes) from the router or routes folder, every role and
  how it signs in locally, and every state of each route.
- Group routes and actions into flows named by the user's goal ("Add User",
  "Approve Request"). One flow = one video. Number them `01..NN`; numbers are
  permanent.
- Write `flows/NN-slug.md` per flow (template), `COVERAGE.md` (one row per
  route × state), and the step script `scripts/NN-slug.<lang>.json` for every
  flow, language and viewport. Run `validate_scripts.py` on all of them.
- Recording may start only when every coverage row has a flow and a planned
  screenshot (or a written reason) and every flow has a definition and a
  complete, valid script. An unreachable state gets its own short flow or a
  written reason in its row.

### Phase 2 — Data, clean screen, recording mode, tour overlay (100x Core → Build)
Read `references/recording.md`.
- Capture empty-state route screenshots first, then seed realistic data on
  the local database only (UI, API or seed scripts). One account per role;
  each flow runs as the role that really performs it. Order flows so data
  creators run before data consumers.
- Clean screen: find and hide every development surface (framework dev
  indicators and error overlays, query/router/state devtools, debug toolbars,
  profiler bars, dev sign-in or persona panels, feature-flag panels,
  hot-reload badges, preview banners, feedback toolbars). Preference: the
  tool's own config/env switch → a project recording-mode flag that only works
  in non-production builds (e.g. `?record=1`; pass `--record-param record=1`
  to the driver) → as last resort the `hide` list in the tour config. Hidden
  tools stay usable by you. Close cookie banners, chat teasers, toasts and
  popups that are not part of the flow. Sign in before recording unless the
  flow is sign-up or login.
- Overlay: write `OUTPUT_DIR/.work/tour-config.json` once from the app's
  design tokens (font, surface, text, accent, radius). Shape the motion with
  `emil-design-eng`, `animate` and `choreograph` (edit `MOTION` in a copy only
  if they call for it; the values stay shared by all videos). Test on one
  desktop and one mobile page, then pass `review-animations` and fix every
  finding before the first real take.
- Core gate: carry one throwaway take end to end (record → probe → contact
  sheet → captions → guide → mux if `SOUND=on`) and decide Method A or B
  (screenshot during take vs during rehearsal) from the frames around a
  mid-take screenshot.

### Phase 3 — Rehearse, fix, record (100x Build, Polish, Test)
For each flow × language × viewport, in data-dependency order:
1. Rehearse (`play_take.mjs --mode rehearse`) and run both bug gates
   (`references/bug-gates.md`): functional (errors, failed requests, wrong
   data, broken redirects, missing permission checks) and visual
   (`visual_checks.js`, `break-ui` on the flow's screens then reset that data,
   and a screenshot of every step inspected by eye). Log every finding in
   `BUGS.md`, hand it to a fixing agent through 100x Build and Review, re-run
   the rehearsal, record status and verdict. Repeat until clean. High-risk
   fixes (schema migrations, auth, payments, product decisions): mark the
   flow `blocked` with the reason and move on.
2. `SOUND=on`: generate clips, `narration.py prep` (`references/audio.md`).
3. Sign in as the right role, then record:
   `node $AVT/scripts/play_take.mjs --script <script> --base-url <url> --mode record --video <videos/lang/NN-slug.mp4 | .silent.mp4 when SOUND=on> --timings OUTPUT_DIR/.work/timings/<lang>/NN-slug.json --theme OUTPUT_DIR/.work/tour-config.json [--shots OUTPUT_DIR/screenshots/steps/<lang>/NN-slug] [--record-param record=1] --contact-sheet --contact-dir OUTPUT_DIR/.work/contact/<lang>`
4. Check the take: `probe_videos.py`, `contact_sheet.py` plus agent-browser's
   own contact sheet, looked at by eye: right element spotlighted on every
   step, card fully visible and never over its target or result, counters
   1..N with no gap, no dev surface, error, clipped text or wrong data. Card
   text matches the script word for word (`verify_outputs.py` checks it). Any
   problem: fix the cause, re-record the whole flow, recapture its step
   screenshots. Note every discarded take and why.
5. Accepted take → `make_vtt.py`, `narration.py mux` if `SOUND=on`,
   `manifest_tool.py record`, ledger entry.

### Phase 4 — Route screenshots (100x Polish)
One full-page screenshot per `COVERAGE.md` row (`references/deliverables.md`):
overlay cleared, recording mode on, the role that really sees that state,
realistic data, fonts and data settled; `desktop` always, `mobile` for front
ends in `VIEWPORTS`, `dark` wherever a dark mode exists. Check dimensions, no
dev surface, no clipped or missing text, no placeholder data, no spinner
unless the state is `loading`. Never substitute another state's image; write
the reason instead.

### Phase 5 — Guides and index
`make_guide.py` for every video; then `README.md` (index by role with version,
duration, languages, links to video, guide and flow; retired and blocked flows
listed apart; links to COVERAGE, BUGS, CHANGELOG, SKILLS_USED, manifest). Fill
the timestamp column of `COVERAGE.md` from the final timings.

### Phase 6 — Review, finish, goal check (100x Review, Finish, Report)
100x Review over all code changes, contact sheets and screenshots; fix every
finding (a fix that changes a recorded screen re-records that flow). Run
`learn-taste` to save the run's design corrections to `DESIGN.md`. Run
`100x finish` (must exit 0). Then print `GOAL CHECK` and the final report,
exactly as in `references/goal-check.md`.

## Annotation spec (what every video must look like)

Full spec and authoring rules: `references/discovery-and-flows.md` (scripts)
and `references/recording.md` (overlay). The overlay already enforces most of it.

- Each step: dimmed backdrop, spotlight cut-out around the ONE element the
  step is about (few px padding, rounded corners), and a card anchored to it
  with a pointer arrow showing a localised counter ("Step 3 of 9"), a title
  (≤ 40 chars, what the step does) and an explanation (1-2 sentences, ≤ 160
  chars, what to do and why, addressed to the viewer). No buttons on cards.
- Opening card, centred: tutorial title, who it is for, what to prepare.
  Closing card, centred: "Done" (localised), what was accomplished, what
  happens next.
- Per step: scroll target into view → spotlight + card → hold ≥ 2.5 s + 1 s
  per 15 characters of card text (and ≥ narration clip + 0.5 s when
  `SOUND=on`) → perform the action with spotlight and card visible → hold the
  result ~1.5 s → move the spotlight to the next element, never to one off
  screen.
- Results and states are steps of their own: a validation message, a success
  message, a status badge, a downloaded file each get a spotlight and card.
- Moments outside the page (OS file picker, passkey prompt, a download
  opening) get a centred numbered card just before them (`"centered": true`).
- App typeface and tokens; card text ≥ 18 px desktop, ≥ 15 px mobile, strong
  contrast; card on the side with most free space (above/below on mobile);
  card and spotlight never clipped; pointer always above the overlay.
- The script is the single source for cards, captions and guide steps; the
  three match word for word.

## Versioning (summary)

`manifest.json` indexes every flow: number, slug, title, status
(`active`/`blocked`/`retired`), `MAJOR.MINOR.PATCH` version, roles, routes,
source globs and their fingerprint, and per language × viewport the script
hash, video path, SHA-256, duration, date, sound mode and TTS. MAJOR = steps
added/removed/reordered or routes changed; MINOR = same steps, new take
needed; PATCH = guide/caption/narration fix, no new take. Every bump adds a
dated entry to the flow's changelog and `CHANGELOG.md` (`manifest_tool.py bump`).
Update runs touch only changed and new flows and keep unchanged files
byte-identical. Full rules: `references/versioning.md`.

## Done means

The run ends with `GOAL CHECK` (template and exact commands in
`references/goal-check.md`), one line per item, PASS or FAIL, each followed by
its proof:

1. `100x doctor` passes and `100x finish` exits 0.
2. Every required emilkowalski skill installed and invoked at least once
   (`SKILLS_USED.md` summary by skill and phase).
3. Flows in `manifest.json` = videos = guides = captions per language;
   manifest hashes match the files.
4. `ffprobe` table: resolution, H.264, 30 fps; 0 audio streams (`SOUND=off`)
   or exactly 1 with a video stream identical to the silent take (`SOUND=on`).
5. `BUGS.md` has zero open entries.
6. `COVERAGE.md` has no row without video, timestamp and route screenshot or
   a written reason.
7. The production build output contains no tour helper and no recording mode.

Then the final report. Never mark a line PASS without its output, and say
plainly what could not be verified.

## Reference files

| File | Read it |
|---|---|
| `references/required-tooling.md` | Phase 0: 100x, emilkowalski skills (who does what), `/goal`, SKILLS_USED format |
| `references/discovery-and-flows.md` | Phase 1: route/role/state discovery, flow grouping, step script format and copywriting |
| `references/recording.md` | Phase 2-3: data, clean screen, recording mode, tour config, throwaway take, take procedure and checks |
| `references/bug-gates.md` | Phase 3: functional and visual gates, BUGS.md entries, fixing loop, blocked flows |
| `references/audio.md` | `SOUND=on` only |
| `references/versioning.md` | Manifest schema, version levels, update runs, archive |
| `references/deliverables.md` | File layout and naming, Phase 4 route screenshots, Phase 5 guides and README |
| `references/goal-check.md` | PROGRESS block, GOAL CHECK commands, final report template |
| `references/agent-browser.md` | Verified agent-browser commands and gotchas |
