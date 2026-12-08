# annotated-video-tutorials

A Claude Code skill that records an annotated HD video tutorial for every user
flow and every role of a web app, product-tour style: the page dims, the
element in use sits in a spotlight, and a short written card explains each
step. Alongside the videos it writes versioned flow definitions, route and
step screenshots, WebVTT captions, one guide per video, optional TTS
narration, a coverage matrix and a bug log, all inside the project. Bugs found
during rehearsal are fixed before anything is recorded, and later runs
re-record only the flows that changed.

The skill's instructions live in [SKILL.md](SKILL.md).

## Install

Copy or clone this folder into a skills directory Claude Code reads:

```bash
git clone <this repo> ~/.claude/skills/annotated-video-tutorials      # all projects
# or: <project>/.claude/skills/annotated-video-tutorials              # one project
```

## Requirements

- Node.js 22+, Claude Code 2.1.139+ (for `/goal`), Python 3
- [agent-browser](https://www.npmjs.com/package/agent-browser) with its Chrome (`agent-browser install`)
- ffmpeg and ffprobe with libx264
- The 100x skill and the emilkowalski skills, installed in the project:

```bash
npm install -g github:DeadInternetStudios/100x-engineer-skill
100x install && 100x doctor
npx skills@latest add emilkowalski/skills
```

`bash scripts/preflight.sh` checks all of it.

## Launch

1. Start Claude Code in the project in auto mode and run `/100x-setup` once.
2. Send `/100x` with your request, for example:
   `/100x record annotated video tutorials for every user flow (LANGUAGE=en,id SOUND=off VIEWPORTS=desktop,mobile)`
3. Right after, send the `/goal` line given in SKILL.md ("How the run is launched").

Missing parameters are asked once, in one batch.

## What's inside

| Path | Purpose |
|---|---|
| `SKILL.md` | The workflow: parameters, hard rules, phases 0-6, annotation spec, done criteria |
| `references/` | Detail per phase: tooling, discovery and step scripts, recording, bug gates, audio, versioning, deliverables, GOAL CHECK, agent-browser notes |
| `assets/tour/tour.js` | The recording-only tour overlay, injected by agent-browser (never bundled into the app) |
| `scripts/play_take.mjs` | Plays a step script as one continuous annotated take, or a rehearsal |
| `scripts/*.py`, `*.sh`, `*.js` | Validation, captions, guides, narration mux, manifest/versioning, ffprobe table, output and build checks, visual QA |
| `assets/templates/` | Starting files for the output folder |

Tested end to end with agent-browser 0.43.0 and ffmpeg 9 on macOS: desktop
(1920x1080) and mobile (390x844) takes, H.264 at 30 fps, captions, guide,
manifest, narration mux with a byte-identical video stream, and every
verification script.
