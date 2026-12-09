# NN · <Flow title named by the user's goal>

- **Number / slug:** NN-slug
- **Version:** 1.0.0
- **Status:** active | blocked | retired
- **Role:** <the role that really performs this flow>
- **Goal:** <what the user achieves, one sentence>
- **Viewports:** desktop[, mobile]

## Preconditions and required data

- Signed in as <role> (<seed account name, never a real person>)
- <records that must exist; which earlier flow creates them>

## Routes passed through

| Route | States shown |
|---|---|
| `/path` | filled, validation-error, success |

## UX steps

| # | User action | System response |
|---|---|---|
| 1 | Clicks **Add user** | The form opens |
| 2 | Clicks **Save** with the form empty | "Email is required" appears under Email |
| 3 | ... | ... |

## States and branches covered

- <state> — step N
- Not covered here: <state> → covered in flow MM / reason

## Error handling

- <error> → <what the app shows> → <what the user should do>

## Source files

Globs fingerprinted by `manifest_tool.py` to detect changes:

- `src/...`

## Media

| Language | Viewport | Video | Guide | Captions |
|---|---|---|---|---|
| en | desktop | [video](../videos/en/NN-slug.mp4) | [guide](../guides/en/NN-slug.md) | [vtt](../captions/en/NN-slug.vtt) |

## Changelog
