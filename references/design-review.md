# Design review: rounds 1 and 2

Stage 3 finds and fixes everything that would make a tutorial show a broken
or careless screen; Stage 4 proves the fixes landed and polishes the words.
Both rounds work from a review sheet: every flow's step screenshots, with the
tour cards on, beside the card text.

```bash
python3 $AVT/scripts/review_sheet.py --out-dir OUTPUT_DIR --round 1 --lang en \
  --shots-root OUTPUT_DIR/.work/review/round-1/shots
# → OUTPUT_DIR/.work/review/round-1/index.html   (look at every image)
# → OUTPUT_DIR/.work/review/round-1/REVIEW.md    (findings per flow → BUGS.md)
```

Every finding becomes a `BUGS.md` entry (format in `bug-gates.md`) with the
skill that found it and the skill used to fix it. Log every skill run in
`SKILLS_USED.md`.

## Round 1, in this order

### 1. Forms and data first

They change what every later screenshot shows, so fix them before judging
anything visual.

- **Empty dropdowns, selects, comboboxes, radio groups, autocomplete lists:**
  open every one in every flow. No options, or only "Select..." → seed
  realistic values for the app's domain and locale (localhost: seed script,
  fixture, API or UI; production: only through the UI, only what the plan
  approved). Also seed lists, tables and charts so they are not empty, after
  capturing the `empty` state screenshots.
- **Validation:** for every field, try empty, too short, too long, wrong
  format (email, phone, date, number range, ID format), and a valid value. A
  bug is: bad input accepted, good input rejected (for example a local phone
  or postal code format, a name with an apostrophe or non-Latin letters), no
  message, a message that does not say how to fix it, a message far from its
  field, or a form that loses typed input on error. Fix in the app (client
  and server agree).
- **Functional bugs:** the gate in `bug-gates.md`.

### 2. AI slop (impeccable)

Run the detector on the source and on every route at both viewports:

```bash
npx impeccable detect --json src/ > OUTPUT_DIR/.work/review/round-1/slop-source.json
npx impeccable detect --json http://localhost:3000/<route> > ...                     # desktop (1280x800 default)
npx impeccable detect --json --viewport 390x844 http://localhost:3000/<route> > ...  # mobile
```

Then `/impeccable critique` (or `/impeccable audit`) on the main screens for
the tells only design review catches. The criteria come from
impeccable.style/slop. Read the per-rule page when a finding is unclear:

| Group | Tells to look for |
|---|---|
| Design system | font, colour, radius or font size outside `DESIGN.md` |
| Visual details | decorative grid backgrounds, hard offset shadows, border accent on rounded elements, glassmorphism everywhere, thick side-tab borders, hairline border + wide shadow, gradient stripes, extreme card radii, rough SVG illustrations |
| Typography | label above a heading, tiny interface text, one word alone on the last line, flat hierarchy, icon tile above every heading, italic serif display headlines, badge above the headline, oversized hero text, crushed letter spacing, one font for everything, all-caps body text |
| Colour and contrast | radial halos, soft spotlights behind content, the generic "AI palette", dark mode with glowing accents, gradient text, grey text on colour, beige everywhere |
| Layout and space | tiny numbered section labels, cards flush to the scroller edge, text covered by another element, hero-metric layouts, identical card grids, monotonous spacing, nested cards, overlong lines, content overflowing its container, clipped menus and popovers |
| Motion | pulsing status dots, decorative blinking cursors, auto-scrolling marquees, bounce or elastic easing |
| Copy | the same text repeated in one container, em-dash overuse, generic marketing claims, forced aphoristic contrast |
| Imagery | placeholder illustrations, jagged masks, images hidden under overlays, broken images |
| General quality | JS errors on load, content stuck waiting to appear, cramped padding, text touching the page edge, justified text, low contrast, skipped heading levels, tight line height, tiny body text, wide letter spacing |

Scope: fix tells on screens the tutorials show, within the app's own design
system. This is correction, not a redesign: no new visual language, no
screens rebuilt from scratch. Use `apple-design` and `emil-design-eng` for
hierarchy and polish decisions, `ask-emil` when unsure which skill fits.

### 3. Layout, breakage and interruption (emilkowalski)

- **`break-ui`** on every flow's screens: worst-case data (very long, very
  short, missing, huge counts, non-Latin, emoji). Fix every element that
  breaks, then reset that data. Localhost only, rehearsal only, never in a
  take; on production, reason from the code and fix locally.
- **`fix-layout-shift`** on every route at both viewports, cold cache and slow
  network, and through the main flows: anything that jumps while loading or
  after an interaction. Shifts look terrible on video.
- **`interrupt-ui`** on every animated element the flows touch: dialogs,
  drawers, menus, toasts, tabs. Close while opening, toggle fast, press
  Escape midway. Fix jumps, resets and clicks that are ignored.
- **`mobile-native`** for every mobile-viewport finding.
- **Scripted checks** per step: `agent-browser eval --stdin < $AVT/scripts/visual_checks.js`
  (overflow, off-screen, clipped text, overlapping controls, broken images).

### 4. The motion chain (emilkowalski, aiforui.dev "Fix an existing app")

Run on the app, in this order, applying each one's fixes before starting the
next:

1. `/remove-animations`: remove motion that does not help.
2. `/improve-animations`: survey what is left, write plans, then execute
   them (`/improve-animations execute <plan>`).
3. `/find-animation-opportunities`: propose motion that would help, with
   exact values. It builds nothing.
4. **Ask the human** which opportunities to build (AskUserQuestion,
   multiSelect, each option one proposal with its one-line reason). Build
   none if they pick none.
5. `/animate`: build only the picked proposals.
6. `/animation-performance`: check every changed animation for dropped
   frames; note which fixes are verified in code and which need a real device.

### 5. States and cards

- Every state a tutorial shows (empty, loading, filled, validation error,
  server error, success, forbidden, not found, workflow statuses) must look
  designed: a clear message, a next action, no raw error text, no layout jump.
- Every tour card: readable, inside the viewport, not covering its target or
  result, pointing at the right element, counter correct, uses the app font.
  The overlay audit catches most of this; the sheet catches the rest.

### 6. Fix, verify, re-check

Fixes go through 100x Build and Review: root cause, project conventions,
tests, lint and type checks pass. Re-run the screen's checks after each fix.

## Round 2

1. Re-capture every flow's screenshots into `round-2/shots` and build the
   round-2 sheet.
2. Compare with round 1 flow by flow: each round-1 finding visibly fixed,
   nothing new broken (re-run `impeccable detect` and `visual_checks.js` on
   changed screens). Anything left goes back to round 1 for that flow.
3. **Wording.** Per language, a wording subagent reads every card on the
   sheet with the screenshot beside it:
   - short: title ≤ 40, explanation ≤ 160 and ideally under 120, one idea per
     card, sentences under about 20 words;
   - clear: says what to do and why it matters to the viewer, in plain words,
     active voice, second person;
   - exact: quotes UI labels exactly as on screen, numbers match the data;
   - natural in the language (not translated word for word), consistent
     terms across all flows;
   - no filler ("simply", "just", "easily", "cukup", "silakan"), no
     exclamation marks or emoji, no marketing tone.
   `review_sheet.py` flags length, sentences and filler; the subagent judges
   the rest and proposes rewrites; you apply them to the scripts.
4. `validate_scripts.py --strict` on every script. The scripts are now final.
5. The round-2 `REVIEW.md` ends with a sign-off line per flow: `ready to record`
   or the reason it is not.
