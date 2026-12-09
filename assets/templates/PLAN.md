# Tutorial plan: <App name>

- **Plan version:** v1 (<YYYY-MM-DD>)
- **Status:** waiting for approval
- **Run type:** first run | update run (manifest from <date>)

## At a glance

| | |
|---|---|
| Target | localhost / production (<URLs>) |
| Languages | en, id |
| Sound | off / on (<provider>, voices: en <voice>, id <voice>) |
| Viewports | desktop 1920x1080 / mobile 390x844 |
| Flows | <N> |
| Videos | <N flows> × <L languages> × <V viewports> = **<total>** |
| Estimated length | about <mm:ss> per video, <h:mm> in total |
| Output folder | tutorials/ |

## Apps and ports

<!-- localhost: paste the check_apps.py table. production: the live URLs. -->

| App | URL | Port | Started with | Status |
|---|---|---|---|---|
| web | http://localhost:3000 | 3000 | `pnpm dev --filter web` | PASS |

## Design system

- Source: DESIGN.md (existing | created with /impeccable init on <date>)
- Font: <family> · Accent: <hex> · Surface: <hex> · Radius: <px>
- Tour overlay uses these tokens (`.work/tour-config.json`).

## Roles

| Role | How it signs in (local or tutorial account) | Flows |
|---|---|---|
| admin | seeded user admin@<domain> via the login form | 01, 03, 07 |

## Routes and states

| App | Route | States | Covered by flow |
|---|---|---|---|
| app | /settings/users | empty, filled, validation-error, success, forbidden | 03 |

## Flows

| # | Flow | Role | Routes | Steps | States shown | Est. length |
|---|---|---|---|---|---|---|
| 01 | Register a new patient | receptionist | /patients/new → /patients | 7 | validation-error, success | 1:12 |

### 01 · Register a new patient

Goal: <what the user achieves>. Prepare: <what the viewer needs>.

1. **<Card title>** — <explanation as it will appear on the card>
2. ...

<!-- one section per flow, every step as it will appear on screen -->

## Data to seed

| What | Where | How | Why |
|---|---|---|---|
| 12 patients with realistic Indonesian names, NIK and phone formats | local DB | `pnpm db:seed` + fixture file | patient list is empty |
| Clinic departments (8 options) | department dropdown | seed script | dropdown has no options |

## Production writes and cleanup

<!-- TARGET=production only. Delete this section for localhost. -->

| Flow | Account | Creates / edits / deletes | Fictional data | Cleanup |
|---|---|---|---|---|
| 01 | tutorial-receptionist | creates 1 patient | "Sari Wulandari", 0812-xxxx | deleted via UI after the take |

## Design review plan

- Round 1: forms and data, impeccable AI-slop check, break-ui (localhost only),
  fix-layout-shift, interrupt-ui, motion chain (you pick which animation
  opportunities to build), states and cards.
- Round 2: re-screenshots, wording review per language, final scripts, sound.

## Risks

- <e.g. flow 09 needs an email link: uses the local mail catcher on :8025>

## Decisions I made

<!-- Every open question answered with a default and a reason. The human
     approves the plan or names what to change; nothing is left open. -->

| # | Decision | Why | Change it by saying |
|---|---|---|---|
| 1 | Desktop only, no mobile videos | the admin panel is desktop-only | "add mobile" |

## Changes since the last version

<!-- v2+: what changed from the previous version and which feedback it answers. -->

## Production cleanup log

<!-- Filled during Stage 5 on production. -->
