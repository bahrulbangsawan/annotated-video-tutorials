# Bugs found while preparing the tutorials

TARGET=production (https://growthacker.id). The site's source code is not part of this run, so findings cannot be fixed here; they are reported for the site owner. None of them is on a screen the two recorded flows show.

| ID | Flow | Type | Status |
|---|---|---|---|
| BUG-001 | — (home hero) | visual (AI slop: text occlusion) | blocked |
| BUG-002 | — (several sections) | visual (AI slop: stragglers, advisory) | blocked |
| BUG-003 | 01 (tour overlay) | visual (unclear card: spotlight cut through field suffix) | fixed |

## BUG-001 · Hero chart labels covered by the SVG graphic
- **Status:** blocked
- **Flow / step:** none (home page hero, not in a recorded flow)
- **Route / role / viewport:** / · visitor · desktop
- **Type:** visual (AI slop: text occlusion)
- **Found by:** `npx impeccable detect https://growthacker.id` (round 1)
- **Actual:** "You pay $0" and "until first results" labels are 100% covered by `svg.size-full.overflow-visible`.
- **Evidence:** .work/review/round-1/slop-desktop.json
- **Blocked reason:** no access to the site's source code in this run; reported to the site owner.

## BUG-002 · One-word last lines (advisory)
- **Status:** blocked
- **Flow / step:** none
- **Route / role / viewport:** / · visitor · desktop + mobile
- **Type:** visual (AI slop: straggler, repeating-gradient stripes; advisory)
- **Found by:** `npx impeccable detect` desktop and `--viewport 390x844` (round 1)
- **Actual:** "market.", "instead.", "further.", "subscriptions.", "work." alone on the last line; decorative repeating-gradient stripes. Suggested fix: `text-wrap: pretty` on body copy.
- **Evidence:** .work/review/round-1/slop-desktop.json, slop-mobile.json
- **Blocked reason:** no access to the site's source code in this run; reported to the site owner.

## BUG-003 · Spotlight cut through the field's unit suffix
- **Status:** fixed
- **Flow / step:** 01-estimate-subscription-revenue / steps 2-4 (desktop + mobile)
- **Type:** visual (unclear card)
- **Found by:** round-1 review sheet
- **Actual:** the spotlight wrapped only the `<input>`, so its ring crossed "IDR", "months" and "clients".
- **Fix:** step target is the bordered field wrapper (`div:has(> input)`), the typing still goes to the input (scripts/01-*.json).
- **Verification:** round-2 sheet shows the whole field inside the spotlight on desktop and mobile.
