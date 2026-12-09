# History and update runs

A tutorial set lives as long as the app. Features ship every week, so an update
run must never start from zero: it finds what the change touched, refreshes
only that, and keeps a dated record of every version of every screenshot and
recording. This file covers both: the history layout, and the update run built
on it.

## 1. Timestamps: TIMESTAMPZ

Every time is UTC, ISO 8601, ending in `Z`:

- Inside files (JSON, Markdown): extended format, `2026-12-09T14:30:12Z`.
- In folder names: basic format, `20261209T143012Z`. It is still ISO 8601,
  sorts correctly as text, and has no `:` (not allowed in Windows paths).

Never local time, never a time without `Z`.

## 2. Layout

Current files stay where guides, captions and the README link them. History
keeps only what each run replaced, plus why:

```
OUTPUT_DIR/
  screenshots/ videos/ captions/ guides/ ...      always the current version
  history/
    index.json                                    every run, oldest first
    HISTORY.md                                    readable log, newest first (generated)
    20261209T143012Z--9450e41/                    <TIMESTAMPZ>--<short commit of HEAD>
      run.json        startedAt / closedAt, kind (baseline / update), reason,
                      commit range (since..head, uncommitted yes/no), feature
                      commits, impact summary, every replaced / new / removed
                      file with old and new sha256
      IMPACT.md       impact.py report: commits, global and shared components, flows, routes
      impact.json
      before/<path>   the replaced files, byte for byte, same relative path
      compare/*.jpg   before | after, one image per changed screenshot
      COMPARE.md      every replaced file: identical / changed / new / removed, SSIM
```

`manifest.json` gains `lastRun: {commit, at, run}`; `impact.py` reads it as
the start of the next update's commit range. Each flow's `changelog` entries
and `CHANGELOG.md` lines name the run id, so a version can be traced to the
commits that caused it and to its before | after images.

`KEEP_OLD_VERSIONS`: screenshots are always kept in `before/` (that is the
version control of screenshots). Replaced videos and audio are kept only when
`yes`; with `no`, `history.py close --prune-media` deletes them from `before/`
and keeps their sha256 in `run.json`.

## 3. The tools

```bash
AVT=<skill dir>; OUT=tutorials
# first recording: a baseline run, nothing replaced
RUN=$(python3 $AVT/scripts/history.py start --out-dir $OUT --reason "First recording" --baseline)
...record everything...
python3 $AVT/scripts/history.py close --out-dir $OUT --run $RUN

# update run
RUN=$(python3 $AVT/scripts/history.py start --out-dir $OUT --reason "<one line: what shipped>")
python3 $AVT/scripts/impact.py --out-dir $OUT --md $OUT/history/$RUN/IMPACT.md --json $OUT/history/$RUN/impact.json
python3 $AVT/scripts/history.py stash --out-dir $OUT --run $RUN <paths relative to OUT> ...   # before overwriting anything
python3 $AVT/scripts/history.py check --current <current.png> --candidate <new.png>         # exit 0 = no visual change
python3 $AVT/scripts/history.py compare --out-dir $OUT --run $RUN
python3 $AVT/scripts/history.py close --out-dir $OUT --run $RUN [--prune-media]
python3 $AVT/scripts/history.py list --out-dir $OUT
node $AVT/scripts/side_by_side.mjs --out x.jpg before.png after.png [--aspect 390:844]
```

`stash` moves the current file into `before/` and records its hash, so the
new version can be written in its place. Stash first, then write. A path that
does not exist yet is recorded as new.

## 4. How impact is decided

`impact.py` reads git, not guesses:

1. **Commits**: `git log <lastRun.commit>..HEAD`, plus uncommitted and
   untracked changes (what the human is about to ship). Commits that only
   touch `OUTPUT_DIR` are ignored: saving tutorials is not a feature.
