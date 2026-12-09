---
name: annotated-video-tutorials
description: Record an annotated HD video tutorial for every user flow and role of a web app, product-tour style (dimmed page, spotlight on the element in use, a written explanation card per step, optional narration synced to each card), with agent-browser, on localhost or production. Runs in gated stages - setup, a plan of every route, flow and video for the user to approve, two screenshot review rounds that fix bugs, AI slop, layout shift, empty dropdowns and wrong validation before recording, then HD takes - and writes versioned flow docs, screenshots, captions, guides and a coverage matrix, re-recording only changed flows later. Uses parallel subagents with a CPU/memory guard, 100x, the emilkowalski and impeccable skills and /goal. Use it whenever someone wants tutorial, walkthrough, demo, onboarding or training videos, a video user manual, screenshots of every page, or to refresh tutorials after a UI change, in any language (e.g. "buat video tutorial untuk semua alur aplikasi"), even without saying "annotated".
---

# Annotated Video Tutorials for Every User Flow

You will produce, for one web app, a complete and versioned tutorial set: one
flow definition, one annotated video and one guide per user flow, covering
every feature, state and role, plus route and step screenshots. Each video is
a single continuous take in which a tour overlay, drawn live in the page, dims
the screen, spotlights the element in use and explains each step in writing,
so a viewer with the sound off who has never seen the app can follow it.

The run moves through six stages. Two of them end at a gate where the human
decides, because a tutorial set is only as good as the plan behind it and the
app it shows: recording a confused plan or a buggy screen wastes hours of takes.

```
1 Setup ──► 2 Plan approved? ──► 3 Review round 1: find + fix ──► 4 Review round 2: confirm + words + sound ──► 5 Record HD ──► 6 Deliver + human review
              ▲   │ revise                │ ask which animations to build
              └───┘
```

This is a long run (hours, often 100+ turns). It succeeds when the human has
the videos in `OUTPUT_DIR/videos/` to review and the transcript holds a
`GOAL CHECK` block where every line is PASS and proven by command output. Read
this file fully once, then open each reference when its stage starts.

## How the run is launched

The human normally launches it like this (give them these lines if they ask
how to start):

```
npm install -g github:DeadInternetStudios/100x-engineer-skill
100x install && 100x doctor
npx skills@latest add emilkowalski/skills
# start Claude Code in the project in auto mode, run /100x-setup once, then:
/100x <request naming this skill and any parameters>
/goal Claude has printed a section titled "GOAL CHECK" where every line is PASS and each line shows the command output that proves it: (1) `100x doctor` passes and `100x finish` exits 0; (2) every required skill (100x, agent-browser, impeccable and every emilkowalski skill listed in the annotated-video-tutorials skill) is installed and was invoked at least once, listed with the stage it was used in; (3) flows in manifest.json = videos per language = guides per language = caption files per language; (4) an ffprobe table shows every video at the required resolution, H.264, 30 fps and the required audio stream count; (5) BUGS.md has zero open entries, each one fixed-and-verified or blocked-with-reason; (6) COVERAGE.md has no row without a video, timestamp and route screenshot or a written reason; (7) neither the production build output nor the live production pages contain the tour helper or a recording mode. Or stop after 200 turns and print GOAL CHECK with the failing lines marked FAIL.
```

If this skill was triggered without `/100x`, load the `100x` skill yourself
and run the task through its phases. If no `/goal` is active, print the line
above, ask the human to send it, and keep working: only the human can type it.

**The goal evaluator reads only this conversation.** It runs no commands and
opens no files. Every claim (installed, passed, matches, fixed) must be
followed by the command output that proves it. A bare "done" counts as nothing.

## Parameters

Asked in Stage 1, all in ONE batch (AskUserQuestion takes up to 4 questions per
call; use a second call back to back only if needed). A follow-up question is
allowed only for values that depend on an answer (production URL and tutorial
accounts, the TTS key). Everything else gets a decided default that is written
into the plan document, where the human can change it before approving.

