# Running on any agent

The skill is plain files: `SKILL.md`, references, Python/Node/shell scripts and
templates. Any agent that can read a skill folder, run shell commands and
write files can run it. What differs between agents is only how they ask the
human, whether they have subagents, and whether 100x and `/goal` exist. This
file says what to use instead on each.

## 1. Find the skill folder (`AVT`)

The scripts are called as `$AVT/scripts/...`. `AVT` is the folder this
`SKILL.md` was loaded from. If your agent does not tell you the path, find it:

```bash
AVT="$(dirname "$(ls -d \
  ./.agents/skills/annotated-video-tutorials/SKILL.md \
  ./.claude/skills/annotated-video-tutorials/SKILL.md \
  ./.windsurf/skills/annotated-video-tutorials/SKILL.md \
  ./.omp/skills/annotated-video-tutorials/SKILL.md \
  ~/.agents/skills/annotated-video-tutorials/SKILL.md \
  ~/.claude/skills/annotated-video-tutorials/SKILL.md \
  ~/.codex/skills/annotated-video-tutorials/SKILL.md \
  ~/.cursor/skills/annotated-video-tutorials/SKILL.md \
  ~/.pi/agent/skills/annotated-video-tutorials/SKILL.md \
  ~/.omp/agent/skills/annotated-video-tutorials/SKILL.md \
  2>/dev/null | head -1)")"; echo "$AVT"
```

Project installs come first, so a project can pin its own version.

## 2. Capabilities and what to use instead

| Need | Claude Code | Codex, Cursor, pi, omp, OpenCode, Gemini CLI, Copilot, Windsurf, Cline, Amp, others |
|---|---|---|
| Ask the human (intake, plan gate, animation pick) | `AskUserQuestion` | The agent's own question tool if it has one; otherwise one plain numbered message with the default for each question, then **end the turn and wait**. Never guess past a gate. |
| Secret input (TTS key) | No secret tool: the human runs `keys.py save --prompt` in their own terminal | **T3 Code**: `request_secret` with `delivery: "file"` shows a private card; pass the returned path to `keys.py save --from-file` without reading it. Other agents with a secret tool: the same. Otherwise `keys.py save --prompt` in the human's terminal |
| Parallel work | Subagents (Agent tool) | The agent's subagents if it has them (omp, Codex, Cursor and others do). Without them, run the same roles one after another; the resource guard still applies to every browser and recorder you open. |
| Fresh-context critics | A new subagent | A subagent; else a separate fresh session (for example `codex exec`, `pi -p`, `omp -p`, `claude -p` with only the images and the rubric); else score it yourself and write "self-scored" in the ledger. |
| 100x | Required (Claude Code 2.1.139+) | Not available: run the same phases yourself (Plan = Stages 1-2, Core = start of Stage 3, Build/Polish = Stages 3-5, Test = every check, Review = critics and a second review of every code change, Finish = all checks pass) and record each verification in `verify/ledger.tsv` the same way. |
| `/goal` | Typed by the human | Not available: print `GOAL CHECK` at the end anyway, with proof under every line. |
| emilkowalski skills, impeccable, agent-browser skill | `npx skills add ...` | Same command; it installs into every detected agent (`-a <agent>` to choose). If an agent cannot load a skill by name, read that skill's `SKILL.md` from its folder and follow it. |
| Background processes (resource monitor) | `run_in_background` | `nohup ... &` with the PID written to `OUTPUT_DIR/.work/resources/watch.pid`, killed at the end. |
| Long runs | Context compaction | The ledger (`references/run-loop.md`): on resume, after a reset or in a new session, read it first. |

`GOAL CHECK` line 1 on an agent without 100x reads:
`1 PASS n/a: <agent> has no 100x; phases run by hand, evidence in verify/ledger.tsv (N rows)`
followed by `wc -l verify/ledger.tsv` and its last rows. Line 2 lists 100x as
"not available on <agent>", never as used.

## 3. What every agent needs

- A shell with Node.js 22+, Python 3.10+, ffmpeg/ffprobe with libx264, git.
- `agent-browser` on PATH with its browser (`agent-browser install`).
- Network access to the app (localhost or production) and, for narration, to
  the TTS provider.
- Permission to run long commands. Agents with an approval prompt per command
  (Codex default, Cursor) should be set to a mode that allows the run's
  commands for this project, or the human will be asked hundreds of times.

**Claude on the web or the desktop app without Claude Code** runs skills in
a sandbox that cannot reach the human's localhost or run agent-browser with a
real screen. There it can do Stage 1-2 (plan, flows, scripts) from an uploaded
copy of the code, but recording needs a local agent: Claude Code, Codex, pi,
omp, Cursor or another agent on the human's machine.

## 4. Installing for each agent

```bash
# every agent detected in this project (Claude Code, Codex, Cursor, pi, omp, OpenCode, Gemini CLI, ...)
npx skills add bahrulbangsawan/annotated-video-tutorials
# choose agents (space-separated)
npx skills add bahrulbangsawan/annotated-video-tutorials -a claude-code codex cursor pi opencode gemini-cli
# for all your projects
npx skills add bahrulbangsawan/annotated-video-tutorials -g
```

Where it lands: `.claude/skills/` for Claude Code, `.windsurf/skills/` for
Windsurf, and the shared `.agents/skills/` for Codex, Cursor, pi, OpenCode,
Gemini CLI, Cline, GitHub Copilot, Amp and the other "universal" agents. omp
reads a project's `.agents/` and `.claude/` folders, so a project install
covers it; for a global omp install, copy the folder to `~/.omp/agent/skills/`.
Without Node, `git clone` the repository and copy
`skills/annotated-video-tutorials/` into the agent's skills folder.
