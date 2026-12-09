# Deliverables: layout, naming, route screenshots, guides, README

## File layout (everything under OUTPUT_DIR)

```
README.md
COVERAGE.md
BUGS.md
CHANGELOG.md
SKILLS_USED.md
manifest.json
flows/NN-slug.md
scripts/NN-slug.<lang>.json              (+ NN-slug-mobile.<lang>.json)
guides/<lang>/NN-slug.md
videos/<lang>/NN-slug.mp4
videos/<lang>/NN-slug.silent.mp4         (only when SOUND=on)
captions/<lang>/NN-slug.vtt
audio/<lang>/NN-slug/SS.wav              (only when SOUND=on)
screenshots/
  routes/<app>/<route-slug>--<state>--<viewport>.png
  steps/<lang>/NN-slug/SS-<step-slug>.png
history/                                 index.json, HISTORY.md, <TIMESTAMPZ>--<sha>/ per run
                                         (before/, compare/, run.json, IMPACT.md, COMPARE.md)
.work/                                   timings, contact sheets, evidence, rehearsal output, tour-config.json
```

Naming:

- `<app>`: the app or package name when the project has several front ends,
  otherwise `app`.
- `<route-slug>`: the route path with `/` replaced by `_`, params kept by
  name, then reduced to lowercase letters, digits, hyphens and underscores:
  `/` → `_`, `/settings/users` → `_settings_users`, `/users/[id]/edit` or
  `/users/:id/edit` → `_users_id_edit`.
- `<state>`: `empty`, `loading`, `filled`, `validation-error`,
  `server-error`, `success`, `forbidden`, `not-found`, `dark`, plus the app's
  workflow statuses (`draft`, `submitted`, `approved`, `rejected`, ...).
- `<viewport>`: `desktop` or `mobile`.
- `NN`: two-digit flow number; `SS`: two-digit step number equal to the guide
  and the on-screen counter (`play_take.mjs --shots` names them
  `SS-<step id>.png`).
- Lowercase, hyphens and underscores only, no spaces. Mobile takes add the
  `-mobile` suffix to the slug.

## Stage 6: route screenshots

For every COVERAGE row, one full-page PNG:

```bash
agent-browser --session <role> set viewport 1920 1080          # 390 844 for mobile
agent-browser --session <role> open "<url>?record=1"
agent-browser --session <role> wait --load networkidle
agent-browser --session <role> eval "document.fonts.ready.then(() => document.fonts.status)"
agent-browser --session <role> screenshot --full $OUT/screenshots/routes/app/_settings_users--filled--desktop.png
```

- Overlay cleared (do not inject it), recording mode on, nothing annotated.
- The role that really sees that state, realistic data, fonts and data
  settled. `empty` rows were captured before seeding (Stage 3).
- `desktop` for every route; `mobile` for every route of a front end in
  `VIEWPORTS` as mobile; `dark` wherever the app offers dark mode
  (`agent-browser set media dark` or the app's own theme switch).
- Reaching states honestly: `validation-error` by submitting the real form
  wrong; `not-found` by a real missing id; `forbidden` as the lower role;
  `loading` by throttling or delaying the local API (`agent-browser network
  route` with a delayed response is acceptable for the screenshot only);
  `server-error` by making the local backend fail (stop a local dependency)
  or a `network route` returning 500 for the screenshot only. Never fake a
  state by editing the DOM.
- Check every image: dimensions (`sips -g pixelWidth -g pixelHeight <png>`
  on macOS, `file <png>` elsewhere): width equals the viewport width, no dev
  surface, no clipped or missing text, no placeholder data, no spinner unless
  the state is `loading`. Look at each one.
- A route × state that cannot be captured gets the reason in its COVERAGE
  row. Never substitute another state's image.

## Stage 6: guides

For every accepted take:

```bash
python3 $AVT/scripts/make_guide.py --out-dir $OUT --script $OUT/scripts/$F.$L.json \
  --timings $OUT/.work/timings/$L/$F.json --manifest $OUT/manifest.json --sound <off|on>
```

The guide (in that language) contains: title, audience and role, flow
version, recording date; prerequisites; the video (relative link), caption
file, duration, narration yes/no; numbered steps identical in number, title
and explanation to the cards, each with its `mm:ss` timestamp and its step
screenshot embedded by relative path; states shown and what to do on errors
(`states`, `onError` in the script); routes passed through linked to their
clean route screenshots (`routes` in the script); link to the flow
definition. Do not hand-edit step text in a guide: fix the script and
regenerate (PATCH bump if no new take is needed).

## README.md (index)

From `assets/templates/README.md`:

- All tutorials grouped by role; per tutorial: number, title, version,
  duration, languages, links to each language's video, guide and the flow
  definition.
- Blocked flows (with the decision needed) and retired flows listed
  separately.
- Links to `COVERAGE.md`, `BUGS.md`, `CHANGELOG.md`, `SKILLS_USED.md`,
  `manifest.json`.
- Generate it from `manifest.json` (a short inline Python snippet is fine) so
  it never disagrees with the manifest.

Then fill COVERAGE.md's `Timestamp` column from the final timings (the start
of the card where that route × state is shown), and its `Video` and
`Route screenshot` links.