| Parameter | Values | Default |
|---|---|---|
| `TARGET` | `localhost` (the project's dev apps on this machine) or `production` (the live site) | ask |
| `LANGUAGE` | `en`, `id`, any BCP-47 code; several allowed (one full set per language) | ask |
| `SOUND` | `off` (written explanations only) or `on` (narration + written) | ask |
| `TTS_PROVIDER` | `elevenlabs` or `gemini` (only if `SOUND=on`) | ask |
| `TTS_VOICE` | voice name/ID per language (only if `SOUND=on`) | provider default for that language, decided in the plan |
| `VIEWPORTS` | `desktop` (1920x1080), `mobile` (390x844), or both | `desktop`; add `mobile` for a responsive end-user UI |
| `SCOPE` | `all`, or features, flows, routes | `all` on first run; changed flows when a manifest exists |
| `OUTPUT_DIR` | folder inside the project | `tutorials/` |
| `KEEP_OLD_VERSIONS` | `yes` / `no` | `no` |

`TARGET` changes what you may do. Read `references/targets.md` as soon as it is
answered: on `localhost` every dev app of the project must be running with its
port up; on `production` writes are limited to what the human approves in the
plan, with dedicated tutorial accounts and cleanup.

## Bundled tools (use them; do not rewrite them)

Paths are relative to this skill's folder. Set `AVT=<skill dir>` once and call
them by absolute path from the project root. Keep working files in
`OUTPUT_DIR/.work/`.

| File | Use |
|---|---|
| `scripts/preflight.sh` | Stage 1 proof of every tool, skill and version. |
| `scripts/check_apps.py` | Stage 1 and before every recording session: every app answers; on localhost every dev port is listening (`--scan` lists listening ports to find apps you missed). |
| `scripts/resource_guard.py` | Machine safety for parallel subagents: `watch` (background monitor + PAUSE flag), `wait --kind light/browser/recorder`, `slots`, `status`. |
| `assets/tour/tour.js` | The recording-only tour overlay (`window.__tour`), injected by agent-browser, never bundled into the app. Spotlight, anchored card, centred cards, live tracking, collision-free placement, self-audit. |
| `scripts/play_take.mjs` | Plays a step script through agent-browser, `--mode rehearse` or `record`: opening card, every step (scroll → spotlight + card → reading hold → action with a gliding visible pointer → result hold), closing card. Writes real timings and the text shown. Exit 2 = discard the take. |
| `scripts/review_sheet.py` | Stage 3 and 4 review sheet: every flow's step screenshots beside their card text, with wording checks (`index.html` + `REVIEW.md`). |
| `scripts/validate_scripts.py` | Lints step scripts: 40/160 limits, 1-2 sentences, required cards, selectors, placeholder data; prints holds and estimated length. |
| `scripts/visual_checks.js` | In-page visual QA (overflow, off-screen, clipped text, overlapping controls, broken images). |
| `scripts/contact_sheet.py` | One frame per card (settled + after result) tiled, for review by eye. |
| `scripts/make_vtt.py` | Captions from script + accepted timings, word for word. |
| `scripts/make_guide.py` | Guide per video from script + timings + manifest. |
| `scripts/narration.py` | `SOUND=on`: `prep` (48 kHz, -16 LUFS, silence/clipping check, durations into the script), `mux` (clips at the real card starts, `-c:v copy`, AAC 256 kbps) and the per-card **sync table**. |
| `scripts/manifest_tool.py` | `fingerprint`, `record`, `diff` (update runs), `bump` (versions + dated changelogs). |
| `scripts/probe_videos.py` | GOAL CHECK line 4 ffprobe table. |
| `scripts/verify_outputs.py` | GOAL CHECK lines 3, 5, 6 + word-for-word + step screenshots. |
| `scripts/check_prod_build.sh` | GOAL CHECK line 7 scan of build output (and saved production HTML). |
| `assets/templates/` | `PLAN.md`, `flow.md`, `BUGS.md`, `COVERAGE.md`, `SKILLS_USED.md`, `CHANGELOG.md`, `README.md`, `manifest.json`, `step-script.example.json`, `tour-config.example.json`. |

## Work in parallel, but keep the machine safe

Use subagents for every stage: discovery per front end, rehearsal and
screenshots per flow, one design skill per review pass, one fixer per bug area,
wording review per language, TTS per flow, post-processing per video. You stay
the orchestrator: you hold the plan, ask the human, decide, and are the only
writer of `PLAN.md`, `BUGS.md`, `COVERAGE.md`, `manifest.json` and
`SKILLS_USED.md`, so parallel work never overwrites shared files. Subagents
return short summaries and write their own files under `OUTPUT_DIR/.work/`.

Browsers and recorders are heavy, and a crashed laptop loses the run. So:

1. At the start of Stage 1, start the monitor in the background and leave it
   running for the whole run:
   `python3 $AVT/scripts/resource_guard.py --state-dir OUTPUT_DIR/.work/resources watch --interval 5`
2. Before spawning work, check room: `resource_guard.py slots --kind browser`
   (or `light`, `recorder`). Spawn at most that many. Every subagent brief
   says: run `resource_guard.py wait --kind <kind>` before opening a browser,
   use its own `--session <name>`, and close that session when done.
3. If `OUTPUT_DIR/.work/resources/PAUSE` exists, start nothing new until the
   watcher lifts it. Never kill the human's processes to make room.
4. Only one take records at a time, and no other browser work runs during a
   take: a busy CPU drops frames.
5. On `TARGET=production`, at most one browser session talks to the live site
   at a time, so tutorials never load a real service.

Safe area, slot costs and how to brief subagents: `references/parallel-work.md`.

## Hard rules, and why they exist

1. **Discover, do not assume.** No framework, route, role or run command is
   given. Read README, `CLAUDE.md`/`AGENTS.md`, package scripts, router, auth
   and seed code. Guessing produces videos of flows that do not exist.
2. **agent-browser only** for all browsing, recording and screenshots of the
   tutorials. Load its skill (`agent-browser skills get core`), run
   `agent-browser --help` and `<cmd> --help` before first use; when a flag named
   here is missing, use the equivalent and list the substitution in the final
   report. Verified commands: `references/agent-browser.md`.
3. **Install what is missing** without asking (Stage 1 list). If an install
   needs privileges, credentials or human input you lack, stop and say exactly
   what is missing.
4. **HD quality.** Video 1920x1080 or 390x844 at device scale factor 1, .mp4,
   H.264, 30 fps, pointer visible. Sound (when on) 48 kHz, AAC 256 kbps,
   loudness about -16 LUFS, in sync with every card. PNG screenshots, never
   resized, same viewport and scale as their video.
5. **One continuous take, annotated live.** No cuts, trims, joins, speed
   changes or re-encoding. A wrong take is discarded and the whole flow is
   recorded again. The only post-processing allowed is the audio mux.
6. **Fix before recording.** Never record a flow with a known functional or
   visual bug, and never hide one with recording-only CSS, a workaround click
   path or a retake that avoids it. The tutorial promises the flow works as shown.
7. **No dev tools on screen** (Stage 3, clean screen).
8. **Respect the target.** `localhost`: change local data freely, but only
   local. `production`: never touch real users' data; create, edit or delete
   only what the approved plan lists, with the tutorial accounts, and clean it
   up afterwards; never send real email, SMS or payments. Details:
   `references/targets.md`.
9. **Project folder only.** Every output under `OUTPUT_DIR`; no uploads. Other
   allowed writes: tool/skill installs, `.100x/`, `verify/ledger.tsv`,
   `DESIGN.md` and `.impeccable/`, recording-mode wiring, seed data, and bug fixes.
10. **Realistic, fictional data** for the app's domain and locale: plausible
    names, addresses, phone numbers, ID formats, amounts, dates; tidy sample
    documents marked as examples. Never "test", "asdf", "lorem ipsum", "John
    Doe", or a real person's identity. Any token shown is created for the take
    and revoked after.
11. **Human pace.** Type character by character, scroll smoothly, hold cards
    long enough to read. `play_take.mjs` does this.
12. **Language.** Cards, narration, captions and guides are in `LANGUAGE`. If
    the app supports that locale, switch the UI to it for the take; otherwise
    keep the app's language and quote UI labels exactly as shown.
13. **Fonts ready.** Wait for web fonts and a settled page before every
    screenshot and recording start (`play_take.mjs` does this).
14. **No git commits** unless the human asks. Fixes stay uncommitted and are
    listed in the final report. Skip any 100x step that would commit or push.
15. **Secrets stay secret.** Never print, log or write an API key or password.
    The human puts keys in their environment themselves; you only check that
    they are set.
16. **No open questions at a gate.** When something is unclear, decide with a
    sensible default, write the decision and its reason into the plan, and let
    the human override it. The human should only ever have to say yes, or say
    what to change.

## Required skills and commands

All are mandatory; the run is invalid if one is missing, unverified or unused.
Install steps, versions and the full when-to-use table:
`references/required-tooling.md`.

- **100x** drives the run. Read its installed skill files and `docs/cli.md`
  first and follow its workflow as it defines it. Mapping: Plan = Stages 1-2 ·
  Core = overlay and one throwaway take carried end to end (start of Stage 3) ·
  Build = Stage 3 fixes · Polish = Stages 3-4 design work · Test = every probe,
  hash, count, word and sync check plus the project's tests · Review =
  second-model review of every code change, sheet and contact sheet · Finish =
  `100x finish` exits 0 · Report = 100x report + this skill's final report.
  Record every verification in `verify/ledger.tsv`. Resume with
  `/100x-continue`; never redo flows already accepted in `manifest.json`.
- **agent-browser** CLI and its skill (`npx skills add vercel-labs/agent-browser`).
- **emilkowalski/skills**, all of them. Required uses: `emil-design-eng`,
  `animate`, `choreograph`, `review-animations` for the overlay; the motion
  chain `remove-animations` → `improve-animations` →
  `find-animation-opportunities` → (human picks) → `animate` →
  `animation-performance` on the app; `break-ui`, `fix-layout-shift`,
  `interrupt-ui` on every flow; `mobile-native`, `apple-design`, `ask-emil`
  for findings; `learn-taste` at the end.
- **impeccable** (`npx impeccable install`): `/impeccable init` to set the
  design system, `npx impeccable detect` and `/impeccable critique`/`audit`
  for AI slop.
- **`/goal`**, typed by the human (Claude Code 2.1.139+).

Keep `OUTPUT_DIR/SKILLS_USED.md` from the first minute: one row per skill or
command invocation (name, version or commit, stage, flow, purpose, outcome).
At the end of every stage print a `PROGRESS` block (template in
`references/goal-check.md`).

## Stage 1 — Setup (100x Plan)

1. **Install everything** and prove it. agent-browser and its browser and
   skill, ffmpeg/ffprobe with libx264, 100x, all emilkowalski skills,
   impeccable, the project's own dependencies. Then run
   `bash $AVT/scripts/preflight.sh [--sound on]`; it must end `preflight PASS`.
   If `/100x-setup` was never run, ask the human to run it. If skills were
   installed during this session and are not invocable, ask the human to
   restart the session and resend.
2. **Start the resource monitor** (see "Work in parallel").
3. **Ask the parameters** in one batch: `TARGET`, `LANGUAGE`, `SOUND`, and
   `TTS_PROVIDER` when sound is on. Then the dependent follow-up only if
   needed: the production URL(s) and one tutorial account per role
   (`references/targets.md`), and, for sound, ask the human to put
   `ELEVENLABS_API_KEY` or `GEMINI_API_KEY` in their environment or a
   gitignored env file themselves; check only that it is set.
4. **Bring the target up.** `localhost`: find every dev app of the project
   (web, admin, API, auth, workers, mail catcher for OTP or magic links,
   storybook if a flow uses it), start each the way the project documents,
   and prove each one is up:
   `python3 $AVT/scripts/check_apps.py --target localhost --app web=http://localhost:3000 --app api=... [--scan]`.
   Every app must PASS and every port must be listening. `production`: the
   same script with `--target production`; nothing is started or changed.
5. **Set the design system.** Look for `DESIGN.md`, design tokens, a theme
   file or a component library. If there is no `DESIGN.md`, run
   `/impeccable init` to document the app's existing system (fonts, colours,
   radii, spacing, components) from the code; document, do not redesign. Write
   `OUTPUT_DIR/.work/tour-config.json` from it so the overlay uses the app's
   own font and tokens.
