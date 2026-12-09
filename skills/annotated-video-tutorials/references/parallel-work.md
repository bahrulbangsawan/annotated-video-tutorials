# Parallel work and machine safety

Every stage uses subagents so a run with dozens of flows finishes in hours,
not days. The limit is the human's machine: each agent-browser session runs a
Chrome, and a recording adds ffmpeg encoding 1080p in real time. Too many at
once and the laptop swaps, takes drop frames, or the session crashes and the
run is lost. `scripts/resource_guard.py` decides how many may run.

## The safe area

The guard never plans into this headroom:

| Resource | Kept free | Red line (watcher sets PAUSE) |
|---|---|---|
| Memory | max(2 GB, 20 % of RAM) | free < max(1 GB, 12 %) |
| CPU | 30 % of cores (load per core ≤ 0.70; ≤ 0.60 while a take records) | load per core > 0.90 |

Assumed cost per unit of work, and hard caps that apply even on a big machine:

| Kind | What it is | Memory | CPU | Max at once |
|---|---|---|---|---|
| `light` | a subagent with no browser: read code, write docs, review copy, call TTS, build captions or guides | 0.5 GB | 0.3 core | 6 |
| `browser` | a subagent driving one agent-browser session: rehearsal, screenshots, visual checks | 1.2 GB | 1 core | 3 |
| `recorder` | one recorded take (Chrome screencast + x264 at 1080p30) | 2 GB | 2 cores | 1 |

On macOS free memory comes from `memory_pressure` (what the system itself
counts as available), on Linux from `MemAvailable`.

## Commands

```bash
G="python3 $AVT/scripts/resource_guard.py --state-dir OUTPUT_DIR/.work/resources"
$G watch --interval 5          # Stage 1, run in the background for the whole run
$G status                      # table + JSON: load, free RAM, chrome/ffmpeg counts, slots
$G slots --kind browser        # how many browser subagents may start now (0 while PAUSE)
$G wait --kind recorder        # blocks until one may start; exit 3 after --timeout (default 900 s)
```

The watcher appends to `monitor.log`, writes `status.json`, creates `PAUSE`
when the red line is crossed and removes it after three calm readings in a
row. It never kills anything. Print `$G status` in each `PROGRESS` block.

## Who does what

You are the orchestrator. You talk to the human, hold the plan, decide, and
are the only writer of the shared files (`PLAN.md`, `BUGS.md`, `COVERAGE.md`,
`manifest.json`, `SKILLS_USED.md`, `CHANGELOG.md`). Subagents write only to
their own paths and return a short summary; you merge it into the shared files.

| Stage | Subagents (kind) | Split by |
|---|---|---|
| 1 Setup | discovery: routes, roles, states, apps, seed and auth code (light) | front end / package |
| 1 Setup | draft flow definitions and step scripts (light) | flow group |
| 2 Plan | fresh-eyes reviewer of the revised plan (light) | one per revision |
| 3 Round 1 | rehearsal + screenshots + `visual_checks.js` (browser) | flow × viewport |
| 3 Round 1 | design passes: impeccable detect/critique, break-ui, fix-layout-shift, interrupt-ui, the motion chain (browser or light) | skill; motion chain stays in order |
| 3 Round 1 | fixers (light, plus browser to re-check) | code area: never two fixers on the same files |
| 4 Round 2 | re-screenshots (browser) | flow × viewport |
| 4 Round 2 | wording review (light) | language |
| 4 Round 2 | TTS clips + `narration.py prep` (light) | flow × language |
| 5 Record | the take (recorder): ONE at a time, nothing else in a browser meanwhile | — |
| 5 Record | captions, mux + sync, manifest record (light) | accepted video |
| 6 Deliver | route screenshots (browser), guides and index (light) | route group / language |

Ordering still matters: flows that create data run before flows that use it;
the motion chain runs skill by skill; a fixer and a rehearsal of the same flow
never run at the same time.

## Subagent brief (copy and fill in)

```
Goal: <one sentence>
Inputs: <files / flow / URL / role / viewport>
Before opening a browser: run `python3 $AVT/scripts/resource_guard.py --state-dir <OUTPUT_DIR>/.work/resources wait --kind <browser|light>`.
If <OUTPUT_DIR>/.work/resources/PAUSE exists, wait for it to go away before each new browser action batch.
Use agent-browser with `--session <unique-name>` and close that session when done.
Write only to: <paths under OUTPUT_DIR/.work/...>. Do not edit PLAN.md, BUGS.md, COVERAGE.md, manifest.json, SKILLS_USED.md.
Target rules: <localhost | production: read-only except the listed records; one session only>.
Never print or write secrets. No git commits.
Return: <exact summary format: findings table / file list / PASS-FAIL with evidence>.
```

## When the machine is tight

- `slots` returns 0 or `wait` times out: finish or close running work first;
  run the stage serially. A slower run beats a crashed one.
- Chrome processes left behind by a finished subagent: close its session
  (`agent-browser --session <name> close`); if the session is unknown, list
  sessions with `agent-browser session list` and close the stale ones you
  started.
- A take that recorded while the machine was in RED is suspect: check
  `record stop` frames vs captured frames and the contact sheet, and re-record
  if frames were dropped (`animation-performance` if it keeps happening).
