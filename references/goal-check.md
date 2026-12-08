# PROGRESS, GOAL CHECK and the final report

## PROGRESS block (end of every 100x phase)

```
PROGRESS — <100x phase> complete
Done:      <what this phase finished, one line each>
Remaining: <phases and flows left>
Counts:    flows <active>/<total> (blocked <b>, retired <r>) · takes accepted <a>/<expected> per language
           step screenshots <n> · route screenshots <n>/<coverage rows> · bugs open <o> / fixed <f> / blocked <b>
Evidence:  <the command outputs printed in this phase, by name>
```

## Phase 6 order

1. 100x Review over every code change (bug fixes, recording-mode wiring,
   `data-testid` additions), all contact sheets and all screenshots. Fix every
   finding; a fix that changes a recorded screen re-records that flow (and
   re-runs its checks).
2. `learn-taste` → `DESIGN.md` with the design corrections made during the run.
3. Build production the way the project documents it, into its normal output
   folder.
4. `100x finish` (must exit 0).
5. Print GOAL CHECK, then the final report.

## GOAL CHECK

Run each command fresh, at the end, and paste its real output under its
line. Mark a line PASS only if the output proves it; otherwise FAIL with the
reason. If the run stops early (200 turns), print the same block with the
failing lines marked FAIL.

````
## GOAL CHECK

1. PASS|FAIL — `100x doctor` passes and `100x finish` exits 0
```
$ 100x doctor; echo "exit=$?"
$ 100x finish; echo "exit=$?"
```

2. PASS|FAIL — every required emilkowalski skill installed and invoked at least once
```
$ bash $AVT/scripts/preflight.sh | grep 'skill '
$ <print the summary table at the end of SKILLS_USED.md: skill × phase × count>
```

3. PASS|FAIL — flows in manifest.json = videos = guides = captions per language; hashes match
```
$ python3 $AVT/scripts/verify_outputs.py --out-dir <OUTPUT_DIR> --langs <langs>    # counts + hashes sections
```

4. PASS|FAIL — ffprobe table: resolution, H.264, 30 fps, audio stream count
```
$ python3 $AVT/scripts/probe_videos.py --out-dir <OUTPUT_DIR> --sound <off|on>
```

5. PASS|FAIL — BUGS.md has zero open entries
```
$ python3 $AVT/scripts/verify_outputs.py ...    # bugs section
```

6. PASS|FAIL — COVERAGE.md has no row without video, timestamp and route screenshot or a reason
```
$ python3 $AVT/scripts/verify_outputs.py ...    # coverage section
```

7. PASS|FAIL — production build output contains no tour helper and no recording mode
```
$ <the project's production build command>; echo "exit=$?"
$ bash $AVT/scripts/check_prod_build.sh <build output dir(s)> -- <recording-mode markers, e.g. record=1 RECORDING>
```
````

`verify_outputs.py` also proves the "also true" items: cards = captions =
guide steps word for word, and every guide step has its step screenshot.
Paste those sections too.

## Final report

```
## Final report

Parameters: languages … · sound … · TTS provider/model/voice … · viewports … · scope … · output …
Required skills: 100x <version/commit> · emilkowalski/skills <commit> · Claude Code <version> · /goal active: yes|no
Skill usage: <SKILLS_USED.md summary>
Run type: first | update — unchanged […], changed [NN old→new], new [...], retired [...]
Tools installed during preflight: …
agent-browser flag substitutions: … (or none)
Counts: flows … · videos … · steps … · route screenshots … · step screenshots … · size on disk `du -sh OUTPUT_DIR`
Step screenshots: Method A|B, because <evidence from the throwaway take>
Bugs: <per bug: type · flow · skill used · fix · files changed · review verdict · verification>
Blocked flows: <flow · decision needed · who>
Dev surfaces: <surface · how hidden (tool switch | recording flag | CSS hide)>
Production build check: <command and result, how the overlay's absence was verified>
Uncovered route × state: <row · reason>
Re-recorded takes: <flow · take # · why discarded>
Files changed outside OUTPUT_DIR: <list, including DESIGN.md, data-testid additions, recording-mode wiring; all uncommitted>
Not verified: <stated plainly, or "nothing">
```

Be exact and honest: a FAIL with a clear reason is worth more than a PASS
without proof.