6. **Scan and write the plan document** `OUTPUT_DIR/PLAN.md` from
   `assets/templates/PLAN.md` (`references/discovery-and-flows.md`): every app
   and port, every route with its states, every role and how it signs in,
   every flow (number, title, role, routes, numbered step by step, states
   covered), the count of videos (flows × languages × viewports) and their
   estimated length (`validate_scripts.py` prints it), the data to seed, on
   production the exact records each flow will create and how they are cleaned
   up, the design-review plan, risks, and a "Decisions I made" list. Also
   write `flows/NN-slug.md`, `COVERAGE.md` and the draft step scripts, and run
   `validate_scripts.py` on them. Run type: first run, or update run when a
   `manifest.json` exists (`references/versioning.md`).

## Stage 2 — Plan approval gate

Show the human a short summary in chat (apps, flow list, video count, total
estimated length, decisions made) and the path to `PLAN.md`, then ask with
AskUserQuestion: **Approve and continue** / **Revise** (they say what) /
**Stop**. Do not continue until they approve.

When they ask for changes: apply them, then re-read the whole plan against
their feedback with a fresh reviewer subagent, because one change often
implies others (a renamed flow changes its scripts, a new role adds flows).
Fix what the reviewer finds, raise the plan version (`PLAN.md` v2, v3...), list
what changed, and ask again. Each round must be better than the last, never a
patch on a patch.

