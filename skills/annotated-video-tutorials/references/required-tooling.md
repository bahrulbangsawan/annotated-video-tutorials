# Required skills, commands and tools

All three requirements are mandatory. Verify each with printed output; a
requirement that is installed but never used still fails the run.

## 1. 100x (`DeadInternetStudios/100x-engineer-skill`)

Verify, printing the output of each:

```bash
node --version            # must be v22 or newer
command -v 100x
100x doctor               # must pass
```

If anything fails:

```bash
npm install -g github:DeadInternetStudios/100x-engineer-skill
100x install
100x browsers             # only when doctor reports missing browsers
100x doctor
```

- The `/100x` skills must be loaded in this session (they appear in the skill
  list). If `100x install` ran during this session and they are not listed,
  ask the human to restart the session and resend.
- If `/100x-setup` has never been run on this machine, stop and ask the human
  to run it: it asks them questions only they can answer.
- Before discovery (Stage 1, step 6), read the installed 100x skill files and its `docs/cli.md`
  (find them with `npm root -g` → `100x-engineer-skill/` and the installed
  skill folders). Follow its workflow as written; this skill only says what
  work goes into each 100x phase. Do not invent 100x commands: use the ones
  its docs list.
- 100x keeps state in `.100x/` and evidence in `verify/ledger.tsv`. Record
  every verification of this skill there in the format its docs give (ffprobe
  tables, hash checks, word checks, bug re-tests, build scan).
- Resume with `/100x-continue`, check progress with `/100x-status`. Never
  re-record a flow already accepted in `manifest.json` unless it changed.
- If a 100x step would commit or push, skip it and note it (no commits unless
  the human asks).

### Phase mapping

| 100x phase | Work |
|---|---|
| Plan | Stage 1 setup (installs, parameters, apps up, design system, discovery, PLAN.md, flows, coverage, draft scripts) and the Stage 2 approval gate |
| Core | The riskiest part first: tour overlay, recording mode, one throwaway take carried end to end (record, probe, contact sheet, captions, guide, audio mux if `SOUND=on`) |
| Build | Stage 3 data, rehearsals and bug fixes; Stage 5 takes |
| Polish | Stage 3-4 design review rounds (impeccable, emilkowalski skills, wording), contact-sheet reviews, Stage 6 route screenshots |
| Test | Every ffprobe, hash, count and word-for-word check, plus the project's own tests, lint and type checks after each fix |
| Review | Second-model review of every code change (bug fixes, recording-mode wiring) and of contact sheets and screenshots |
| Finish | `100x finish` exits 0 against the saved evidence |
| Report | The 100x report plus this skill's final report |

## 2. emilkowalski/skills

Verify the skill folders exist and the skills are invocable in this session
(`preflight.sh` lists where each was found). If missing:

```bash
npx skills@latest add emilkowalski/skills
```

Select all skills and the current agent; answer every prompt (use the CLI's
non-interactive flags if it has them; check `npx skills@latest add --help`).
Then confirm the folders exist. If installed during this session and not
invocable, stop and tell the human to restart the session and resend.

Read each skill's own instructions before you use it. Required uses:

Install all of them (the motion chain and review skills below are part of the
same repo). Each can also be added alone:
`npx skills@latest add emilkowalski/skills --skill <name>`.

