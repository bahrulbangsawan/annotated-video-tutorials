# Annotated Video Tutorials

**A Claude Code skill that records an annotated HD video tutorial for every user flow and every role of your web app, then writes the guides, captions, screenshots and coverage report to go with them.**

Each video plays like a product tour. The page dims, the element in use sits in a spotlight, and a short card explains what to do and why. A viewer with the sound off who has never seen the app can follow every step.

![A tutorial step: the name field in a spotlight with an explanation card beside it](docs/images/step-card-desktop.png)

---

## Contents

- [What you get](#what-you-get)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Parameters](#parameters)
- [Output](#output)
- [Step scripts](#step-scripts)
- [How a finished run is verified](#how-a-finished-run-is-verified)
- [Updating tutorials after the app changes](#updating-tutorials-after-the-app-changes)
- [Bundled scripts](#bundled-scripts)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)
- [Repository layout](#repository-layout)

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
| Index, changelog, skill usage log, manifest | project | `README.md`, `CHANGELOG.md`, `SKILLS_USED.md`, `manifest.json` |

It also guarantees a few things about the recordings:

- **Every flow is shown working.** Each flow is rehearsed before it is recorded. Functional and visual bugs found in rehearsal are fixed in the app first and logged in `BUGS.md`, so no video teaches users a broken path.
- **One continuous take per video.** Nothing is cut, trimmed or sped up. A take with any mistake is thrown away and the whole flow is recorded again.
- **Realistic, fictional data.** No "test", "lorem ipsum" or "John Doe" on screen, and no real person's details.
- **A clean screen.** Dev toolbars, error overlays, devtools and debug badges are hidden. The tour overlay is the only thing on screen that is not part of the app.
- **Nothing reaches production.** The overlay is injected by the browser while recording and is never bundled into your app. A final check scans the production build to prove it.
- **Only what changed is re-recorded.** Every flow is versioned and fingerprinted, so a later run updates just the flows a code change affected.

## How it works

```mermaid
flowchart LR
  A[Discover<br/>routes, roles, states] --> B[Define flows<br/>+ step scripts]
  B --> C[Rehearse<br/>+ bug gates]
  C -->|bug found| D[Fix in app code<br/>+ review]
  D --> C
  C -->|clean| E[Record one take<br/>with live overlay]
  E --> F{Checks pass?}
  F -->|no| E
  F -->|yes| G[Captions, guide,<br/>narration, manifest]
  G --> H[Route screenshots,<br/>index, GOAL CHECK]
```

1. **Discover.** The agent reads your project (README, router, auth, seed code) to find every route, role and state. Nothing about your stack is assumed.
2. **Define.** Routes are grouped into flows named by what the user is trying to do: "Add User", "Approve Request". Each flow gets a definition file and a step script per language.
3. **Rehearse and fix.** Each flow runs once without recording. Two gates catch problems: a functional gate (errors, failed requests, wrong data, missing permission checks) and a visual gate (overflow, clipping, overlaps, broken images, stress data from `break-ui`, and a screenshot of every step checked by eye). Every bug is fixed in the app, reviewed, and re-tested.
4. **Record.** [`agent-browser`](https://www.npmjs.com/package/agent-browser) records one take while the overlay draws the spotlight and cards live. The pointer glides to each element, text is typed one character at a time, and every card is held long enough to read.
5. **Verify and publish.** Every video goes through ffprobe, a contact-sheet review and a word-for-word check of cards against captions and guides. Then the agent writes the captions, guide, manifest entry and coverage timestamps.

The run is orchestrated by the [100x](https://github.com/DeadInternetStudios/100x-engineer-skill) workflow (plan → core → build → polish → test → review → finish). The overlay's motion and the app fixes follow the [emilkowalski design skills](https://github.com/emilkowalski/skills). Claude Code's `/goal` holds the run to a final, provable `GOAL CHECK`.

### Mobile

When you ask for mobile, the same flows are recorded at 390x844. Cards sit above or below the spotlight, with text at 15 px or larger.

![Three mobile tutorial steps with cards above and below the spotlight](docs/images/step-cards-mobile.png)

## Requirements

| Requirement | Version | Check |
|---|---|---|
| [Claude Code](https://docs.claude.com/en/docs/claude-code) | 2.1.139+ (for `/goal`) | `claude --version` |
| Node.js | 22+ | `node --version` |
| Python | 3.9+ | `python3 --version` |
| [agent-browser](https://www.npmjs.com/package/agent-browser) + its Chrome | tested on 0.43.0 | `agent-browser --version` |
| ffmpeg and ffprobe, built with libx264 | tested on 9.0 | `ffmpeg -version` |
| [100x skill](https://github.com/DeadInternetStudios/100x-engineer-skill) | latest | `100x doctor` |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) | latest | listed in Claude Code's skills |
| Your app running locally (or on a disposable dev environment) | — | — |
| For narration only: an ElevenLabs or Gemini API key | — | `ELEVENLABS_API_KEY` or `GEMINI_API_KEY` set |

The agent installs whatever is missing at the start of a run. It stops and tells you if an install needs credentials or input it doesn't have.

## Installation

### 1. Install the skill

Pick one:

```bash
# With the skills CLI, into the current project
npx skills@latest add bahrulbangsawan/annotated-video-tutorials

# Or clone it for every project on this machine
git clone https://github.com/bahrulbangsawan/annotated-video-tutorials.git \
  ~/.claude/skills/annotated-video-tutorials

# Or clone it into one project only
git clone https://github.com/bahrulbangsawan/annotated-video-tutorials.git \
  .claude/skills/annotated-video-tutorials
```

If you set `CLAUDE_CONFIG_DIR`, use `$CLAUDE_CONFIG_DIR/skills/` instead of `~/.claude/skills/`.

### 2. Install the companion tools

In a terminal at your project root:

```bash
npm install -g agent-browser && agent-browser install     # browser automation and recording
brew install ffmpeg                                       # or: sudo apt install ffmpeg

npm install -g github:DeadInternetStudios/100x-engineer-skill
100x install
100x doctor

npx skills@latest add emilkowalski/skills                 # select all skills and your agent
```

### 3. Check everything

```bash
bash ~/.claude/skills/annotated-video-tutorials/scripts/preflight.sh
```

Each requirement gets one PASS or FAIL line, and the last line should read `== preflight PASS`:

```
node --version               PASS   v22.12.0
claude --version             PASS   2.1.340 (Claude Code)
100x on PATH                 PASS   /usr/local/bin/100x
skill emil-design-eng        PASS   ./.claude/skills/emil-design-eng
...
agent-browser browser        PASS   headless launch ok
ffmpeg libx264               PASS   present
== preflight PASS
```

Restart Claude Code after installing skills so it loads them.

## Quick start

1. Start your app locally, the way your project's README says.
2. Start Claude Code at the project root, in auto mode:

   ```bash
   claude
   ```

3. Run 100x setup once per machine. It asks you a few questions:

   ```
   /100x-setup
   ```

4. Start the run:

   ```
   /100x Record annotated video tutorials for every user flow. LANGUAGE=en,id SOUND=off VIEWPORTS=desktop,mobile
   ```

5. Right after that, set the goal so the run can't end until everything is proven. Copy the full `/goal` line from [SKILL.md → How the run is launched](SKILL.md#how-the-run-is-launched).

Any parameter you leave out is asked once, in one batch. After that the agent works through the phases and prints a `PROGRESS` block at the end of each one. It finishes with a `GOAL CHECK` and a final report.

> **Plan for a long run.** A full first run on a real app typically takes several hours and 100+ turns: discovery, rehearsals, bug fixes, and a full-length take per flow. If the session is interrupted, `/100x-continue` resumes it without re-recording flows that were already accepted.

You can also trigger the skill in plain words, without naming it: *"make tutorial videos for every page of this app"*, *"record walkthroughs for each user role"*, *"buat video tutorial untuk semua alur aplikasi"*.

## Parameters

| Parameter | Values | Default |
|---|---|---|
| `LANGUAGE` | `en`, `id`, or any BCP-47 code. Several are allowed; each gets a full set of videos | asked |
| `SOUND` | `off`: written explanations only. `on`: spoken narration plus written explanations | asked |
| `TTS_PROVIDER` | `elevenlabs` or `gemini` (only when `SOUND=on`) | asked |
| `TTS_VOICE` | voice name or ID per language (only when `SOUND=on`) | provider's default voice for the language |
| `VIEWPORTS` | `desktop` (1920x1080), `mobile` (390x844), or both | `desktop`; mobile is added for responsive end-user UIs |
| `SCOPE` | `all`, or a list of features, flows or routes | `all` on the first run; changed flows afterwards |
| `OUTPUT_DIR` | a folder inside the project | `tutorials/` |
| `KEEP_OLD_VERSIONS` | `yes` archives replaced media; `no` deletes it | `no` |

## Output

Everything is written inside your project, under `OUTPUT_DIR`:

```
tutorials/
├── README.md                 index of all tutorials, grouped by role
├── COVERAGE.md               every route × state → video, timestamp, screenshot
├── BUGS.md                   bugs found, fixed and verified (or blocked, with the reason)
├── CHANGELOG.md              dated version history of every flow
├── SKILLS_USED.md            every skill invocation, by phase
├── manifest.json             flows, versions, fingerprints, file hashes
├── flows/03-add-user.md      UX flow definition
├── scripts/03-add-user.en.json
├── guides/en/03-add-user.md
├── videos/en/03-add-user.mp4
├── videos/en/03-add-user-mobile.mp4
├── captions/en/03-add-user.vtt
├── audio/en/03-add-user/01.wav           (SOUND=on)
└── screenshots/
    ├── routes/app/_settings_users--filled--desktop.png
    └── steps/en/03-add-user/01-open-form.png
```

What one video contains, from start to finish:

1. **An opening card**, centred: the tutorial's title, who it's for, and what to have ready.
2. **One spotlighted step per action or result**, each with a counter ("Step 3 of 9"), a title of at most 40 characters and an explanation of at most 160. Results are steps too: validation messages, success toasts and status badges each get their own card.
3. **A closing card**, centred: "Done", what was accomplished, and what happens next.

A contact sheet of one take, opening card to closing card:

![Contact sheet of one take: opening card, three steps with their results, closing card](docs/images/contact-sheet.png)

### An example guide

Each guide repeats the video's cards word for word, adds a timestamp and a screenshot to every step, and links the video, the captions and the flow definition:

```markdown
# Register a new patient

- **Audience:** Front-desk staff
- **Role:** receptionist
- **Flow version:** 1.0.0
- **Recorded:** 2026-12-09

## Watch the video

- **Video:** [01-register-patient.mp4](../../videos/en/01-register-patient.mp4)
- **Captions:** [01-register-patient.vtt](../../captions/en/01-register-patient.vtt)
- **Duration:** 00:48

## Steps

### 1. Enter the full name

`00:08` · Step 1 of 3

Type the name exactly as it appears on the patient's ID card.

![Screenshot 1: Enter the full name](../../screenshots/steps/en/01-register-patient/01-name.png)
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

The agent writes these scripts for you. The full example is [`assets/templates/step-script.example.json`](assets/templates/step-script.example.json), and every field is documented in [`references/discovery-and-flows.md`](references/discovery-and-flows.md).

**Supported actions:** `click`, `dblclick`, `hover`, `type`, `keyboard`, `press`, `select`, `check`, `uncheck`, `upload`, `download`, `drag`, `navigate`, `scroll`, and `none` (a result step).

**Timing rule:** each card stays on screen for at least 2.5 s plus 1 s per 15 characters of text, or longer when narration needs it. After each action, the result is held for about 1.5 s.

## How a finished run is verified

A run only counts as done when it prints a `GOAL CHECK` in which every line is PASS and shows the command output that proves it:

| # | Check | Proven by |
|---|---|---|
| 1 | `100x doctor` passes and `100x finish` exits 0 | 100x CLI |
| 2 | Every required emilkowalski skill was installed and used | `preflight.sh`, `SKILLS_USED.md` |
| 3 | Flows = videos = guides = captions per language, and every file hash matches the manifest | `verify_outputs.py` |
| 4 | Every video has the right resolution, is H.264 at 30 fps, and has the right number of audio streams | `probe_videos.py` |
| 5 | `BUGS.md` has no open entries | `verify_outputs.py` |
| 6 | Every route × state has a video, a timestamp and a screenshot, or a written reason | `verify_outputs.py` |
| 7 | The production build contains no tour overlay and no recording mode | `check_prod_build.sh` |

An example of the ffprobe table behind check 4:

```
file                                    size codec  fps     audio  dur(s)  result
en/01-register-patient.mp4         1920x1080 h264   30/1        0    48.0  PASS
en/01-register-patient-mobile.mp4    390x844 h264   30/1        0    47.6  PASS
```

## Updating tutorials after the app changes

Run the skill again. When a `manifest.json` already exists, the agent runs an update instead of starting over:

1. It fingerprints each flow's source files and compares them with the manifest.
2. It classifies every flow as **unchanged**, **changed**, **new** or **retired**.
3. It re-records only the changed and new flows. Files of unchanged flows stay byte-identical.
4. It bumps each touched flow's version and adds a dated changelog entry:

| Bump | When |
|---|---|
| MAJOR | steps were added, removed or reordered, or the flow's routes changed |
| MINOR | same steps, but the UI, copy or data changed enough to need a new take |
| PATCH | a guide, caption or narration fix that needs no new take |

Retired flows stay listed in the manifest and the index, and their numbers are never reused.

## Bundled scripts

The skill's own tools, used by the agent during a run. You can also run them yourself from the project root (`AVT` = the skill folder).

| Script | What it does | Example |
|---|---|---|
| `scripts/preflight.sh` | Checks every required tool and version | `bash $AVT/scripts/preflight.sh --sound on` |
| `scripts/validate_scripts.py` | Lints step scripts: length limits, sentence count, required cards, selectors, placeholder data. Prints each card's hold time and the video's estimated length | `python3 $AVT/scripts/validate_scripts.py tutorials/scripts/*.json` |
| `scripts/play_take.mjs` | Plays a step script as a rehearsal or a recorded take. Exits 2 if the take must be discarded | see below |
| `scripts/visual_checks.js` | In-page visual QA: overflow, off-screen elements, clipped text, overlapping controls, broken images | `agent-browser eval --stdin < $AVT/scripts/visual_checks.js` |
| `scripts/contact_sheet.py` | Tiles one frame per card, settled and after its result, for review by eye | `python3 $AVT/scripts/contact_sheet.py --video … --timings … --out sheet.png` |
| `scripts/make_vtt.py` | Writes captions from the script and the take's real timings | `python3 $AVT/scripts/make_vtt.py --script … --timings … --out …vtt` |
| `scripts/make_guide.py` | Writes the step-by-step guide (English and Indonesian headings built in) | `python3 $AVT/scripts/make_guide.py --out-dir tutorials --script … --timings …` |
| `scripts/narration.py` | Normalises narration clips, places them at each card's real start, muxes without touching the video, and verifies the result | `python3 $AVT/scripts/narration.py prep …` / `mux …` |
| `scripts/manifest_tool.py` | Fingerprints sources, registers takes, diffs for update runs, bumps versions | `python3 $AVT/scripts/manifest_tool.py diff --out-dir tutorials` |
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

[`assets/tour/tour.js`](assets/tour/tour.js) is a dependency-free overlay that the driver injects into the page with `agent-browser eval`. Your app's code and bundle are never touched. It:

- dims the page and cuts a rounded spotlight around the target, following it through scrolling and layout shifts;
- places the card on the side with the most free space (above or below on mobile), and moves it if a result appears underneath;
- never covers its target, never blocks clicks, and keeps agent-browser's pointer above the dim;
- uses your app's own font and design tokens through one shared `tour-config.json`;
- audits itself on every step (card clipped, target covered, text too small or overflowing), and the take fails if any check fails.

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
| `preflight FAIL` on emilkowalski skills | Run `npx skills@latest add emilkowalski/skills`, then restart Claude Code. |

## FAQ

**Does this change my app?**
Only to fix bugs found during rehearsal, which are logged in `BUGS.md`, plus, where needed, a dev-only recording-mode flag that hides dev toolbars and a few `data-testid` attributes for stable selectors. Every change outside `OUTPUT_DIR` is listed in the final report and left uncommitted.

**Will it commit or push anything?**
No, not unless you ask.

**Can it run against production?**
No. It records only against a local stack or a disposable dev environment, and stops if only a production URL is reachable.

**Which frameworks are supported?**
Any web app that runs in Chrome. The agent discovers routes from your router (Next.js, Remix, React Router, SvelteKit, Nuxt, Angular, TanStack Router, Rails, Laravel, Django and others) rather than assuming a stack.

**What does narration cost?**
One TTS request per card, per flow, per language, made to ElevenLabs or Gemini with your own key. With `SOUND=off` there are no API calls at all.

**What if a bug can't be fixed safely?**
If a fix needs a product decision, or touches schema migrations, authentication or payments, the flow is marked `blocked` with the reason. The run continues with the other flows, and the blocked flow is listed in the index and the final report.

## Repository layout

```
annotated-video-tutorials/
├── SKILL.md                 the workflow Claude follows
├── references/              detail loaded per phase
│   ├── required-tooling.md      100x, emilkowalski skills, /goal
│   ├── discovery-and-flows.md   routes, roles, states, step scripts
│   ├── recording.md             data, clean screen, overlay, takes
│   ├── bug-gates.md             functional and visual QA, BUGS.md
│   ├── audio.md                 narration (SOUND=on)
│   ├── versioning.md            manifest, versions, update runs
│   ├── deliverables.md          naming, route screenshots, guides
│   ├── goal-check.md            PROGRESS, GOAL CHECK, final report
│   └── agent-browser.md         verified commands and gotchas
├── scripts/                 the bundled tools listed above
├── assets/
│   ├── tour/tour.js         the recording-only overlay
│   └── templates/           starting files for OUTPUT_DIR
└── docs/images/             screenshots used in this README
```

## Tested with

agent-browser 0.43.0, ffmpeg 9.0.2, Node.js 26 and Python 3.15 on macOS, using a demo app with fictional data. The tests covered desktop and mobile takes, captions, guides, the manifest, a narration mux with a byte-identical video stream, the production-build scan and every verification script. A full run against a real production app depends on your project, and its proof is the `GOAL CHECK` the run prints.