## Stage 3 — Review round 1: find and fix (100x Core, Build, Polish)

Read `references/design-review.md` and `references/bug-gates.md`.

1. **Core gate first.** Build the overlay config, shape its motion with
   `emil-design-eng`, `animate` and `choreograph`, pass `review-animations`,
   then carry one throwaway take end to end (record → probe → contact sheet →
   captions → guide → mux and sync check if `SOUND=on`) to prove the pipeline
   and choose Method A or B for step screenshots (`references/recording.md`).
2. **Clean screen and data.** Hide every dev surface (dev indicators, error
   overlays, devtools, debug toolbars, dev sign-in panels, flag panels,
   preview banners); prefer the tool's own switch, then a recording-mode flag
   that works only in non-production builds, then the overlay's `hide` list.
   Seed realistic data (localhost: seed scripts, API or UI; production: only
   the approved records, through the UI as the tutorial accounts). Capture
   empty states first.
3. **Screenshot every flow.** Rehearse every flow × viewport with its cards
   (`play_take.mjs --mode rehearse --shots OUTPUT_DIR/.work/review/round-1/shots/<flow>`),
   in parallel within the guard's browser slots, then build the sheet:
   `python3 $AVT/scripts/review_sheet.py --out-dir OUTPUT_DIR --round 1 --lang <lang> --shots-root OUTPUT_DIR/.work/review/round-1/shots`.
   Open `index.html` and look at every image.
