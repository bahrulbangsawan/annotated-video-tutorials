# agent-browser: verified commands and gotchas

Verified against agent-browser 0.43.0. Run `agent-browser --help` and
`agent-browser <cmd> --help` at the start of every run anyway; if a command
below changed, use the installed equivalent and list the substitution in the
final report. `agent-browser skills get core --full` is the CLI's own guide.

## Commands this skill uses

| Need | Command |
|---|---|
| Session per role | `agent-browser --session admin <cmd>` (cookies persist across commands) |
| Viewport | `set viewport 1920 1080` / `set viewport 390 844` (no scale argument: a scale switches recording to screenshot capture) |
| Navigate / wait | `open <url>` · `wait --load networkidle` · `wait <sel> --state visible` · `wait --text <t>` · `wait --url <pattern>` · `wait --fn <js>` |
| Fonts ready | `eval "document.fonts.ready.then(() => document.fonts.status)"` (eval awaits promises) |
| JS with quotes | `eval -b <base64>` or `eval --stdin <<'EOF' … EOF` |
| Record | `record start <file.mp4> --fps 30 --cursor [--contact-sheet]` · `record stop` (`--json` gives frames, capturedFrames, contactSheetPath) |
| Pointer | `mouse move x y` · `mouse down` · `mouse up` · `batch "mouse move 1 2" "wait 16" …` (one process, fast) |
| Type at human pace | `type <sel> --delay 70 -- "text"` (character by character; `--clear` to clear first) |
| Other actions | `click` `dblclick` `hover` `select <sel> <value>` `check` `uncheck` `upload <sel> <files>` `download <sel> <path>` `press <key>` `scroll down 400` `scrollintoview <sel>` |
| Screenshots | `screenshot <path>` (viewport) · `screenshot --full <path>` (full page) |
| Health | `errors [--clear]` · `console [--clear]` · `network requests [--clear] [--filter p]` |
| States for screenshots | `set media dark` · `network route <url> --body <json>` · `set offline on` |
| Headers / locale | `set headers '{"Accept-Language":"id-ID"}'` |
| Auth state | `--restore <name>` · `state save/load` · `auth save/login` |
| Init script | `--init-script <path>` at launch (alternative to eval injection) |

## JSON shapes (with `--json`)

- `eval` → `{"success":true,"data":{"result":<value>,...}}`
- `errors` → `{"data":{"errors":[...]}}`; `console` → `{"data":{"messages":[...]}}`
- `record stop` → `{"data":{"path","fps","frames","capturedFrames","contactSheetPath",...}}`

## Gotchas found while building this skill

- **The `--cursor` pointer is drawn only for real mouse movement.** Selector
  clicks (`click <sel>`) do not move it, so the video shows no pointer.
  `play_take.mjs` glides with `mouse move` steps and presses with
  `mouse down/up`. Do the same in any hand-driven take.
- The cursor element is `<agent-browser-recording-cursor>` at
  `z-index: 2147483647` on `<html>`; the overlay sits just below
  (`2147483000`) so the pointer stays visible above the dim.
- Elements appended to `<html>` inherit the browser default font (serif), not
  the app's body font; the overlay reads the body font explicitly.
- A recording started on a static page writes almost no frames until
  something repaints; the driver starts with a pointer glide and a 600 ms
  calm opening frame.
- Output was verified as 1920x1080 / 390x844, H.264, `r_frame_rate` and
  `avg_frame_rate` 30/1, 0 audio streams.
- `--contact-sheet` writes `<video>.contact-sheet.png` next to the video;
  `play_take.mjs --contact-dir` moves it to `.work/contact/` so `videos/`
  holds only videos.
- `agent-browser doctor` can report a failure for an unreachable download CDN
  or missing cloud-provider keys; for local recording only its launch test
  matters (`preflight.sh` checks that).
- **Pass absolute paths** for `screenshot`, `record start`, `upload` and
  `download`: the daemon resolves relative paths against its own working
  directory, not your shell's (the driver does this).
- Headless Chrome hides native scrollbars in screenshots; that is fine.
