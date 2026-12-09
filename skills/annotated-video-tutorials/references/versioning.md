# Versioning, manifest and update runs

## manifest.json

`OUTPUT_DIR/manifest.json` is the index. Paths inside are relative to
`OUTPUT_DIR`. Start from `assets/templates/manifest.json`.

```json
{
  "schemaVersion": 1,
  "updatedAt": "2026-12-09",
  "parameters": {
    "languages": ["en", "id"], "sound": "off", "ttsProvider": null, "ttsVoice": {},
    "viewports": ["desktop", "mobile"], "scope": "all", "keepOldVersions": "no"
  },
  "flows": [
    {
      "number": 3, "slug": "add-user", "title": "Add User",
      "status": "active", "blockedReason": null, "mobile": true,
      "version": "1.0.0",
      "roles": ["admin"],
      "routes": ["/settings/users", "/settings/users/new"],
      "sources": ["src/app/settings/users/**", "src/server/users.ts"],
      "fingerprint": { "commit": "9f1c2ab…", "contentHash": "e3b0…", "files": 14 },
      "media": [
        {
          "lang": "en", "viewport": "desktop",
          "script": "scripts/03-add-user.en.json", "scriptHash": "…",
          "video": "videos/en/03-add-user.mp4", "sha256": "…", "duration": 62.4,
          "recordedAt": "2026-12-09", "sound": "off", "tts": null,
          "silentVideo": null, "silentSha256": null,
          "captions": "captions/en/03-add-user.vtt", "guide": "guides/en/03-add-user.md",
          "timings": ".work/timings/en/03-add-user.json",
          "stepScreenshots": "screenshots/steps/en/03-add-user", "version": "1.0.0"
        }
      ],
      "changelog": [ { "date": "2026-12-09", "version": "1.0.0", "level": "major", "change": "First recording", "rerecorded": "all takes" } ]
    }
  ]
}
```

- `status`: `active`, `blocked` (with `blockedReason`), `retired`.
- `mobile: false` on a flow that has no mobile take although `VIEWPORTS`
  includes mobile (e.g. an admin-only desktop UI); say why in its flow file.
- `manifest_tool.py record` writes the `media` entry from the files on disk;
  `refresh-fingerprint` stores the fingerprint after a flow is recorded.
- Flow numbers are permanent; a retired number is never reused.

## Version levels

| Level | When |
|---|---|
| MAJOR | steps added, removed or reordered, or the flow's routes changed |
| MINOR | same steps, but UI, copy or data changed enough to need a new take |
| PATCH | guide, caption or narration fix with no new take |

First recording is `1.0.0`. Every bump:
`manifest_tool.py bump --out-dir $OUT --flow NN-slug --level <l> --change "<what changed in the app>" --rerecorded "<what was re-recorded>"`
which adds a dated entry to the manifest, `CHANGELOG.md` and the flow's own
`## Changelog` section.

## Update run (a manifest exists)

Never start from zero. Full procedure, the TIMESTAMPZ history layout and how
impact is decided: `references/history-and-updates.md`. In short:

1. `history.py start` opens a run `history/<TIMESTAMPZ>--<sha>/`.
2. `impact.py` reads the git commits since `manifest.json` `lastRun`, follows
   imports from every changed file, and classifies each flow and route:
   `changed-global` (a navbar, sidebar, layout, theme or other global
   component changed: refresh every flow and route that shows it),
   `changed-shared`, `changed-direct`, `verify` (recapture, compare, re-record
   only on a real difference), `unchanged`, `missing-sources` (retire
   candidate). `manifest_tool.py diff` still reports edited scripts and hash
   mismatches.
3. The update plan (impact in plain words, refreshed vs kept, version bumps)
   goes through the Stage 2 gate.
4. Touch only refreshed and new flows. `history.py stash` every file before
   writing its new version; files of unchanged flows keep their hashes (run
   `manifest_tool.py diff` again at the end and print it).
5. `history.py compare` (before | after images), `manifest_tool.py bump` per
   refreshed flow naming the commits and the run id, `history.py close`
   (`--prune-media` when `KEEP_OLD_VERSIONS=no`). Retired flows are marked in
   the manifest and README, never silently removed.
6. Required skills, both review rounds and GOAL CHECK apply unchanged, limited
   to the touched flows. The final report lists the run id, unchanged,
   changed, new and retired flows with old → new versions, and links
   `history/<run>/COMPARE.md`.

## Manifest fields for impact

```json
"lastRun": { "commit": "9450e41…", "at": "2026-12-09T14:30:12Z", "run": "20261209T143012Z--9450e41" },
"global": { "sources": ["src/components/layout/**", "src/components/Navbar.tsx", "src/app/globals.css"] },
"routes": [ { "app": "app", "path": "/settings/users", "sources": ["src/app/settings/users/**"],
              "usesGlobal": true, "screenshots": ["screenshots/routes/app/_settings_users--filled--desktop.png"] } ]
```

Per flow, `"usesGlobal": false` marks a flow whose screens do not show the
global shell (full-screen sign-in, print view), so a navbar change does not
re-record it. Write `global` and `routes` in Stage 1 of the first run.