4. **Evaluate everything** on the sheet and in the app: routes, components,
   forms, states and cards. In particular:
   - a dropdown or select with no options → seed realistic values first;
   - wrong validation (accepts bad input, rejects good input, unclear or
     missing message) → fix it in the app;
   - functional bugs (errors, failed requests, wrong data, broken redirects,
     missing permission checks);
   - AI slop by the impeccable criteria (`npx impeccable detect` on the source
     and on each URL at both viewports, plus `/impeccable critique`);
   - overlap, clipping, unclear text, usability problems, layout and visual
     bugs (`visual_checks.js`, `break-ui`, `fix-layout-shift`, `interrupt-ui`);
   - motion: run `remove-animations`, `improve-animations`,
     `find-animation-opportunities`, `animate`, `animation-performance` in
     that order, applying each one's fixes before starting the next, and ask
     the human which opportunities to build before `animate`;
   - every state (empty, loading, error, success, forbidden) and every card
     well designed and readable.
5. **Fix.** Log each finding in `BUGS.md`, fix it at the root through 100x
   Build and Review (one fixer subagent per area, never two on the same
   files), run the project's tests, lint and type checks, and re-check the
   screen. High-risk fixes (schema migrations, auth, payments, product
   decisions): mark the flow `blocked` with the reason and continue. On
   production, fixes are made in the local code; a flow whose fix is not yet
   deployed is `blocked: awaiting deploy` until the human deploys it.

