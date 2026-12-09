---
name: annotated-video-tutorials
description: Records annotated HD video tutorials of a web app's user flows with agent-browser, product-tour style (dimmed page, spotlight on the element in use, a written card per step, optional synced narration). Works on localhost or production for every role and language. It plans every flow for approval, fixes bugs and AI slop before recording, then delivers videos, step and route screenshots, captions, guides and a coverage matrix, with timestamped history. When the app changes, it reads the git commits and re-records only the flows and screenshots the change touches, or all of them when a global navbar, sidebar or layout changed. Use it whenever someone wants tutorial, walkthrough, how-to, onboarding, training or demo videos of their app, a video user manual, screenshots of every page and state, or to update tutorials, screenshots or recordings after a feature or UI change, in any language (e.g. "buat video tutorial untuk semua alur aplikasi"). Not for editing existing footage or making marketing films.
metadata:
  version: "2.0.0"
  repository: https://github.com/bahrulbangsawan/annotated-video-tutorials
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

## Start or resume

Before any action, and again after every context compaction:

- **Update first**, unless a take is recording:
  `python3 $AVT/scripts/self_update.py`. It installs the newest version from
  GitHub when there is one (at most one check per 12 hours; `AVT_AUTO_UPDATE=0`
  turns it off) and never stops the run when offline. If it prints
  `UPDATE: updated`, re-read this file before doing anything else. Write the
  version it prints in the ledger header.

- `OUTPUT_DIR/.work/LEDGER.md` exists and the run is not delivered: you are
  resuming. Read its header, Decisions, feedback inbox and last two entries,
  plus `PLAN.md` and `manifest.json`, and continue from the next unfinished
  step. Never re-ask, restart, or redo an accepted take.
- `manifest.json` exists but no open ledger: an **update run**. Do not start
  from zero: read `references/history-and-updates.md` first.
- Neither: a first run. Copy `assets/templates/LEDGER.md` to
  `OUTPUT_DIR/.work/LEDGER.md` and start Stage 1.

The ledger, the intake message, fresh-context critics, measured-vs-eyeballed
numbers, progress notes and usage pacing are in `references/run-loop.md`
(adapted from the cook skill).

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

**Not on Claude Code?** The skill runs on any agent with a shell (Codex,
Cursor, pi, omp, OpenCode, Gemini CLI, Copilot, Windsurf, Cline, Amp...).
100x, `/goal` and AskUserQuestion are Claude Code features: read
`references/agents.md` first for what replaces each one (plain numbered
questions and a wait at each gate, sequential roles without subagents, the
100x phases run by hand with the same evidence, `GOAL CHECK` printed anyway),
and how to find this skill's folder.

**The goal evaluator reads only this conversation.** It runs no commands and
opens no files. Every claim (installed, passed, matches, fixed) must be
followed by the command output that proves it. A bare "done" counts as nothing.

## Parameters

Asked in Stage 1 in ONE intake message, each question with the default you
will use, so the human can answer by number or reply "defaults"
(`references/run-loop.md` section 2). If they already said to decide
everything, ask nothing: use the defaults and log them under Decisions. A
follow-up is allowed only for values that depend on an answer (production URL
and tutorial accounts, the TTS key). Every default is written into the plan,
where the human can change it before approving.

| Parameter | Values | Default |
|---|---|---|
| `TARGET` | `localhost` (the project's dev apps on this machine) or `production` (the live site) | `localhost` |
| `LANGUAGE` | `en`, `id`, any BCP-47 code; several allowed (one full set per language) | the app's default locale |
| `SOUND` | `off` (written explanations only) or `on` (narration + written) | `off` |
| `TTS_PROVIDER` | `elevenlabs` or `gemini` (only if `SOUND=on`) | ask when sound is on |
| `TTS_VOICE` | voice name/ID per language (only if `SOUND=on`) | provider default for that language, decided in the plan |
| `VIEWPORTS` | `desktop` (1920x1080), `mobile` (390x844), or both | `desktop`; add `mobile` for a responsive end-user UI |
| `SCOPE` | `all`, or features, flows, routes | `all` on first run; changed flows when a manifest exists |
| `OUTPUT_DIR` | folder inside the project | `tutorials/` |
| `KEEP_OLD_VERSIONS` | `yes` keeps replaced videos in `history/`; screenshots are always kept | `no` |

`TARGET` changes what you may do. Read `references/targets.md` as soon as it is
answered: on `localhost` every dev app of the project must be running with its
port up; on `production` writes are limited to what the human approves in the
plan, with dedicated tutorial accounts and cleanup.

## Bundled tools (use them; do not rewrite them)

Paths are relative to this skill's folder. Set `AVT=<skill dir>` (the folder
this `SKILL.md` was loaded from; `references/agents.md` shows how to find it
on any agent) once and call
them by absolute path from the project root. Keep working files in
`OUTPUT_DIR/.work/`.

