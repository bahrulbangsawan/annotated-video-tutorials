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

1. Rescan routes and sources (Stage 1 discovery again; the update plan still goes through the Stage 2 approval gate). Then
   `python3 $AVT/scripts/manifest_tool.py diff --out-dir $OUT` and add
   anything named in `SCOPE`.
2. Classify every flow and print the table:
   - **unchanged**: fingerprint equal, not in SCOPE.
   - **changed**: fingerprint differs or in SCOPE. Decide MAJOR/MINOR/PATCH
     by comparing the flow's steps and routes with the app now.
   - **new**: a new route or feature → a new flow (next free number) or new
     steps in an existing flow (MAJOR).
   - **retired**: the feature is gone (`missing-sources` in diff and confirmed
     in the app) → status `retired`, kept in manifest and README.
3. Touch only changed and new flows: flow definition, script, take, step
   screenshots, captions, audio, guide, affected route screenshots. Files of
   unchanged flows must keep their hashes: run `manifest_tool.py diff` again
   at the end and print it; unchanged flows show no hash mismatch.
4. Replaced media: delete it, or when `KEEP_OLD_VERSIONS=yes` move it to
   `archive/NN-slug/vX.Y.Z/` (old version) before writing the new files.
   Retired flows are marked in manifest and README, never silently removed.
5. Update `COVERAGE.md`, `README.md`, `manifest.json`, `CHANGELOG.md`.
6. Required skills, both bug gates and GOAL CHECK apply unchanged, limited to
   the touched flows. The final report lists unchanged, changed, new and
   retired flows with old → new versions.