## Stage 4 — Review round 2: confirm, words, sound (100x Polish, Test)

1. **Re-screenshot every flow** the same way into `round-2/shots` and build the
   round-2 sheet. Every round-1 finding must be visibly gone and nothing new
   broken. If something is still wrong, go back to Stage 3 for that flow.
2. **Evaluate the step-by-step wording** on the sheet, per language with a
   wording subagent: short, clear, one idea per card, says what to do and why,
   uses the exact UI labels, no filler. `review_sheet.py` flags length,
   sentence count and filler words; a human-quality read catches the rest.
   Rewrite, then `validate_scripts.py --strict` on every script.
3. **Final scripts and sound.** The step scripts are now final; they are the
   single source for cards, captions, guides and narration. If `SOUND=on`,
   generate one clip per card with the chosen provider (read its current API
   docs first), then `narration.py prep` to normalise them and write each
   clip's duration into the script so every card holds long enough
   (`references/audio.md`).

## Stage 5 — Record in HD (100x Build, Test)

Before each recording session, run `check_apps.py` again: a dev server that
died mid-run ruins takes. Then, for each flow × language × viewport, in
data-dependency order, one take at a time:

1. Sign in as the role that really performs the flow and record:
   `node $AVT/scripts/play_take.mjs --script <script> --base-url <url> --mode record --video <videos/lang/NN-slug.mp4, or .silent.mp4 when SOUND=on> --timings OUTPUT_DIR/.work/timings/<lang>/NN-slug.json --theme OUTPUT_DIR/.work/tour-config.json [--shots OUTPUT_DIR/screenshots/steps/<lang>/NN-slug] [--record-param record=1] --contact-sheet --contact-dir OUTPUT_DIR/.work/contact/<lang>`
2. Check the take: `probe_videos.py`, `contact_sheet.py` looked at by eye
   (right element spotlighted on every step, card fully visible and never over
   its target or result, counters 1..N, no dev surface, error, clipped text or
   wrong data), card text word for word (`verify_outputs.py`). Any problem:
   fix the cause and record the whole flow again. Note every discarded take.
3. `SOUND=on`: `narration.py mux ... --sync-out OUTPUT_DIR/.work/sync/<lang>/NN-slug.json`.
   It must print `SYNC OK`: each card's voice starts within 0.2 s of the card,
   ends before the step's action and before the next card, so what is heard
   always matches the spotlight on screen. Listen to at least one full video
   per language end to end as well. A failed sync means the script's holds or
   clips are wrong: fix them and record again, never shift the audio by hand.
4. Accepted take → `make_vtt.py`, `manifest_tool.py record`, ledger entry.
   Post-processing of accepted takes can run in parallel subagents while the
   next take records only if the guard still allows it (light slots).
5. On production, clean up every record the take created (approved cleanup
   path) and log it.

## Stage 6 — Deliver and hand over for review (100x Polish, Review, Finish, Report)

1. **Route screenshots:** one per `COVERAGE.md` row, overlay cleared, as the
   role that sees that state, `desktop` always, `mobile` where in
   `VIEWPORTS`, `dark` where offered (`references/deliverables.md`).
2. **Guides and index:** `make_guide.py` for every video, then `README.md`
   (index by role with version, duration, languages, links), the timestamp
   column of `COVERAGE.md`, `CHANGELOG.md`.
3. **Review and finish:** 100x Review over every code change, sheet and
   contact sheet; `learn-taste` to save the run's design corrections to
   `DESIGN.md`; `100x finish` (must exit 0); then `GOAL CHECK` and the final
   report exactly as in `references/goal-check.md`.
4. **Hand over:** the videos are in `OUTPUT_DIR/videos/<lang>/`. List each one
   with its duration, guide and contact sheet, open the folder for the human
   (`open` on macOS, `xdg-open` on Linux), and ask them to watch and review.
   Feedback on a video is a new round for that flow only: fix, re-record,
   bump its version (`manifest_tool.py bump`), re-run the checks.