| File | Use |
|---|---|
| `scripts/self_update.py` | Start of every run: update this skill to the latest release (`npx skills update`, or `git pull` for a clone). |
| `scripts/preflight.sh` | Stage 1 proof of every tool, skill and version. |
| `scripts/keys.py` | `SOUND=on`: finds the TTS key (environment, then the project's `.env.local`, `.env`, `.dev.vars`, then `~/.config/annotated-video-tutorials/.env`) without printing it; `check`, `where`, and `run -- <cmd>` to call the provider with the key injected and masked. |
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
| `scripts/manifest_tool.py` | `fingerprint`, `record`, `diff` (update runs), `bump` (versions + TIMESTAMPZ changelogs linked to the history run). |
| `scripts/impact.py` | Update runs: git commits since the last run → import graph → which flows and routes changed (`changed-global` when a navbar, sidebar, layout or theme changed, `changed-shared`, `changed-direct`, `verify`, `unchanged`). |
| `scripts/history.py` | Versioned screenshots and recordings: `start` a run `history/<TIMESTAMPZ>--<sha>/`, `stash` before overwriting, `check` (pixel compare, exit 0 = unchanged), `compare` (before \| after), `close`, `list`. |
| `scripts/side_by_side.mjs` | Before \| after image of screenshots (ported from cook, MIT). |
| `scripts/probe_videos.py` | GOAL CHECK line 4 ffprobe table. |
| `scripts/verify_outputs.py` | GOAL CHECK lines 3, 5, 6 + word-for-word + step screenshots. |
| `scripts/check_prod_build.sh` | GOAL CHECK line 7 scan of build output (and saved production HTML). |
| `assets/templates/` | `LEDGER.md`, `PLAN.md`, `flow.md`, `BUGS.md`, `COVERAGE.md`, `SKILLS_USED.md`, `CHANGELOG.md`, `README.md`, `manifest.json`, `step-script.example.json`, `tour-config.example.json`. |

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
15. **Secrets stay secret, even from you.** Never print, log or write an API
    key or password, and never open, cat, grep or source a file that holds
    one (`.env*`, `.dev.vars`, the shared key file, a `request_secret` file).
    `keys.py` is the only reader: it stores keys, checks them without showing
    them, and injects them into provider calls with the output masked.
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

100x and `/goal` exist only on Claude Code; on other agents follow
`references/agents.md` and say so in `SKILLS_USED.md` and the final report.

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
2. **Start the resource monitor** (see "Work in parallel"), the ledger, and
   the history run: `python3 $AVT/scripts/history.py start --out-dir OUTPUT_DIR --reason "First recording" --baseline`
   (an update run uses a reason naming what shipped, without `--baseline`).
3. **Intake**: one message, every open parameter with its default
   (`references/run-loop.md`). Then the dependent follow-up only if
   needed: the production URL(s) and one tutorial account per role
   (`references/targets.md`), and, for sound, the TTS key
   (`references/audio.md` step 5): `keys.py check`; if missing, ask whether
   to keep it in the **project env file** (`.env.local`, gitignored) or the
   **shared config** (`~/.config/annotated-video-tutorials/.env`), then get
   it through T3 Code's `request_secret` card (`delivery: "file"`) and
   `keys.py save --from-file`, or have the human run `keys.py save --prompt`
   in their own terminal. You use the key only through `keys.py run`: never
   read, print or source a file that holds it.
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
6. **Map what is global.** From the route screenshots and the code, list the
   components every screen shows (layout, navbar, sidebar, header, footer,
   theme, tokens, global CSS, fonts, locale files) in `manifest.json`
   `global.sources`, each route's source globs in `routes`, and mark flows
   whose screens hide the shell `"usesGlobal": false`. Update runs use this
   map to decide what a change touches.
7. **Scan and write the plan document** `OUTPUT_DIR/PLAN.md` from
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
AskUserQuestion (other agents: a numbered message, then end the turn and
wait): **Approve and continue** / **Revise** (they say what) / **Stop**. Do
not continue until they approve.

When they ask for changes: apply them, then re-read the whole plan against
their feedback with a fresh reviewer subagent, because one change often
implies others (a renamed flow changes its scripts, a new role adds flows).
Fix what the reviewer finds, raise the plan version (`PLAN.md` v2, v3...), list
what changed, and ask again. Each round must be better than the last, never a
patch on a patch. Log the human's exact words in the ledger's feedback inbox.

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
   Open `index.html` and look at every image, and have at least two
   fresh-context critics score the sheet against the rubric in
   `references/run-loop.md` (spotlight, card, words, screen; bar 9). Your own
   score never decides.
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
   wrong data), card text word for word (`verify_outputs.py`), and two
   fresh-context critics on the contact sheet with timecodes (pace too). Any
   problem or a dimension under the bar: fix the cause and record the whole
   flow again. Note every discarded take in the ledger. Before writing over
   an existing file, `history.py stash` it.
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
   `DESIGN.md`; `history.py compare` and `history.py close` (with
   `--prune-media` when `KEEP_OLD_VERSIONS=no`) so the run is in
   `history/HISTORY.md` and `manifest.json` `lastRun`; `100x finish` (must
   exit 0); then `GOAL CHECK` and the final report exactly as in
   `references/goal-check.md`.