| Skill | When it must be used | Typical evidence |
|---|---|---|
| `emil-design-eng` | Design and motion rules for the tour overlay, and for every UI fix | overlay tokens + motion decisions; each fix's review |
| `animate`, `choreograph` | Spotlight travel between steps, card enter/exit, opening/closing cards: curve, duration, sequencing | `MOTION` values chosen (or confirmed) with their reasoning |
| `review-animations` | Gate before the first real take: review the overlay's motion, fix every finding | findings list → fixed → re-review clean |
| `animation-performance` | Whenever a take shows dropped frames or stutter from the overlay or the app | `record stop` frames vs capturedFrames, fix, re-take |
| `break-ui` | Visual QA rehearsal of every flow: long names, empty lists, huge counts. Rehearsal only, never in a take; reset the data afterwards | findings in BUGS.md |
| `mobile-native` | Every mobile-viewport finding when `VIEWPORTS` includes `mobile` | BUGS.md entries citing it |
| `apple-design` | Reference when fixing layout, hierarchy and AI-slop findings | BUGS.md entries citing it |
| `ask-emil` | Whenever it is unclear which skill fits a finding | SKILLS_USED row |
| `remove-animations` | Stage 3 motion chain, step 1: remove motion that does not help | removals applied |
| `improve-animations` | Stage 3 motion chain, step 2: survey remaining motion, write and execute plans | plans + executed changes |
| `find-animation-opportunities` | Stage 3 motion chain, step 3: propose motion with exact values; the human picks which to build | proposals + the human's pick |
| `animate` | Stage 3 motion chain, step 5: build only the picked proposals (also used for the overlay) | built proposals |
| `animation-performance` | Stage 3 motion chain, step 6, and whenever a take drops frames | before/after per cause |
| `fix-layout-shift` | Stage 3 on every route at both viewports, cold cache, slow network, and through the flows | shifts found and fixed |
| `interrupt-ui` | Stage 3 on every animated element the flows touch | interruptions fixed |
| `learn-taste` | Once at the end, to save the run's design corrections to `DESIGN.md` | DESIGN.md diff |

If a skill has no natural trigger in this project (for example no stutter was
ever seen, so `animation-performance` was never needed), still invoke it once
for its stated purpose on the real material (e.g. audit the overlay's frame
pacing on the throwaway take) and log the outcome honestly. Never log an
invocation that did not happen.

Scope limit: these skills fix defects and shape the overlay. Do not add new
animations to the app or redesign screens that have no finding in `BUGS.md`.

## 3. impeccable (AI-slop detector and design system)

```bash
npx impeccable install            # in the project folder; or: npx skills add pbakaus/impeccable
npx impeccable --help             # CLI works
```

Then in the agent: `/impeccable init` (Stage 1, only when the project has no
`DESIGN.md`: document the existing design system from the code; do not
redesign). Used in Stage 3-4: `npx impeccable detect [--json] [--viewport 390x844] <src-dir|url>`
and `/impeccable critique` or `/impeccable audit`. Leave its optional hooks,
login and telemetry alone unless the human asks.

## 4. agent-browser skill

```bash
npx skills add vercel-labs/agent-browser
agent-browser skills get core      # load the core instructions in the session
```

## 5. `/goal`

- Built into Claude Code 2.1.139+; only the human can type it. Check
  `claude --version`.
- If no goal is active for the session, print the exact `/goal` line from
  SKILL.md, ask the human to send it, and continue working meanwhile.
- The evaluator reads only the conversation: print proof for every claim.

## Other tools

| Tool | Check | Install |
|---|---|---|
| agent-browser + Chrome | `agent-browser --version`, `agent-browser doctor` (launch test must pass) | `npm install -g agent-browser && agent-browser install` (Linux: `agent-browser install --with-deps`) |
| ffmpeg/ffprobe with libx264 | `ffmpeg -version`, `ffmpeg -encoders \| grep libx264` | `brew install ffmpeg` / `apt install ffmpeg` |
| python3 | `python3 --version` | system package manager |
| project dependencies | the project's documented install | the project's documented install |
| TTS (SOUND=on) | key present in env (never print it) | the human sets the key; provider SDK only if you choose to use it, plain HTTPS works |
| resource guard, app checker | `python3 $AVT/scripts/resource_guard.py status`, `check_apps.py --help` | bundled (standard library only) |

## SKILLS_USED.md

Start it in Stage 1 from `assets/templates/SKILLS_USED.md`. One row per
invocation, appended as it happens, never reconstructed at the end:

```
| # | Skill or command | Version / commit | Stage | Flow | Used for | Outcome |
|---|---|---|---|---|---|---|
| 1 | 100x doctor | 1.4.2 | Plan | — | preflight | pass |
| 7 | review-animations | a1b2c3d | Core | — | overlay motion gate | 3 findings, all fixed, re-review clean |
```

Get versions/commits from the installed package (`npm ls -g`, the skill
folder's git commit, or its frontmatter version). End the file with a summary
table by skill × stage; GOAL CHECK line 2 prints it.