## Annotation spec (what every video must look like)

Full spec: `references/discovery-and-flows.md` (scripts and copy) and
`references/recording.md` (overlay). The overlay enforces most of it.

- Each step: dimmed backdrop, spotlight around the ONE element the step is
  about, and a card anchored to it showing a localised counter ("Step 3 of
  9"), a title (≤ 40 characters, what the step does) and an explanation (1-2
  sentences, ≤ 160 characters, what to do and why). No buttons on cards.
- Opening card, centred: title, who it is for, what to prepare. Closing card,
  centred: "Done" (localised), what was accomplished, what happens next.
- Per step: scroll into view → spotlight + card → hold ≥ 2.5 s + 1 s per 15
  characters (and ≥ narration + 0.5 s) → act with spotlight and card visible →
  hold the result ~1.5 s → move to the next element, never to one off screen.
- Results and states are steps too: validation, success, a status badge, a
  downloaded file. Moments outside the page get a centred card just before.
- App typeface and tokens; text ≥ 18 px desktop, ≥ 15 px mobile; card never
  covers its target or result, never clipped; pointer always visible.
- Cards, captions, guide steps and narration come from one script and match
  word for word.

## Versioning (summary)

`manifest.json` indexes every flow: number (permanent), slug, title, status
(`active`/`blocked`/`retired`), `MAJOR.MINOR.PATCH` version, roles, routes,
source globs and fingerprint, and per language × viewport the script hash,
video path, SHA-256, duration, date, sound mode and TTS. MAJOR = steps or
routes changed; MINOR = same steps, new take; PATCH = guide, caption or
narration fix. Every bump adds a dated changelog entry. Update runs touch
only changed and new flows. Full rules: `references/versioning.md`.

## Done means

`GOAL CHECK` (template and commands in `references/goal-check.md`), one line
per item, PASS or FAIL, each followed by its proof:

1. `100x doctor` passes and `100x finish` exits 0.
2. Every required skill installed and invoked at least once (`SKILLS_USED.md`
   summary by skill and stage).
3. Flows in `manifest.json` = videos = guides = captions per language;
   manifest hashes match the files.
4. `ffprobe` table: resolution, H.264, 30 fps; 0 audio streams (`SOUND=off`)
   or exactly 1, video identical to the silent take and `SYNC OK` (`SOUND=on`).
5. `BUGS.md` has zero open entries.
6. `COVERAGE.md` has no row without video, timestamp and route screenshot or
   a written reason.
7. Neither the production build output nor the live production pages contain
   the tour helper or a recording mode.

Then the final report and the hand-over. Never mark a line PASS without its
output, and say plainly what could not be verified.

## Reference files

| File | Read it |
|---|---|
| `references/targets.md` | As soon as `TARGET` is known: localhost (all dev apps up) vs production (approved writes, tutorial accounts, cleanup, deploy-blocked flows) |
| `references/parallel-work.md` | Stage 1: subagent roles per stage, resource guard, safe area, subagent brief template |
| `references/required-tooling.md` | Stage 1: install and verify every tool and skill, when each skill must be used, SKILLS_USED format |
| `references/discovery-and-flows.md` | Stage 1: route/role/state discovery, flows, PLAN.md, step script format and copywriting |
| `references/design-review.md` | Stages 3-4: review rounds, impeccable AI-slop criteria, motion chain, break-ui / fix-layout-shift / interrupt-ui, forms and states, wording review |
| `references/bug-gates.md` | Stage 3: functional and visual gates, BUGS.md entries, fixing loop, blocked flows |
| `references/recording.md` | Stages 3-5: clean screen, recording mode, tour config, throwaway take, take procedure and checks |
| `references/audio.md` | `SOUND=on`: keys, clip generation, HD audio, mux, sync table |
| `references/versioning.md` | Manifest schema, version levels, update runs, archive |
| `references/deliverables.md` | File layout and naming, route screenshots, guides and README |
| `references/goal-check.md` | PROGRESS block, GOAL CHECK commands, final report template |
| `references/agent-browser.md` | Verified agent-browser commands and gotchas |