4. **Hand over:** the videos are in `OUTPUT_DIR/videos/<lang>/`. List each one
   with its duration, guide and contact sheet, open the folder for the human
   (`open` on macOS, `xdg-open` on Linux), and ask them to watch and review.
   Feedback on a video is a new round for that flow only: log the exact words,
   fix, re-record, bump its version (`manifest_tool.py bump`), re-run the
   checks. A rating from the human ("this is a 6") sets the critics'
   calibration offset.

## Annotation spec (what every video must look like)

Full spec: `references/discovery-and-flows.md` (scripts, copy) and
`references/recording.md` (overlay, which enforces most of it).

- Each step: dimmed page, spotlight on the ONE element in use, a card with a
  localised counter, a title (≤ 40 characters) and 1-2 sentences (≤ 160
  characters: what to do and why). No buttons. Centred opening card (title,
  audience, what to prepare) and closing card ("Done", result, what next).
- Per step: scroll into view → spotlight + card → hold ≥ 2.5 s + 1 s per 15
  characters (and ≥ narration + 0.5 s) → act → hold the result ~1.5 s →
  move on. Results and states are steps too.
- App typeface and tokens, text ≥ 18 px desktop / 15 px mobile, card never
  over its target or result, never clipped, pointer always visible.
- Cards, captions, guides and narration come from one script, word for word.

## Versioning and update runs (summary)

`manifest.json` indexes every flow (permanent number, status, version, routes,
sources, fingerprint, media hashes). MAJOR = steps or routes changed; MINOR =
same steps, new take; PATCH = guide, caption or narration fix. Every bump adds
a TIMESTAMPZ changelog entry linked to its history run
(`references/versioning.md`).

**When features ship, never re-record from zero.** `impact.py` reads the git
commits since `manifest.json` `lastRun`, follows imports from each changed
file, and marks each flow and route:

- a change inside a page or a component only it uses: that flow only;
- a shared component: every flow that uses it;
- a **global component** (navbar, sidebar, layout, header, footer, theme,
  tokens, global CSS, fonts), or anything a root layout imports: **every flow
  and route screenshot that shows it**, because every recording has it;
- a stylesheet no import reaches: recapture, `history.py check`, re-record
  only where the pixels really changed;
- everything else stays byte-identical.

Every replaced screenshot and recording moves to
`history/<TIMESTAMPZ>--<sha>/before/` with a before | after image, the
commits that caused it and its hashes; screenshots are kept forever, old
videos only with `KEEP_OLD_VERSIONS=yes`. Procedure and checks against
missing or extra re-recordings: `references/history-and-updates.md`.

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
| `references/agents.md` | When not on Claude Code, or when the skill folder path is unknown: what replaces 100x, `/goal`, AskUserQuestion and subagents; install paths per agent |
| `references/targets.md` | As soon as `TARGET` is known: localhost (all dev apps up) vs production (approved writes, tutorial accounts, cleanup, deploy-blocked flows) |
| `references/parallel-work.md` | Stage 1: subagent roles per stage, resource guard, safe area, subagent brief template |
| `references/required-tooling.md` | Stage 1: install and verify every tool and skill, when each skill must be used, SKILLS_USED format |
| `references/discovery-and-flows.md` | Stage 1: route/role/state discovery, flows, PLAN.md, step script format and copywriting |
| `references/design-review.md` | Stages 3-4: review rounds, impeccable AI-slop criteria, motion chain, break-ui / fix-layout-shift / interrupt-ui, forms and states, wording review |
| `references/bug-gates.md` | Stage 3: functional and visual gates, BUGS.md entries, fixing loop, blocked flows |
| `references/recording.md` | Stages 3-5: clean screen, recording mode, tour config, throwaway take, take procedure and checks |
| `references/audio.md` | `SOUND=on`: keys, clip generation, HD audio, mux, sync table |
| `references/run-loop.md` | Start of every run and after every compaction: resume, intake with defaults, ledger, fresh-context critics and rubric, calibration, measured vs eyeballed, progress notes, usage pacing, stop check (from cook) |
| `references/history-and-updates.md` | Update runs and every overwrite: TIMESTAMPZ history layout, impact analysis, global components, stash / compare / close |
| `references/versioning.md` | Manifest schema, version levels, update-run summary |
| `references/deliverables.md` | File layout and naming, route screenshots, guides and README |
| `references/goal-check.md` | PROGRESS block, GOAL CHECK commands, final report template |
| `references/agent-browser.md` | Verified agent-browser commands and gotchas |
