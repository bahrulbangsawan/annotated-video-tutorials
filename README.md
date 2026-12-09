# Annotated Video Tutorials

![Version 2.0.0](https://img.shields.io/badge/version-2.0.0-2b63d6) ![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-16181d) ![Agents](https://img.shields.io/badge/agents-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Cursor%20%C2%B7%20pi%20%C2%B7%20omp-4a4f5a)

**An agent skill for Claude Code, Codex, Cursor, pi, omp and other coding agents that records an annotated HD video tutorial for every user flow and every role of your web app, then writes the guides, captions, screenshots and coverage report to go with them.**

Each video plays like a product tour. The page dims, the element in use sits in a spotlight, and a short card explains what to do and why. A viewer with the sound off who has never seen the app can follow every step.

![Preview: the Growthacker revenue calculator, step 2 of 6, with the price field in a spotlight and its explanation card](docs/images/preview-calculator-desktop.gif)

```bash
npx skills add bahrulbangsawan/annotated-video-tutorials
```

Then ask your agent: *"Record annotated video tutorials for every user flow of this app."*

*Recorded by this skill on [growthacker.id](https://growthacker.id). See the [live example](#live-example-growthackerid) for the full videos, guides and reports.*

---

## Contents

- [Live example: growthacker.id](#live-example-growthackerid)
- [What you get](#what-you-get)
- [How it works](#how-it-works) (stages, sequence diagram, what it creates and fixes, the loops)
- [Requirements](#requirements)
- [Installation](#installation) (`npx skills add bahrulbangsawan/annotated-video-tutorials`, [every agent](#works-with-every-agent), [updates](#updates), [API keys](#api-keys-for-narration))
- [Quick start](#quick-start) (and [example requests](#example-requests))
- [Parameters](#parameters)
- [Output](#output)
- [Step scripts](#step-scripts)
- [How a finished run is verified](#how-a-finished-run-is-verified)
- [Updating tutorials after the app changes](#updating-tutorials-after-the-app-changes)
- [Bundled scripts](#bundled-scripts)
- [Security and privacy](#security-and-privacy)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Repository layout](#repository-layout)
- [Tested with](#tested-with)
- [Changelog](#changelog)
- [Credits](#credits)

---

## Live example: growthacker.id

A real run of this skill against the production site [growthacker.id](https://growthacker.id): `TARGET=production`, English, sound off, read-only flows only (nothing submitted, nothing booked). Everything it produced is in [`examples/growthacker.id/tutorials/`](examples/growthacker.id/tutorials/README.md).

| Desktop: compare Growthacker with the alternatives | Mobile: estimate your subscription revenue |
|---|---|
| ![Comparison table: an info popover explained, then all categories expanded](docs/images/preview-compare-desktop.gif) | ![Mobile calculator: typing the price, retention and new clients](docs/images/preview-calculator-mobile.gif) |

| Video | Length | Size | Guide | Captions |
|---|---|---|---|---|
| [01 · Estimate your subscription revenue (desktop)](examples/growthacker.id/tutorials/videos/en/01-estimate-subscription-revenue.mp4) | 1:40 | 1920x1080 | [guide](examples/growthacker.id/tutorials/guides/en/01-estimate-subscription-revenue.md) | [vtt](examples/growthacker.id/tutorials/captions/en/01-estimate-subscription-revenue.vtt) |
| [01 · Estimate your subscription revenue (mobile)](examples/growthacker.id/tutorials/videos/en/01-estimate-subscription-revenue-mobile.mp4) | 1:42 | 390x844 | [guide](examples/growthacker.id/tutorials/guides/en/01-estimate-subscription-revenue-mobile.md) | [vtt](examples/growthacker.id/tutorials/captions/en/01-estimate-subscription-revenue-mobile.vtt) |
| [02 · Compare Growthacker with the alternatives](examples/growthacker.id/tutorials/videos/en/02-compare-growthacker.mp4) | 1:34 | 1920x1080 | [guide](examples/growthacker.id/tutorials/guides/en/02-compare-growthacker.md) | [vtt](examples/growthacker.id/tutorials/captions/en/02-compare-growthacker.vtt) |

What the run did, stage by stage:

1. **Setup:** checked the live URL (HTTP 200), mapped the page with agent-browser, read the design tokens (Geist, blue accent, dark page), started the resource monitor (3 browser slots free).
2. **Plan:** wrote [`PLAN.md`](examples/growthacker.id/tutorials/PLAN.md). The approval gate was auto-approved because the run was asked to proceed without questions; every decision is listed in the plan.
3. **Review round 1:** rehearsed all three takes in parallel and built the review sheet. `impeccable detect` found 4 issues on desktop and 5 on mobile, all outside the recorded flows; with no source access they are logged as blocked in [`BUGS.md`](examples/growthacker.id/tutorials/BUGS.md). The sheet also caught an overlay problem: the spotlight cut through the field's "IDR" and "months" suffixes (BUG-003, fixed).
4. **Review round 2:** re-rehearsed with the fix, confirmed the whole field is in the spotlight, `validate_scripts.py --strict` 3/3.
5. **Record:** one take at a time. The first contact sheets showed two more flaws, a spotlight left on a closed popover and the mobile pointer resting on card text; both were fixed and all takes re-recorded.
6. **Deliver:** captions, guides, manifest, coverage, then every check: 3/3 videos at the right size, H.264, 30 fps, 0 audio streams; cards = captions = guides word for word; 0 open bugs.

---

## What you get

For one web project, one run produces:

| Deliverable | Per | Format |
|---|---|---|
| Annotated video tutorial | flow × language × viewport | `.mp4`, H.264, 30 fps, 1920x1080 or 390x844 |
| Step-by-step guide with a screenshot of every step | video | Markdown |
| Captions, one cue per card | video | WebVTT |
| Narration track (optional) | video | AAC, muxed without re-encoding the video |
| UX flow definition, versioned | flow | Markdown |
| Clean screenshot of every route × state | route × state × viewport | PNG |
| Coverage matrix: where each route × state appears | project | `COVERAGE.md` |
| Bug log: every bug found and fixed before recording | project | `BUGS.md` |
| Plan you approve before anything is recorded: routes, flows, video count, step by step, decisions | project | `PLAN.md` |
| Review sheets: every flow's step screenshots beside their card text, two rounds | round × language | HTML + Markdown |
| Index, changelog, skill usage log, manifest | project | `README.md`, `CHANGELOG.md`, `SKILLS_USED.md`, `manifest.json` |
| Screenshot and recording history: every replaced file, before/after images, the commits that caused it | run | `history/<TIMESTAMPZ>--<sha>/` |
| Impact report of a feature update: which flows and routes it touched, and why | update run | `IMPACT.md` |
| Ledger that lets any agent resume after a reset: decisions, your feedback, scores | run | `.work/LEDGER.md` |

It also guarantees a few things about the recordings:

- **You approve the plan first.** Nothing is screenshotted or recorded until you approve `PLAN.md`. You can ask for changes as many times as you like.
- **Every flow is shown working and well designed.** Two screenshot review rounds come before any recording. They fix bugs, AI slop, layout shift, empty dropdowns, wrong validation and weak wording, so no video teaches users a broken or sloppy screen.
- **One continuous take per video.** Nothing is cut, trimmed or sped up. A take with any mistake is thrown away and the whole flow is recorded again.
- **Realistic, fictional data.** No "test", "lorem ipsum" or "John Doe" on screen, and no real person's details.
- **A clean screen.** Dev toolbars, error overlays, devtools and debug badges are hidden. The tour overlay is the only thing on screen that is not part of the app.
- **Localhost or production, your choice.** On localhost every dev app of the project must be running with its port up. On production the agent changes only the records you approve, uses tutorial accounts, and cleans up after itself.
- **The overlay never ships.** The browser injects it while recording, and it is never bundled into your app. A final check scans the production build (and the live pages) to prove it.
- **Your machine stays usable.** Work is spread over parallel subagents, but a resource monitor keeps a safe margin of CPU and memory free and pauses new work when the machine gets tight.
- **Only what changed is re-recorded.** A later run reads the git commits since the last one and refreshes only the flows and screenshots they touched, or all of them when a global navbar, sidebar or layout changed. Old versions stay in a timestamped history.
- **Judged by fresh eyes, not by itself.** Review sheets and takes are scored by at least two zero-context reviewers against a 9/10 bar; the agent's own score never decides.
- **Your API key stays out of sight.** The agent uses the narration key without ever reading, printing or storing it in the chat.
- **Any agent, always current.** It runs on Claude Code, Codex, Cursor, pi, omp and other agents, and updates itself at the start of each run.

## How it works

The run moves through six stages, with two points where you decide:

```mermaid
flowchart LR
  S1[1 Setup<br/>install, ask, apps up,<br/>design system, scan] --> S2{2 Plan<br/>approved?}
  S2 -->|revise| S1b[Revise plan,<br/>re-review it] --> S2
  S2 -->|approve| S3[3 Review round 1<br/>screenshot every flow,<br/>find + fix]
  S3 -->|which animations?| U((you pick))
  U --> S3
  S3 --> S4[4 Review round 2<br/>confirm fixes,<br/>wording, sound]
  S4 --> S5[5 Record<br/>HD video + HD sound,<br/>sync check]
  S5 --> S6[6 Deliver<br/>videos/, guides,<br/>GOAL CHECK]
  S6 --> R((you review))
```

1. **Setup.** The agent updates the skill to the latest version and installs everything: agent-browser and its skill, ffmpeg, every emilkowalski skill, impeccable, and 100x on Claude Code. It then sends one message with every open question and the default it will use (localhost or production, language, sound, viewports, scope), so you can answer by number or reply "defaults". With sound on and no key yet, it also asks where to keep the key. On localhost it starts every dev app and checks that each port answers. It reads or creates the design system (`DESIGN.md`), scans every route, role and state, and writes `PLAN.md`: every flow step by step, how many videos, how long they will be, and every decision it made for you.
2. **Plan approval.** You approve, ask for changes, or stop. Each revision is checked again as a whole before it comes back to you, and nothing is left as an open question.
3. **Review round 1: find and fix.** Every flow is rehearsed with its cards and screenshotted into a review sheet. The agent then checks forms and data (seeds empty dropdowns, fixes wrong validation) and functional bugs. It looks for AI slop by the [impeccable](https://impeccable.style/slop/) criteria and stress-tests with `break-ui`. It runs `fix-layout-shift` and `interrupt-ui`. It also runs the motion chain from [aiforui.dev](https://aiforui.dev/existing-app): `remove-animations` → `improve-animations` → `find-animation-opportunities`, then you pick, then `animate` → `animation-performance`. Every finding is logged in `BUGS.md`, fixed in the app, reviewed and tested.
4. **Review round 2: confirm, words, sound.** Every flow is screenshotted again to prove the fixes landed. The step-by-step wording is reviewed until it is short and clear. The scripts are frozen, and narration is generated from them if sound is on.
5. **Record in HD.** [`agent-browser`](https://agent-browser.dev) records one take per flow while the overlay draws the spotlight and cards live. The pointer glides to each element, text is typed one character at a time, and every card is held long enough to read. With sound on, a per-card sync table proves that the voice starts with its card and finishes before the action.
6. **Deliver.** The videos land in `tutorials/videos/<lang>/`, along with captions, guides, route screenshots and the index. The run ends with a proven `GOAL CHECK`, and the agent asks you to watch and review the videos.

On Claude Code the run is orchestrated by the [100x](https://github.com/DeadInternetStudios/100x-engineer-skill) workflow (plan → core → build → polish → test → review → finish), and `/goal` holds it to a final, provable `GOAL CHECK`. On other agents the same stages run by hand with the same evidence, and the `GOAL CHECK` is printed all the same ([details](skills/annotated-video-tutorials/references/agents.md)). Every stage writes to a ledger, so a reset, a compaction or a new session continues where the run stopped.

### Sequence: who does what

You talk only to the orchestrator: your agent running this skill (inside 100x on Claude Code). It hands work to subagents, and every heavy step first asks the resource guard for room.

```mermaid
sequenceDiagram
    autonumber
    actor You
    participant O as Orchestrator<br/>(your agent + this skill)
    participant G as Resource guard
    participant S as Subagents
    participant B as agent-browser
    participant A as Your app<br/>(localhost or production)
    participant D as Design skills<br/>(emilkowalski, impeccable)
    participant T as TTS<br/>(ElevenLabs / Gemini)

    rect rgba(120,120,120,0.08)
    Note over You,T: Stage 1 · Setup
    You->>O: record tutorials for every flow
    O->>O: self-update, install agent-browser, ffmpeg, design skills, preflight
    O->>G: start the background monitor
    O->>You: one message: every open question with its default
    You-->>O: answers or "defaults" (+ production URL and tutorial accounts)
    opt SOUND=on and no key yet
        O->>You: keep the key in the project env file or the shared config?
        You-->>O: key typed into T3 Code's secret card, or keys.py save in your terminal
    end
    O->>A: start every dev app, check each port (or check the live URL)
    O->>D: /impeccable init → DESIGN.md (if missing)
    O->>G: slots?
    G-->>O: n light slots
    O->>S: scan routes, roles, states per front end
    S-->>O: lists
    O->>O: write PLAN.md, flows, coverage, draft scripts
    end

    rect rgba(120,120,120,0.08)
    Note over You,T: Stage 2 · Plan gate
    loop until you approve
        O->>You: summary + PLAN.md (decisions already made)
        alt Revise
            You-->>O: what to change
            O->>S: fresh-eyes review of the revised plan
            S-->>O: gaps found
            O->>O: PLAN.md v+1, list of changes
        else Approve
            You-->>O: approve
        end
    end
    end

    rect rgba(120,120,120,0.08)
    Note over You,T: Stage 3 · Review round 1 (find and fix)
    O->>G: slots for browsers?
    G-->>O: up to 3
    par one subagent per flow × viewport
        S->>B: rehearse with tour cards, screenshot each step
        B->>A: drive the flow (no recording)
    end
    S-->>O: step screenshots → review sheet
    O->>D: impeccable detect, break-ui, fix-layout-shift, interrupt-ui
    O->>D: remove → improve → find animation opportunities
    O->>You: which animation opportunities should be built?
    You-->>O: picks
    O->>D: animate (picked only) → animation-performance
    loop every finding
        O->>O: log in BUGS.md
        O->>S: fixer subagent: root-cause fix in the app code
        S->>A: re-check the screen, run tests, lint, types
        S-->>O: fixed + verified (or blocked with reason)
    end
    end

    rect rgba(120,120,120,0.08)
    Note over You,T: Stage 4 · Review round 2 (confirm, words, sound)
    par per flow × viewport
        S->>B: re-screenshot every step
    end
    O->>O: round-2 sheet: every finding gone, nothing new broken
    O->>S: wording review per language → final step scripts
    opt SOUND=on
        O->>T: one clip per card (HD, one voice per language)
        T-->>O: clips → normalised to -16 LUFS, durations into scripts
    end
    end

    rect rgba(120,120,120,0.08)
    Note over You,T: Stage 5 · Record (one take at a time)
    loop each flow × language × viewport
        O->>G: wait for a recorder slot
        O->>B: record one continuous take with the live overlay
        B->>A: the flow, at human pace
        B-->>O: video + real card timings
        O->>O: ffprobe, contact sheet, word-for-word check
        alt the take has a problem
            O->>O: discard, fix the cause, record again
        else accepted
            O->>O: captions, mux + sync table (SOUND=on), manifest
        end
    end
    end

    rect rgba(120,120,120,0.08)
    Note over You,T: Stage 6 · Deliver
    O->>S: route screenshots, guides, index
    O->>O: 100x review, learn-taste, 100x finish, GOAL CHECK
    O->>You: videos in tutorials/videos/<lang>/, please review
    You-->>O: feedback on a video (optional)
    O->>O: re-open only that flow: fix, re-record, bump its version
    end
```

### What it creates, what it changes, what it fixes

| | Where | What |
|---|---|---|
| **Creates** | `tutorials/` (only there) | `PLAN.md`, flow definitions, step scripts, videos, captions, guides, narration clips, route and step screenshots, `COVERAGE.md`, `BUGS.md`, `CHANGELOG.md`, `SKILLS_USED.md`, `manifest.json`, and review sheets, timings and logs in `.work/` |
| **Creates** | `tutorials/history/` | one folder per run, named by UTC time and commit: the files it replaced, before/after images, the feature commits, the impact report |
| **Creates** | project root | `DESIGN.md` and `.impeccable/` (only when the project has no design system yet); 100x's own `.100x/` and `verify/ledger.tsv`; with sound on, the key line in `.env.local` (gitignored) if you chose the project env file |
| **Changes** | your app's code (localhost) | bug fixes, validation fixes, AI-slop and layout fixes, motion fixes, the animations you picked, realistic seed data, a dev-only recording-mode flag, a few `data-testid` attributes. Everything stays uncommitted and is listed in the final report |
| **Changes** | your live site (production) | only the records listed in the approved plan, made through the UI with tutorial accounts and removed after each take. The site's code is never touched there; fixes go into your local code and wait for your deploy |
| **Never changes** | — | git history (no commits unless you ask), real users' data. The agent never reads or prints your API key |

What the review rounds fix before anything is recorded:

| Problem | Found by | Fixed with |
|---|---|---|
| Errors, failed requests, wrong data, broken redirects, missing permission checks | functional rehearsal | root-cause fix through 100x Build + Review |
| Empty dropdowns and lists | forms check | realistic seed data |
| Wrong validation (bad input accepted, good input rejected, unclear message) | forms check | fix in the app (client and server) |
| AI slop: off-system fonts and colours, generic gradients, nested cards, cramped padding, low contrast… | `impeccable detect` + critique | `apple-design`, `emil-design-eng`, within your design system |
| Overflow, clipping, overlaps, broken images | `visual_checks.js`, `break-ui` | layout fixes, `mobile-native` on phones |
| Content jumping while loading or after a click | `fix-layout-shift` | reserved space, sized skeletons, font fallbacks |
| Animations that jump, reset or ignore clicks | `interrupt-ui` | interruptible transitions |
| Pointless, clumsy or janky motion | `remove-animations` → `improve-animations` → `animation-performance` | removed, improved, smoothed |
| Long, vague or inconsistent card wording | round-2 wording review | rewritten scripts |
| Cards covering their target, spotlights cutting through a field | review sheets, overlay self-audit | step targets and card placement |

### How the loops work

Every loop ends either on a check that passes or on a written reason. Nothing loops forever, and nothing is skipped silently.

```mermaid
flowchart TB
  subgraph L1["Plan loop (Stage 2)"]
    P1[Show PLAN.md] --> P2{You approve?}
    P2 -->|revise| P3[Apply changes, fresh-eyes review, v+1] --> P1
  end
  subgraph L2["Find-and-fix loop (Stages 3-4)"]
    F1[Screenshot every flow] --> F2{Any finding?}
    F2 -->|yes| F3[BUGS.md, fix at the root, test] --> F1
    F2 -->|high-risk or no source access| F4[Flow blocked, reason written]
    F2 -->|no| F5[Ready to record]
  end
  subgraph L3["Take loop (Stage 5)"]
    T1[Record one take] --> T2{Probe, contact sheet,<br/>words, sync all pass?}
    T2 -->|no| T3[Discard, fix the cause] --> T1
    T2 -->|yes| T4[Accept: captions, guide, manifest]
  end
  subgraph L4["Machine-safety loop (whole run)"]
    M1[Monitor every 5 s] --> M2{RAM or CPU past the red line?}
    M2 -->|yes| M3[PAUSE: start nothing new] --> M1
    M2 -->|calm 3 times| M4[Lift PAUSE] --> M1
  end
  subgraph L5["Update loop (later runs)"]
    U1[Commits since last run,<br/>impact through imports] --> U2{Touches this flow?<br/>or a global navbar/sidebar?}
    U2 -->|yes| U3[Stash old files in history,<br/>re-record, bump version]
    U2 -->|no| U4[Keep files byte-identical]
  end
  L1 --> L2 --> L3 --> R[GOAL CHECK + your review]
  R -->|feedback on a video| L2
```

### Mobile

When you ask for mobile, the same flows are recorded at 390x844. Cards sit above or below the spotlight, with text at 15 px or larger. The mobile preview in the [live example](#live-example-growthackerid) shows it.

## Requirements

| Requirement | Version | Check |
|---|---|---|
| An AI coding agent with a shell: Claude Code, Codex, Cursor, pi, omp, OpenCode, Gemini CLI, GitHub Copilot, Windsurf, Cline, Amp, … ([details](#works-with-every-agent)) | — | — |
| Node.js | 22+ | `node --version` |
| Python | 3.9+ | `python3 --version` |
| [agent-browser](https://www.npmjs.com/package/agent-browser) + its Chrome | tested on 0.43.0 | `agent-browser --version` |
| ffmpeg and ffprobe, built with libx264 | tested on 9.0 | `ffmpeg -version` |
| [emilkowalski/skills](https://github.com/emilkowalski/skills), all of them | latest | `preflight.sh` |
| [impeccable](https://impeccable.style) (AI-slop detector, design system) | latest | `npx impeccable --help` |
| agent-browser skill | latest | `agent-browser skills get core` |
| Claude Code only: [100x skill](https://github.com/DeadInternetStudios/100x-engineer-skill) and Claude Code 2.1.139+ for `/goal` | latest | `100x doctor`, `claude --version` |
| Your app: every dev app running locally, or the production URL plus one tutorial account per role | — | `check_apps.py` |
| For narration only: an ElevenLabs or Gemini API key | — | `keys.py check` ([where to put it](#api-keys-for-narration)) |

The agent installs whatever is missing at the start of a run. It stops and tells you if an install needs credentials or input it doesn't have.

## Installation

### 1. Install the skill

```bash
npx skills add bahrulbangsawan/annotated-video-tutorials
```

That installs it into the current project for every agent the CLI detects. Variations:

```bash
# choose the agents (space-separated)
npx skills add bahrulbangsawan/annotated-video-tutorials -a claude-code codex cursor pi opencode gemini-cli

# every agent the CLI supports, no prompts
npx skills add bahrulbangsawan/annotated-video-tutorials --all

# for all your projects (user level) instead of this project
npx skills add bahrulbangsawan/annotated-video-tutorials -g

# update later
npx skills update annotated-video-tutorials
```

Only the skill folder is installed (about 420 KB). The example videos and README images in this repository stay on GitHub.

Without Node, clone and copy the skill folder into your agent's skills folder:

```bash
git clone https://github.com/bahrulbangsawan/annotated-video-tutorials.git /tmp/avt
cp -R /tmp/avt/skills/annotated-video-tutorials .agents/skills/      # or .claude/skills/, ~/.codex/skills/, ...
```

### Works with every agent

The skill is plain Markdown plus Python, Node and shell scripts, so any agent that can read a skill and run commands can use it.

| Agent | Installed to (project) | Notes |
|---|---|---|
| Claude Code | `.claude/skills/` | Full mode: 100x drives the stages, `/goal` holds the run to the `GOAL CHECK`, subagents work in parallel |
| Codex, Cursor, pi, OpenCode, Gemini CLI, GitHub Copilot, Cline, Amp and other "universal" agents | `.agents/skills/` | Same stages, gates and checks. 100x phases are run by hand with the same evidence; questions are a numbered message and the agent waits at each gate |
| omp (oh-my-pi) | reads `.agents/skills/` and `.claude/skills/` | Project install covers it; for a global install copy the folder to `~/.omp/agent/skills/` |
| Windsurf | `.windsurf/skills/` | As above |
| Claude on the web or desktop app (without Claude Code) | upload the folder as a skill | Its sandbox can't reach your localhost or record a browser: good for the plan, flows and scripts; record with a local agent |

How each agent replaces Claude Code-only features (100x, `/goal`, AskUserQuestion, subagents): [`references/agents.md`](skills/annotated-video-tutorials/references/agents.md).

### 2. Install the companion tools

In a terminal at your project root:

```bash
npm install -g agent-browser && agent-browser install     # browser automation and recording
brew install ffmpeg                                       # or: sudo apt install ffmpeg

npx skills add emilkowalski/skills --all                  # every emilkowalski skill, every agent
npx skills add vercel-labs/agent-browser                  # agent-browser's own skill
npx impeccable install                                    # AI-slop detector + design skills

# Claude Code only
npm install -g github:DeadInternetStudios/100x-engineer-skill
100x install && 100x doctor
```

### 3. Check everything

```bash
AVT=.agents/skills/annotated-video-tutorials   # or .claude/skills/..., wherever it was installed
bash $AVT/scripts/preflight.sh                 # add --sound on to check the TTS key too
```

Each requirement gets one PASS or FAIL line, and the last line should read `== preflight PASS`. Outside Claude Code, Claude Code itself, 100x and `/goal` show as `INFO n/a` instead of failing:

```
== preflight 2026-12-09T01:37:19Z in /path/to/app (agent: claude-code)
annotated-video-tutorials    PASS   2.0.0
node --version               PASS   v22.12.0
claude --version             PASS   2.1.340 (Claude Code)
100x on PATH                 PASS   /usr/local/bin/100x
skill emil-design-eng        PASS   ./.claude/skills/emil-design-eng
...
agent-browser browser        PASS   headless launch ok
ffmpeg libx264               PASS   present
key: elevenlabs              PASS   set, from .env.local (gitignored) (value not shown)
== preflight PASS
```

Restart your agent after installing skills so it loads them.

### Updates

Installing always gets the newest version: `npx skills add` downloads the current `main` from GitHub (use `npx skills@latest add …` to also get the newest installer).

After that, the skill keeps itself up to date. At the start of every run the agent runs `scripts/self_update.py`, which:

- for an `npx skills add` install, runs `npx skills@latest update annotated-video-tutorials -y` for the project (`-p`) or user-level (`-g`) install. The CLI compares the installed commit with GitHub and replaces the files only when there is a newer one;
- for a `git clone` install, runs `git pull --ff-only`;
- checks at most once every 12 hours, never while a take is recording, and never stops a run when you are offline;
- prints `UPDATE: updated 2.0.0 -> 2.1.0` when it updated, and the agent re-reads the skill before going on.

Turn it off with `AVT_AUTO_UPDATE=0` in your environment. Update by hand at any time:

```bash
npx skills@latest update annotated-video-tutorials        # or: python3 $AVT/scripts/self_update.py --force
```

### API keys for narration

Only needed with `SOUND=on`. **The agent uses the key but never sees it:** it never opens, prints or sources a file that holds it, and never asks you to paste it into the chat. One script, `keys.py`, stores it, checks it without showing it, and injects it into the voice provider's calls with any output masked.

When a run needs a key that isn't set yet, the agent asks you where to keep it:

| Choice | File | Use it when |
|---|---|---|
| **Project env file** (default) | `.env.local` in the project, added to `.gitignore` (or `.env` / `.dev.vars` if the project uses one) | Only this project should use the key |
| **Shared config** | `~/.config/annotated-video-tutorials/.env`, readable only by you (mode 600) | One key for every project and every agent on this machine |

Then it collects the key without it entering the chat:

- **In [T3 Code](https://github.com/pingdotgg/t3code)**, the agent calls T3 Code's `request_secret` tool, and a private card pops up asking for the key. You type it there and click **Save securely**. T3 Code hands the agent a private file it never reads, and `keys.py save --from-file` moves the value into the place you chose.
- **In any other agent**, it asks you to run one command in your own terminal, with hidden input:

  ```bash
  python3 $AVT/scripts/keys.py save --provider elevenlabs --to project --prompt   # or --to shared, --provider gemini
  ```

A key you already have is picked up without asking. The lookup order is: your shell environment (`export ELEVENLABS_API_KEY=...`), then the project's `.env.local`, `.env.development.local`, `.env.development`, `.env`, `.dev.vars`, then the shared config. Gemini also accepts `GEMINI_API_KEY` or `GOOGLE_API_KEY`.

```bash
python3 $AVT/scripts/keys.py check --provider elevenlabs
# ELEVENLABS_API_KEY: set, from .env.local (gitignored) (value not shown)
python3 $AVT/scripts/keys.py where          # every place it looks, which files exist, whether they are gitignored
```

**Never in the skill folder.** `npx skills add` and updates overwrite it, each agent gets its own copy, and project installs (`.claude/skills/`, `.agents/skills/`) are often committed to git, which would publish the key. If the file holding the key is not gitignored, `check` warns and preflight fails.

## Quick start

1. For localhost, start your app the way your project's README says (the agent also starts any dev app that is still down). For production, have the URL and one tutorial account per role ready.
2. Start your agent at the project root. With **Claude Code**, use auto mode and steps 3 to 5; with **any other agent**, just ask in plain words (*"record annotated video tutorials for every user flow, TARGET=localhost LANGUAGE=en"*) and skip to the last paragraph.

   Claude Code:

   ```bash
   claude
   ```

3. Run 100x setup once per machine. It asks you a few questions:

   ```
   /100x-setup
   ```

4. Start the run:

   ```
   /100x Record annotated video tutorials for every user flow. TARGET=localhost LANGUAGE=en,id SOUND=off VIEWPORTS=desktop,mobile
   ```

5. Right after that, set the goal so the run can't end until everything is proven. Copy the full `/goal` line from [SKILL.md → How the run is launched](skills/annotated-video-tutorials/SKILL.md#how-the-run-is-launched).

Any parameter you leave out is asked once, in one batch. The agent then writes `PLAN.md` and waits for your approval. During round 1 it asks you once which animation opportunities to build. Otherwise it works on its own and prints a `PROGRESS` block at the end of each stage. It finishes with a `GOAL CHECK`, a final report, and a request to watch the videos.

With sound on, add your key first: see [API keys for narration](#api-keys-for-narration).

> **Plan for a long run.** A full first run on a real app typically takes several hours and 100+ turns: discovery, rehearsals, bug fixes, and a full-length take per flow. If the session is interrupted, `/100x-continue` (Claude Code) or simply "continue" (any agent) resumes it from the ledger without re-recording flows that were already accepted.

### Example requests

You don't have to name the skill. Requests like these start it:

| You say | What happens |
|---|---|
| *"Make tutorial videos for every page of this app."* | A first run on localhost, with defaults for anything you leave out |
| *"Record onboarding videos for each user role, English and Indonesian, with ElevenLabs narration."* | One set of videos per language, narrated, per role |
| *"Buat video tutorial untuk semua alur aplikasi, tanpa suara, desktop dan mobile."* | Indonesian cards, silent, desktop and mobile takes |
| *"Make a video user manual of https://admin.example.com for our ops team."* | `TARGET=production`: asks for tutorial accounts and records read-only or approved flows |
| *"We just shipped the new sidebar, update the tutorials."* | An update run: every flow that shows the sidebar is refreshed, the rest stays as it is |
| *"The invoice page got a Status column, only redo what's affected."* | An update run limited to the flows that use the invoice page |
| *"Take screenshots of every page and state for the docs."* | Route × state screenshots at every viewport, with the coverage matrix |
| *"Continue."* | Resumes from the ledger after an interruption |

## Parameters

| Parameter | Values | Default |
|---|---|---|
| `TARGET` | `localhost`: every dev app of the project on this machine. `production`: the live site, with tutorial accounts and approved writes only | `localhost` |
| `LANGUAGE` | `en`, `id`, or any BCP-47 code. Several are allowed; each gets a full set of videos | the app's default locale |
| `SOUND` | `off`: written explanations only. `on`: spoken narration plus written explanations | `off` |
| `TTS_PROVIDER` | `elevenlabs` or `gemini` (only when `SOUND=on`) | asked |
| `TTS_VOICE` | voice name or ID per language (only when `SOUND=on`) | provider's default voice for the language |
| `VIEWPORTS` | `desktop` (1920x1080), `mobile` (390x844), or both | `desktop`; mobile is added for responsive end-user UIs |
| `SCOPE` | `all`, or a list of features, flows or routes | `all` on the first run; changed flows afterwards |
| `OUTPUT_DIR` | a folder inside the project | `tutorials/` |
| `KEEP_OLD_VERSIONS` | `yes` keeps replaced videos in `history/`; `no` keeps only their hashes. Replaced screenshots are always kept | `no` |

## Output

Everything is written inside your project, under `OUTPUT_DIR`:

```
tutorials/
├── PLAN.md                   the plan you approved (routes, flows, videos, decisions)
├── README.md                 index of all tutorials, grouped by role
├── COVERAGE.md               every route × state → video, timestamp, screenshot
├── BUGS.md                   bugs found, fixed and verified (or blocked, with the reason)
├── CHANGELOG.md              dated version history of every flow
├── SKILLS_USED.md            every skill invocation, by stage
├── manifest.json             flows, versions, fingerprints, file hashes
├── flows/03-add-user.md      UX flow definition
├── scripts/03-add-user.en.json
├── guides/en/03-add-user.md
├── videos/en/03-add-user.mp4
├── videos/en/03-add-user-mobile.mp4
├── captions/en/03-add-user.vtt
├── audio/en/03-add-user/01.wav           (SOUND=on)
├── screenshots/
│   ├── routes/app/_settings_users--filled--desktop.png
│   └── steps/en/03-add-user/01-open-form.png
├── history/                  one folder per run: <TIMESTAMPZ>--<sha>/ with before/, compare/, IMPACT.md
└── .work/                    LEDGER.md, review sheets (round-1, round-2), timings, contact sheets,
                              sync tables, resource monitor log
```

What one video contains, from start to finish:

1. **An opening card**, centred: the tutorial's title, who it's for, and what to have ready.
2. **One spotlighted step per action or result**, each with a counter ("Step 3 of 9"), a title of at most 40 characters and an explanation of at most 160. Results are steps too: validation messages, success toasts and status badges each get their own card.
3. **A closing card**, centred: "Done", what was accomplished, and what happens next.

### An example guide

Each guide repeats the video's cards word for word, adds a timestamp and a screenshot to every step, and links the video, the captions and the flow definition. The start of [the guide from the growthacker.id run](examples/growthacker.id/tutorials/guides/en/02-compare-growthacker.md):

```markdown
# Compare Growthacker with the alternatives

- **Audience:** Teams choosing how to grow revenue
- **Role:** Visitor
- **Flow version:** 1.0.0
- **Recorded:** 2026-12-09

## Watch the video

- **Video:** [02-compare-growthacker.mp4](../../videos/en/02-compare-growthacker.mp4)
- **Captions:** [02-compare-growthacker.vtt](../../captions/en/02-compare-growthacker.vtt)
- **Duration:** 01:34
- **Narration:** No (written explanations only)

## Steps

### 1. Three ways to grow, side by side

`00:11` · Step 1 of 6

The table compares an in-house team, an agency and Growthacker, with typical monthly costs.

![Screenshot 1: Three ways to grow, side by side](../../screenshots/steps/en/02-compare-growthacker/01-options.png)
```

## Step scripts

Every video is driven by one JSON step script per flow, language and viewport. That script is the single source for the on-screen cards, the captions and the guide, which is why the three always match word for word.

```json
{
  "flow": "03-add-user",
  "lang": "en",
  "viewport": "desktop",
  "startUrl": "/settings/users",
  "opening": {
    "title": "Add a user to your workspace",
    "audience": "Workspace admins",
    "prepare": "The new colleague's full name, work email and role"
  },
  "steps": [
    {
      "id": "open-form",
      "target": "[data-testid=add-user-button]",
      "title": "Open the new user form",
      "explanation": "Click Add user. The form opens beside the list so you can still see who is already here.",
      "action": { "type": "click" },
      "waitFor": { "selector": "[role=dialog]", "state": "visible" }
    },
    {
      "id": "full-name",
      "target": "#name",
      "title": "Enter the full name",
      "explanation": "Type the name as your colleague writes it. It appears on every comment they post.",
      "action": { "type": "type", "text": "Dewi Lestari" }
    }
  ],
  "closing": {
    "title": "Done",
    "summary": "Dewi Lestari is invited to your workspace as an Editor.",
    "next": "She gets an email with a link that stays valid for 7 days."
  }
}
```

The agent writes these scripts for you. The full example is [`assets/templates/step-script.example.json`](skills/annotated-video-tutorials/assets/templates/step-script.example.json), and every field is documented in [`references/discovery-and-flows.md`](skills/annotated-video-tutorials/references/discovery-and-flows.md).

**Supported actions:** `click`, `dblclick`, `hover`, `type`, `keyboard`, `press`, `select`, `check`, `uncheck`, `upload`, `download`, `drag`, `navigate`, `scroll`, and `none` (a result step).

**Timing rule:** each card stays on screen for at least 2.5 s plus 1 s per 15 characters of text, or longer when narration needs it. After each action, the result is held for about 1.5 s.

## How a finished run is verified

A run only counts as done when it prints a `GOAL CHECK` in which every line is PASS and shows the command output that proves it:

| # | Check | Proven by |
|---|---|---|
| 1 | `100x doctor` passes and `100x finish` exits 0 | 100x CLI |
| 2 | Every required skill (100x, agent-browser, impeccable, every emilkowalski skill) was installed and used | `preflight.sh`, `SKILLS_USED.md` |
| 3 | Flows = videos = guides = captions per language, and every file hash matches the manifest | `verify_outputs.py` |
| 4 | Every video has the right resolution, is H.264 at 30 fps, and has the right number of audio streams; with sound, every card is in sync | `probe_videos.py`, `narration.py` sync tables |
| 5 | `BUGS.md` has no open entries | `verify_outputs.py` |
| 6 | Every route × state has a video, a timestamp and a screenshot, or a written reason | `verify_outputs.py` |
| 7 | Neither the production build nor the live production pages contain the tour overlay or a recording mode | `check_prod_build.sh` |

The ffprobe table behind check 4, from the growthacker.id run:

```
file                                                            size codec  fps     audio  dur(s)  result
en/01-estimate-subscription-revenue-mobile.mp4               390x844 h264   30/1        0   101.5  PASS
en/01-estimate-subscription-revenue.mp4                    1920x1080 h264   30/1        0   100.4  PASS
en/02-compare-growthacker.mp4                              1920x1080 h264   30/1        0    93.5  PASS

3/3 videos pass
```

## Updating tutorials after the app changes

Run the skill again after features ship. When a `manifest.json` exists, the agent never starts from zero: it reads the git history, works out which screens the change touched, and refreshes only those.

```mermaid
flowchart LR
  G["git log since the last run<br/>+ uncommitted changes"] --> I["impact.py<br/>follows imports from each changed file"]
  I --> Q{What changed?}
  Q -->|"a page or a component<br/>only it uses"| A["That flow only"]
  Q -->|"a shared component"| B["Every flow that uses it"]
  Q -->|"navbar, sidebar, layout,<br/>theme, tokens, global CSS, fonts"| C["Every flow and route screenshot<br/>that shows it"]
  Q -->|"a stylesheet no import reaches"| D["Recapture, pixel-compare,<br/>re-record only real differences"]
  Q -->|"nothing it uses"| E["Kept byte-identical"]
  A & B & C & D --> H["history/&lt;TIMESTAMPZ&gt;--&lt;sha&gt;/<br/>old files, before/after images, commits"]
```

1. **Commits.** `impact.py` reads `git log` from the commit of the last run (`manifest.json` `lastRun`) to `HEAD`, plus uncommitted work. Commits that only saved tutorials are ignored.
2. **Impact.** It follows imports (relative paths and tsconfig aliases such as `@/`) from every changed file up to the pages that use it, and marks each flow and each route:

| State | Cause | What is refreshed |
|---|---|---|
| `changed-global` | a global component changed: navbar, sidebar, layout, header, footer, theme, tokens, global CSS, fonts, locales, or anything a root layout imports | every flow and route screenshot that shows it |
| `changed-shared` | a component used by at least half the flows changed | every flow that uses it |
| `changed-direct` | the flow's own page or a component it imports changed | that flow only |
| `verify` | a stylesheet changed that no import reaches | recapture, pixel-compare, re-record only on a real difference |
| `unchanged` | nothing it uses changed | nothing; its files keep their hashes |

   Global components are declared once in `manifest.json` (`global.sources`), and built-in patterns catch the usual ones. A flow whose screens hide the shell (a full-screen sign-in page) is marked `"usesGlobal": false`, so a navbar change does not re-record it.
3. **Plan gate.** You approve the impact in plain words: which commits, which flows are refreshed and why, and which stay as they are.
4. **Safety checks.** Flows marked changed are rehearsed first; if every step screenshot is pixel-identical, the flow is not re-recorded. A sample of unchanged routes is recaptured too: any difference means the analysis missed something, and the scope is widened.
5. **Version and history.** Each refreshed flow gets a version bump and a changelog entry naming the commits:

| Bump | When |
|---|---|
| MAJOR | steps were added, removed or reordered, or the flow's routes changed |
| MINOR | same steps, but the UI, copy or data changed enough to need a new take |
| PATCH | a guide, caption or narration fix that needs no new take |

### Screenshot and recording history

Every run gets a folder named by its UTC start time in ISO 8601 (TIMESTAMPZ) and the commit it recorded:

```
tutorials/history/
├── index.json                         every run
├── HISTORY.md                         readable log: when, why, which commits, what changed
├── 20261209T012303Z--8ac6f74/         baseline: the first recording
└── 20261209T012318Z--a0bfe15/         update: "Navbar Reports link + users Status column"
    ├── run.json                       times (2026-12-09T01:23:18Z), commit range, feature commits,
    │                                  every replaced, new and removed file with old and new sha256
    ├── IMPACT.md                      the impact report above
    ├── before/screenshots/…           the replaced files, exactly as they were
    ├── compare/*.jpg                  before | after, one image per changed screenshot
    └── COMPARE.md                     identical / changed / new / removed, with SSIM scores
```

The current files never move, so guides and links keep working. Screenshots are kept in history forever; replaced videos only with `KEEP_OLD_VERSIONS=yes`. History is append-only, and retired flows stay listed with their numbers never reused.

## Bundled scripts

The skill's own tools, used by the agent during a run. You can also run them yourself from the project root (`AVT` = the skill folder).

| Script | What it does | Example |
|---|---|---|
| `scripts/preflight.sh` | Checks every required tool, skill and version | `bash $AVT/scripts/preflight.sh --sound on` |
| `scripts/self_update.py` | Updates the skill to the newest version at the start of a run (`npx skills update`, or `git pull` for a clone); at most every 12 h, `AVT_AUTO_UPDATE=0` to turn off | `python3 $AVT/scripts/self_update.py --force` |
| `scripts/keys.py` | The only reader of the TTS key: `save` (from T3 Code's secret file or hidden input, into the project env file or the shared config), `check` and `where` without showing it, `run` to call the provider with the key injected and masked | `python3 $AVT/scripts/keys.py check --provider elevenlabs` |
| `scripts/check_apps.py` | Proves every app answers; on localhost every dev port is listening. `--scan` lists listening ports | `python3 $AVT/scripts/check_apps.py --target localhost --app web=http://localhost:3000 --app api=http://localhost:4000/health` |
| `scripts/resource_guard.py` | Keeps CPU and memory in a safe range while subagents work: a background monitor that sets a PAUSE flag, plus `wait`/`slots` per kind of work | `python3 $AVT/scripts/resource_guard.py status` |
| `scripts/review_sheet.py` | Builds the round 1 and round 2 review sheets: step screenshots beside card text, with wording checks | `python3 $AVT/scripts/review_sheet.py --out-dir tutorials --round 1 --lang en --shots-root …` |
| `scripts/validate_scripts.py` | Lints step scripts: length limits, sentence count, required cards, selectors, placeholder data. Prints each card's hold time and the video's estimated length | `python3 $AVT/scripts/validate_scripts.py tutorials/scripts/*.json` |
| `scripts/play_take.mjs` | Plays a step script as a rehearsal or a recorded take. Exits 2 if the take must be discarded | see below |
| `scripts/visual_checks.js` | In-page visual QA: overflow, off-screen elements, clipped text, overlapping controls, broken images | `agent-browser eval --stdin < $AVT/scripts/visual_checks.js` |
| `scripts/contact_sheet.py` | Tiles one frame per card, settled and after its result, for review by eye | `python3 $AVT/scripts/contact_sheet.py --video … --timings … --out sheet.png` |
| `scripts/make_vtt.py` | Writes captions from the script and the take's real timings | `python3 $AVT/scripts/make_vtt.py --script … --timings … --out …vtt` |
| `scripts/make_guide.py` | Writes the step-by-step guide (English and Indonesian headings built in) | `python3 $AVT/scripts/make_guide.py --out-dir tutorials --script … --timings …` |
| `scripts/narration.py` | Normalises narration clips (48 kHz, -16 LUFS), places them at each card's real start, muxes at AAC 256 kbps without touching the video, and prints a per-card sync table | `python3 $AVT/scripts/narration.py prep …` / `mux …` |
| `scripts/manifest_tool.py` | Fingerprints sources, registers takes, diffs for update runs, bumps versions with TIMESTAMPZ changelogs | `python3 $AVT/scripts/manifest_tool.py diff --out-dir tutorials` |
| `scripts/impact.py` | Reads the commits since the last run and marks every flow and route as changed (global, shared, direct), to verify, or unchanged | `python3 $AVT/scripts/impact.py --out-dir tutorials --md impact.md` |
| `scripts/history.py` | Versioned screenshots and recordings: `start` a TIMESTAMPZ run, `stash` before overwriting, `check` and `compare` pixels, `close`, `list` | `python3 $AVT/scripts/history.py list --out-dir tutorials` |
| `scripts/side_by_side.mjs` | Before \| after image from pairs of screenshots (ported from cook) | `node $AVT/scripts/side_by_side.mjs --out cmp.jpg before.png after.png` |
| `scripts/probe_videos.py` | Prints the ffprobe table for every video | `python3 $AVT/scripts/probe_videos.py --out-dir tutorials --sound off` |
| `scripts/verify_outputs.py` | Checks counts, hashes, word-for-word text, step screenshots, open bugs and coverage | `python3 $AVT/scripts/verify_outputs.py --out-dir tutorials --langs en,id` |
| `scripts/check_prod_build.sh` | Scans production build output for the overlay and recording-mode markers | `bash $AVT/scripts/check_prod_build.sh dist -- record=1` |

Recording one take by hand:

```bash
node $AVT/scripts/play_take.mjs \
  --script tutorials/scripts/03-add-user.en.json \
  --base-url http://localhost:3000 \
  --mode record \
  --session admin \
  --video tutorials/videos/en/03-add-user.mp4 \
  --timings tutorials/.work/timings/en/03-add-user.json \
  --shots tutorials/screenshots/steps/en/03-add-user \
  --theme tutorials/.work/tour-config.json \
  --contact-sheet --contact-dir tutorials/.work/contact/en
# TAKE OK 03-add-user [en/desktop] record cards=10 duration=103.4s
```

### The overlay

[`assets/tour/tour.js`](skills/annotated-video-tutorials/assets/tour/tour.js) is a dependency-free overlay that the driver injects into the page with `agent-browser eval`. Your app's code and bundle are never touched. It:

- dims the page and cuts a rounded spotlight around the target, following it through scrolling and layout shifts;
- places the card on the side with the most free space (above or below on mobile), and moves it if a result appears underneath;
- never covers its target, never blocks clicks, and keeps agent-browser's pointer above the dim;
- uses your app's own font and design tokens through one shared `tour-config.json`;
- audits itself on every step (card clipped, target covered, text too small or overflowing), and the take fails if any check fails.

## Security and privacy

- **Your project only.** Every output is written under `OUTPUT_DIR`. Nothing is uploaded, and the only network calls are to your app, to package registries during installs, to GitHub for the skill's own update check, and (with sound on) to your chosen voice provider.
- **API keys are never seen by the agent.** `keys.py` is the only reader of the key: it stores it (from T3 Code's secret card or hidden terminal input), checks it without showing the value or its length, and injects it into the voice provider's calls with any output masked as `****`. The agent is told never to open, print or source a file that holds it, and never to copy it into notes or briefs. If you paste a key into the chat anyway, it asks you to revoke it.
- **Keys never live in the skill folder**, which updates overwrite and project installs often commit to git. The project env file is gitignored automatically; the shared config is readable only by you.
- **Fictional data, real-looking.** Typed and seeded data is realistic for your domain but never a real person's identity. Any token shown on screen is created for the take and revoked after.
- **Production is respected.** With `TARGET=production` the agent writes only the records you approved, with tutorial accounts, cleans them up after each take, never sends real email, SMS or payments, and keeps one browser session on the site at a time.
- **No commits.** Fixes to your app stay uncommitted and are listed in the final report.
- **Updates are visible.** The self-update prints exactly what it did (`UPDATE: up to date (2.0.0)` or `UPDATE: updated 2.0.0 -> 2.1.0`), and `AVT_AUTO_UPDATE=0` turns it off.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `TAKE FAILED … page errors` | The app logged an error during the flow. That's a bug: log it in `BUGS.md`, fix it, rehearse again. Set `expectErrors` only on a flow that deliberately shows a server error. |
| `TAKE FAILED … card-covers-target` or `card-covers-avoid-element` | There's no room for the card. Add the result to `avoid`, set `placement`, or split the step. |
| `TAKE FAILED … target-clipped-by-viewport` | The element doesn't fit on screen, usually a real layout bug (common on mobile). Fix the app. |
| `TAKE FAILED … target not found` | The selector is wrong or changed. Prefer `data-testid` selectors, and check that it matches exactly one element. |
| `viewport is … need 1920x1080 @1x` | Don't pass a scale to `set viewport`. A scale switches recording to a lower-frame-rate capture mode. |
| No pointer in the video | Only real mouse movement draws agent-browser's pointer. Use `play_take.mjs`, which glides the pointer to each element. |
| Cards use a serif font | Leave `theme.font` empty so the overlay reads your app's body font, or name one of your app's fonts. |
| `Failed to save screenshot … No such file or directory` | The agent-browser daemon resolves relative paths from its own folder. Pass absolute paths (the driver already does). |
| `agent-browser doctor` reports a failure | Its CDN reachability and cloud-provider checks don't matter for local recording. `preflight.sh` only requires the browser launch test to pass. |
| `preflight FAIL` on emilkowalski skills | Run `npx skills add emilkowalski/skills --all`, then restart your agent. |
| `key: elevenlabs FAIL … NOT gitignored` | The file holding your key would be committed. Add it to `.gitignore` (or save the key again with `keys.py save --to project`, which does it for you). |
| `ELEVENLABS_API_KEY: missing` although you exported it | The agent was started before you set it. Restart the agent, or save the key with `keys.py save --to shared --prompt` so no restart is needed. |
| `UPDATE: skipped (could not check …)` | Offline, or npm/GitHub unreachable. The run continues on the installed version; run `npx skills@latest update annotated-video-tutorials` later. |
| `UPDATE: skipped (copied by hand …)` | The skill was copied without the installer, so it can't update itself. Reinstall with `npx skills add bahrulbangsawan/annotated-video-tutorials`. |
| An update run wants to re-record everything | A global component changed (layout, navbar, sidebar, theme, global CSS). Check `history/<run>/IMPACT.md`; mark flows whose screens hide the shell with `"usesGlobal": false` in `manifest.json`. |
| `check_apps.py` shows `DOWN` for an app | That dev app isn't running, or it runs on another port. Start it the way the project documents it, then run the check again. Use `--scan` to see what is listening. |
| `resource_guard.py wait` times out, or a `PAUSE` file appears | The machine is short on memory or CPU. Close other heavy apps or let running subagents finish; the run continues serially instead of crashing. |
| `SYNC FAILED` after the mux | A narration clip is longer than its card's hold, or starts late. Fix the script or the clip and record the take again; never shift the audio by hand. |

## FAQ

**Does this change my app?**
Only to fix what the review rounds find, all logged in `BUGS.md` (bugs, validation, AI slop, layout shift, motion; new animations only where you picked them), to seed realistic data, plus, where needed, a dev-only recording-mode flag that hides dev toolbars and a few `data-testid` attributes for stable selectors. Every change outside `OUTPUT_DIR` is listed in the final report and left uncommitted.

**Will it commit or push anything?**
No, not unless you ask.

**Can it run against production?**
Yes, if you choose `TARGET=production`. You provide one tutorial account per role. The agent creates, edits or deletes only the records listed in the plan you approved, uses fictional data, and cleans up after each take. It never sends real email, SMS or payments, and keeps only one browser session on the site at a time. Bugs it finds are fixed in your local code; the flow then waits until you deploy the fix, because a production video can only show what is live.

**Which frameworks are supported?**
Any web app that runs in Chrome. The agent discovers routes from your router (Next.js, Remix, React Router, SvelteKit, Nuxt, Angular, TanStack Router, Rails, Laravel, Django and others) rather than assuming a stack.

**What does narration cost?**
One TTS request per card, per flow, per language, made to ElevenLabs or Gemini with your own key. With `SOUND=off` there are no API calls at all.

**Which agents does it work with?**
Any agent that can read a skill and run shell commands: Claude Code, Codex, Cursor, pi, omp, OpenCode, Gemini CLI, GitHub Copilot, Windsurf, Cline, Amp and others. Claude Code gets the full mode (100x, `/goal`, subagents); the others run the same stages and checks ([details](skills/annotated-video-tutorials/references/agents.md)).

**Does the agent see my API key?**
No. It asks where to keep it, collects it through T3 Code's private secret card or a hidden prompt in your own terminal, and only ever uses it through `keys.py`, which never prints it. See [API keys for narration](#api-keys-for-narration).

**Do I have to re-record everything after each release?**
No. An update run reads the commits since the last run and refreshes only the flows and screenshots they touched. A change to a global component (navbar, sidebar, layout, theme) refreshes every screen that shows it, because every one of those recordings contains it. See [Updating tutorials after the app changes](#updating-tutorials-after-the-app-changes).

**How do I keep the skill itself up to date?**
It updates itself at the start of each run (at most every 12 hours). Installing always gets the newest version. See [Updates](#updates).

**What if a bug can't be fixed safely?**
If a fix needs a product decision, or touches schema migrations, authentication or payments, the flow is marked `blocked` with the reason. The run continues with the other flows, and the blocked flow is listed in the index and the final report.

## Repository layout

Only `skills/annotated-video-tutorials/` is installed by `npx skills add`; everything else is documentation.

```
annotated-video-tutorials/
├── skills/annotated-video-tutorials/   the skill (what gets installed)
│   ├── SKILL.md                    the workflow the agent follows
│   ├── references/                 detail loaded per stage
│   │   ├── agents.md                   Claude Code, Codex, Cursor, pi, omp, ...: what replaces what
│   │   ├── targets.md                  localhost (all dev apps up) vs production rules
│   │   ├── parallel-work.md            subagents per stage, CPU/memory safe area
│   │   ├── required-tooling.md         100x, agent-browser, emilkowalski, impeccable, /goal
│   │   ├── discovery-and-flows.md      routes, roles, states, PLAN.md, step scripts
│   │   ├── design-review.md            review rounds, AI slop, motion chain, wording
│   │   ├── recording.md                data, clean screen, overlay, takes
│   │   ├── bug-gates.md                functional and visual QA, BUGS.md
│   │   ├── audio.md                    narration (SOUND=on), API keys
│   │   ├── run-loop.md                 resume, intake, ledger, critics, pacing (from cook)
│   │   ├── history-and-updates.md      TIMESTAMPZ history, impact analysis, update runs
│   │   ├── versioning.md               manifest, versions, update runs
│   │   ├── deliverables.md             naming, route screenshots, guides
│   │   ├── goal-check.md               PROGRESS, GOAL CHECK, final report
│   │   └── agent-browser.md            verified commands and gotchas
│   ├── scripts/                    the bundled tools listed above (keys.py, self_update.py, impact.py, history.py, ...)
│   ├── assets/
│   │   ├── tour/tour.js            the recording-only overlay
│   │   └── templates/              starting files for OUTPUT_DIR
│   ├── VERSION                     the skill's version, read by self_update.py and preflight
│   └── THIRD_PARTY_NOTICES.md      license of code ported from cook (MIT)
├── examples/growthacker.id/        a real run: videos, guides, captions, plan, bugs, coverage
├── docs/images/                    growthacker.id preview GIFs used in this README
└── README.md
```

## Tested with

agent-browser 0.43.0, ffmpeg 9.0.2, Node.js 26 and Python 3.15 on macOS. Tested on a demo app with fictional data (desktop and mobile takes, captions, guides, the manifest, a narration mux with a byte-identical video stream and a per-card sync table, the production-build scan, every verification script) and on a live production site ([the growthacker.id example](#live-example-growthackerid): parallel rehearsals under the resource guard, two review rounds, impeccable's detector, three accepted takes). Also tested:

- **Install and update:** `npx skills add bahrulbangsawan/annotated-video-tutorials` from GitHub into a fresh project for Claude Code, Codex, Cursor, pi, OpenCode, Gemini CLI and Windsurf (424 KB, only the skill); `self_update.py` updating an older project install and an older global install to the newest commit.
- **Update runs:** `impact.py` and `history.py` on a test app: a page-only change refreshed one flow, a shared button and a navbar change refreshed both flows, a stylesheet with no importer went to `verify`, and the history folder held the old screenshots with before/after images.
- **Keys:** `keys.py` with fake keys in `.dev.vars`, `.env.local` and the shared config: found in the right order, warned when not gitignored, saved without echoing, masked in command output.
- **Triggering:** 20 realistic requests (10 that should start the skill, 10 near-misses), 3 runs each: 20/20 correct.

Not yet run inside agents other than Claude Code (only installed and checked), and the T3 Code secret card was built from T3 Code's source and docs, not tried in the app. A full run against your app is proven by the `GOAL CHECK` it prints.

## Changelog

| Version | Changes |
|---|---|
| 2.0.0 | Installs with `npx skills add` and updates itself; runs on any agent; update runs re-record only what the git commits touched, with timestamped screenshot and recording history; API keys the agent never sees, with T3 Code's secret card; fresh-context critics and a resumable ledger (from cook); six gated stages with two screenshot review rounds; localhost or production; parallel work under a CPU and memory guard; live growthacker.id example |
| 1.0.0 | First release: annotated takes with agent-browser, step scripts, captions, guides, coverage matrix, narration mux, GOAL CHECK |

## Credits

The run loop borrows from [cook](https://github.com/Leonxlnx/cook) by Leon Lin (MIT License): the one-message intake with defaults, the ledger that survives context resets, fresh-context critics with a numeric bar and calibration from your own ratings, labelling numbers as measured or eyeballed, progress notes, usage pacing and the stop check. `skills/annotated-video-tutorials/scripts/side_by_side.mjs` is ported from its `side-by-side.mjs`. See [`references/run-loop.md`](skills/annotated-video-tutorials/references/run-loop.md).
