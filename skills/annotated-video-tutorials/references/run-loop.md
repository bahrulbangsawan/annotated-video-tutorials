# Running a long run: intake, ledger, critics, pacing

Adapted from the cook skill by Leon Lin (https://github.com/Leonxlnx/cook,
MIT License): its intake message, ledger, fresh-context critics, calibration,
measured-vs-eyeballed rule, progress notes, usage pacing and stop check,
applied to tutorial runs. `scripts/side_by_side.mjs` is ported from its
`side-by-side.mjs`.

## 1. Start or resume

A run lasts hours and survives context compactions only through files. Before
any action, and again after every compaction:

- `OUTPUT_DIR/.work/LEDGER.md` exists and the run is not delivered: you are
  resuming. Read the ledger header, the Decisions list, the feedback inbox and
  the last two stage entries, plus `PLAN.md` and `manifest.json`. Continue
  from the next unfinished step. Do not re-ask, restart or redo accepted takes.
- No ledger: a first run, or an update run when `manifest.json` exists
  (`references/history-and-updates.md`).

When the human writes "continue", run the next step. Do not answer with a recap.

## 2. Intake: one message, every open question, a default for each

Stage 1 asks once. Read everything first (the request, `PLAN.md` if they wrote
one, the project's README and docs) and ask only what is still open. Each
question carries the default you will use, so the human can reply by number
or just "defaults":

| # | Question | Default when unanswered |
|---|---|---|
| 1 | Localhost or production? (production: URL and one tutorial account per role) | localhost |
| 2 | Languages? | the app's default locale |
| 3 | Sound: off, or narration with ElevenLabs or Gemini? | off |
| 3b | Only if sound is on and `keys.py check` finds no key: keep the key in this project's env file (`.env.local`, gitignored) or in the shared config for every project (`~/.config/annotated-video-tutorials/.env`)? | project env file |
| 4 | Viewports? | desktop; plus mobile for a responsive end-user UI |
| 5 | Scope: all flows, or named features? | all (update run: the impact list) |
| 6 | Anything that must or must not appear? | nothing extra |

End with: "If you have anything else, tell me now. After this I only stop at
the plan gate and the animation choice." If the human already said to decide
everything ("just do it", "I'm away"), send no questions: use the defaults,
write them under Decisions and start. With AskUserQuestion, the first four go
in one call with the default as the first, "(Recommended)" option.

Keep the human's words. A messy, dictated request is fine: clean it up, do not
rewrite it, and do not add requirements they did not ask for. Quote their key
lines in `PLAN.md` under "Your words".

## 3. The ledger

Copy `assets/templates/LEDGER.md` to `OUTPUT_DIR/.work/LEDGER.md` at the start.
It is the handoff to you after a compaction, to a subagent and to a later
session. Write entries a stranger could act on.

- **Header**: started at (TIMESTAMPZ), run id, target, parameters, gate states
  (plan approved, animation picks, takes accepted), best accepted take per
  flow.
- **Decisions**: one line each, made without asking, with the reason.
- **Feedback inbox**: the human's exact words with a timestamp. Handle them
  before anything a reviewer or critic found. Close an item only with proof (a
  screenshot path, a contact sheet, a sync table).
- **One entry per stage or review round**: what changed, scores, measured
  numbers, what was not checked and why, next focus.

## 4. Fresh-context critics

You built the plan, the overlay and the takes, so you rate them too high.
Every review round and every accepted take is also scored by critics:
subagents with zero context that receive only the images and the rubric below.
Do not tell them who made it, how long it took or what you think of it.

- At least 2 critics per round; 3 when they differ by more than 1.0 on any
  dimension. A different model as one of them helps.
- Take the median per dimension. Log raw and calibrated numbers.
- Your own score is logged and never decides anything.
- Without subagents: a fresh session that gets only the images and the rubric;
  if that is impossible too, score it yourself and mark it "self-scored".

Rubric, 1 to 10 per dimension. The bar is 9 on every dimension; one weak
dimension cannot hide behind the others.

| Dimension | 10 means | Typical failure |
|---|---|---|
| Spotlight | The ring wraps exactly the one element the step is about, nothing cut | ring through a suffix or label, on the wrong element, on a closed popover |
| Card | Readable at a glance, never covers its target or result, never clipped | over the field being typed in, pointer on the text, low contrast |
| Words | Short, one idea, says what to do and why, exact UI labels | filler, vague verbs, labels that differ from the screen |
| Screen | Realistic data, no dev surface, no bug, no AI slop, every state designed | "test" data, devtools badge, empty dropdown, clipped table |
| Pace | Every card readable before the action, results held long enough | action before reading time, result gone in a blink |
| Sound (`SOUND=on`) | Voice matches the card on screen, clean, even loudness | voice over the next card, clipping, a different voice per step |

Critic prompt for review sheets and contact sheets:

```text
You are a strict reviewer of product tutorial videos, seeing this for the first time.
Each image is one step of a screen tutorial: a dimmed page, a spotlight on one element,
and a card with a step counter, a title and an explanation.
Score each step 1 to 10 on: spotlight, card, words, screen, pace (pace only if timecodes are given).
The bar is 9. Then list the 3 weakest steps: which step, what is wrong, what to change.
Format:
Step 1: spotlight N, card N, words N, screen N
Weakest: 1) ... 2) ... 3) ...
```

For before | after images in an update run, ask instead: "Left is the old
version, right is the new one. List every visible difference, and say which
differences are not explained by this change: <the commit subjects>." An
unexplained difference is either a bug the feature introduced or a flow the
impact analysis missed.

**Calibration.** When the human rates a video ("this is a 6"), the gap to the
critics' median becomes an offset applied to every later score until they
rate again. The human's estimate is the truth.

## 5. Measured and eyeballed

Label every number in the ledger and the final report:

- **Measured**: a command produced it this round (ffprobe table, SSIM,
  hashes, sync table, `validate_scripts.py`, `verify_outputs.py`, timings).
- **Eyeballed**: a person or a model judged it (critic scores, "looks clean").

Never report a check that did not run. Write "not measured" instead.

## 6. Progress notes

At the end of every stage and review round, send a short note and keep
working in the same turn (do not wait for a reply except at the two gates):

```text
Stage 3, round 1, 2026-12-09T14:30:12Z. Sheet: tutorials/.work/review/round-1/index.html
Changed: spotlight now wraps the whole price field (BUG-003), dropdown "Branch" seeded with 6 branches.
Critics (median of 2): spotlight 9, card 8, words 9, screen 7.
Measured: validate_scripts --strict 12/12, impeccable detect 0 findings in recorded flows.
Next: card placement on mobile step 4, then round 2.
```

This sits next to the `PROGRESS` block the goal evaluator reads
(`references/goal-check.md`); the note is for the human, the block is proof.

## 7. Pacing usage

Runs are long. If usage can be read (a status command, a usage tool, numbers
the human gave), check it at every stage boundary:

- Aim for about 20% of a 5-hour window per hour; never use 100%.
- Ahead of pace: fewer parallel subagents, more review. Behind: more subagents
  on independent flows, within the resource guard's slots.
- Near the end of a window: finish the current step and write the ledger, so a
  hard stop never lands in the middle of a take or a file write.

## 8. Stop check

Stop only when all of these are true:

- Every flow in scope has an accepted take whose critic median is at or above
  the bar on every dimension, after calibration.
- `GOAL CHECK` is all PASS with proof.
- The human has the videos to review (Stage 6 hand-over).

If a hard limit comes first (turns, usage), finish the current step, write the
ledger and report plainly what is below the bar.

## 9. Never

- Ask a question outside intake, the plan gate and the animation choice.
- Let your own score decide that a take is good.
- Report a number you did not measure or a check you did not run.
- Use 100% of a usage window.
- Put keys, tokens, passwords or private data in anything that is published.
  Before the human publishes tutorials or pushes them to a public repo, scan:
  `git grep -nIE "(sk-[A-Za-z0-9]|api[_-]?key|secret|token|BEGIN [A-Z ]*PRIVATE KEY)" -- OUTPUT_DIR`,
  and look at every screenshot for real emails, names or tokens.