2. **Import graph**: it scans the app's source (`.ts .tsx .js .jsx .vue
   .svelte .astro` and stylesheets), resolves relative imports and tsconfig
   path aliases (`@/`, `~/`, `$lib/`), and follows every changed file upward
   to everything that imports it.
3. **Global components**: a change is global when the changed file
   - is declared in `manifest.json` `global.sources` (written in Stage 1
     discovery: layout, navbar, sidebar, header, footer, app shell, theme,
     tokens, global CSS, fonts, locale files), or
   - matches a built-in global pattern (root layouts, `_app`, `+layout`,
     `globals.css`, `tailwind.config`, `theme`, `tokens`, `*navbar*`,
     `*sidebar*`, `*header*`, `*footer*`, `fonts/`, `locales/`), or
   - is imported, at any depth, by a root layout (a button inside the navbar
     is on every screen).
4. **Per flow and per route**, using their `sources` globs:

| State | Meaning | What to refresh |
|---|---|---|
| `changed-global` | A global component changed and the flow/route shows it (`usesGlobal`, default true) | Everything of that flow or route: take, step screenshots, captions, guide, route screenshots |
| `changed-shared` | A shared component used by at least half the flows changed | Every flow that uses it |
| `changed-direct` | The flow's own files, or a component they import, changed | That flow only |
| `verify` | A stylesheet changed that no import reaches | Recapture its screenshots first, `history.py check`; re-record only where it really differs |
| `unchanged` | Nothing it uses changed | Nothing. Its files must keep their hashes |
| `missing-sources` | Its source globs match no file | Retire candidate: confirm in the app |

A flow whose screens do not show the global shell (a full-screen sign-in
page, a print view) gets `"usesGlobal": false` in the manifest so a navbar
change does not re-record it. Decide this in Stage 1 by looking at the route
screenshots, not from the code alone.

Impact from code is a strong hint, not proof. Two checks keep it honest:

- **Over-inclusion** is cheap to undo: for every flow marked changed, rehearse
  it and capture its step screenshots first, then `history.py check` each one
  against the current file. If every step is pixel-identical (SSIM ≥ 0.995)
  and the flow's script did not change, do not re-record: write "no visual
  change" in the plan and move on.
- **Under-inclusion** is the real risk: before closing the run, recapture the
  route screenshots of a sample of `unchanged` routes (at least one per app
  and viewport) and `check` them. Any difference means impact missed
  something: widen the scope, log why in the ledger, and refresh what it missed.

## 5. The update run, stage by stage

The six stages and both gates still apply, limited to what the update touches.

1. **Stage 1, setup.** `history.py start`, then `impact.py` into the run
   folder. Rescan routes: a new route becomes a new flow (next free number)
   or new steps of an existing flow. Update `global.sources` and the route
   list in the manifest if the app's shell moved.
2. **Stage 2, plan gate.** The plan shows `IMPACT.md` in plain words: which
   commits, which global or shared components, which flows and routes will be
   refreshed and why, which stay as they are, the version bump each refreshed
   flow gets, and the estimated recording time saved compared with a full run.
   The human approves the scope.
3. **Stages 3-4, review rounds**, for the refreshed flows only. Before writing
   any new screenshot, `stash` the old one.
4. **Stage 5, record.** `stash` the old video, captions and timings, then
   record. Discarded takes never reach history.
5. **Stage 6, deliver.** `history.py compare` builds before | after images;
   look at every one, they are also the best review of the feature itself.
   `manifest_tool.py bump` per refreshed flow with `--change` naming the
   commits; `history.py close` (with `--prune-media` when
   `KEEP_OLD_VERSIONS=no`); `manifest_tool.py diff` must show no hash
   mismatch for unchanged flows. The final report lists the run id,
   unchanged / changed / new / retired flows with old → new versions, and
   links `history/<run>/COMPARE.md`.

## 6. Rules

- Never edit or delete a closed run folder. History is append-only.
- Never record over a file that was not stashed first.
- The current folders always hold exactly one version of each file; history
  holds the rest.
- `history/` is small text plus screenshots; it belongs in the project's git
  if the tutorials are committed. Committing is still the human's decision.
