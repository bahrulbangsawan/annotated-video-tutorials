# Bug gates (every flow, every viewport, before its take)

These gates run inside the Stage 3 design review (`design-review.md`), which
adds the forms and data checks, impeccable's AI-slop detector,
`fix-layout-shift`, `interrupt-ui` and the motion chain. Stage 4 runs them
again on every changed screen.

Two gates: functional rehearsal, then visual QA. Record only after both pass.
The point: a tutorial shows the flow working; recording around a bug teaches
users a broken path and hides the bug from the team.

## Gate 1: functional rehearsal

```bash
agent-browser --session <role> errors --clear; agent-browser --session <role> console --clear
agent-browser --session <role> network requests --clear
node $AVT/scripts/play_take.mjs --mode rehearse ... --timings $OUT/.work/rehearsal/<lang>/<flow>.json
agent-browser --session <role> errors
agent-browser --session <role> console
agent-browser --session <role> network requests        # look for 4xx/5xx caused by the flow
```

A bug is anything that blocks or corrupts the flow: an action that fails,
wrong data saved (check the record afterwards in the UI or database), a broken
redirect, an unhandled error, a console error or failed request caused by the
flow, a missing permission check (a lower role can reach or do what it must
not). A take that the driver fails (exit 2) during rehearsal is also a
finding until proven to be a script mistake.

## Gate 2: visual QA

For every page and every step of the flow, in the app and in the overlay:

1. Scripted checks on each screen of the flow:
   `agent-browser eval --stdin < $AVT/scripts/visual_checks.js`
   (horizontal overflow, elements past the viewport, clipped text,
   overlapping interactive elements, broken images, fonts not loaded).
2. `break-ui` against the flow's screens in rehearsal: very long names and
   words, empty lists, huge counts and amounts, many items. Then reset that
   data. Never in a recorded take, never on production.
3. `npx impeccable detect` on the flow's URLs at both viewports, plus
   `fix-layout-shift` and `interrupt-ui` (details in `design-review.md`).
4. A screenshot of every step, collected into the review sheet
   (`review_sheet.py`), each one looked at by eye.

What counts as a visual bug:

- Overlap: elements or text covering each other.
- Clipping: text or controls cut off by a container or the viewport;
  truncation that hides meaning.
- Off-screen or misaligned: elements outside the viewport, horizontal scroll
  that should not exist, broken grid or spacing, misplaced popovers/dropdowns.
- Unclear card: unreadable, low contrast, covering its target, pointing at
  the wrong element, clipped.
- AI slop (the impeccable criteria in `design-review.md`): placeholder or filler copy, generic stock phrasing, inconsistent
  spacing or type scale, gratuitous gradients, shadows or emoji, mismatched
  icon sets, components ignoring the project's tokens, empty decorative
  sections.
- Also: broken images, missing icons, flash of unstyled text, layout shift
  after load, unreadable contrast, janky or pointless motion.

## BUGS.md entries

Template: `assets/templates/BUGS.md`. One entry per bug, written when found,
updated as it moves. `verify_outputs.py` parses `## BUG-NNN`, `**Status:**`,
`**Verification:**` and `**Blocked reason:**`, so keep those labels.

```markdown
## BUG-004 · Save button hidden behind the cookie bar on mobile
- **Status:** open | fixing | fixed | blocked
- **Flow / step:** 03-add-user-mobile / step 6
- **Route / role / viewport:** /settings/users/new · admin · mobile
- **Type:** functional | visual (overlap, clipping, off-screen, unclear card, AI slop, other)
- **Found by:** rehearsal | visual_checks.js | break-ui | screenshot review | contact sheet
- **Reproduction:** 1. ... 2. ...
- **Expected:** ...
- **Actual:** ...
- **Evidence:** screenshots/../evidence/BUG-004.png · console: ... · network: POST /api/users 500
- **Skill applied:** mobile-native
- **Root cause:** ...
- **Fix:** ... (files: src/components/CookieBar.tsx)
- **Review verdict:** approved by second model (100x Review), notes ...
- **Verification:** rehearsal re-run 2026-12-09, step 6 clear, visual_checks clean, tests/lint/typecheck pass
- **Blocked reason:** (only when blocked) ...
```

Keep evidence files under `OUTPUT_DIR/.work/evidence/`.

## Fixing loop

1. Hand each entry to a fixing agent immediately, through 100x Build (a
   builder agent fixes) and Review (the second model reviews). Give it the
   entry, the evidence and the matching emilkowalski skill:
   visual layout/hierarchy/slop → `apple-design` + `emil-design-eng`;
   motion/jank → `animate`/`choreograph`/`animation-performance`;
   mobile → `mobile-native`; unclear which → `ask-emil`.
2. The fix addresses the root cause in the app code, follows the project's
   conventions, and passes the project's tests, lint and type checks (print
   their output).
3. Re-run the rehearsal and both gates on the affected flow(s). Only then set
   **Status:** fixed and fill **Verification**.
4. Never hide a bug: no recording-only CSS, no alternative click path, no
   retake that avoids it.

## Blocked flows

If a fix needs a product decision, or touches schema migrations,
authentication, payments or another high-risk area, do not guess:

- Set the entry's **Status:** blocked with a **Blocked reason:** stating the
  decision needed and who should make it.
- Set the flow's status to `blocked` in `manifest.json` (with
  `blockedReason`), skip its take, list it in README under blocked flows and in
  the final report. Its COVERAGE rows get the reason.
- Continue with the other flows.
