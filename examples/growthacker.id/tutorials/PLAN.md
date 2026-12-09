# Tutorial plan: Growthacker (growthacker.id)

- **Plan version:** v1 (2026-12-09)
- **Status:** approved (the requester asked to run without questions; decisions below)
- **Run type:** first run, README preview scope

## At a glance

| | |
|---|---|
| Target | production · https://growthacker.id |
| Languages | en (the site is in English) |
| Sound | off |
| Viewports | desktop 1920x1080, mobile 390x844 |
| Flows | 2 |
| Videos | 01 × desktop + mobile, 02 × desktop = **3** |
| Estimated length | about 1:30 per video |
| Output folder | tutorials/ |

## Apps and ports

| App | URL | Port | Started with | Status |
|---|---|---|---|---|
| web | https://growthacker.id | 443 | live site, nothing started | PASS (HTTP 200, 539 ms) |

## Design system

- Source: the live site (no source code in this run, so no DESIGN.md was written).
- Font: Geist (read from the page, used by the cards) · Accent: oklch(0.55 0.18 259) ≈ #2b63d6 · Page: dark, oklch(0.165 0.01 262) · Radius: 10 px.
- Cards: light surface #f4f3ef on the dark page, matching the site's own popovers.

## Roles

| Role | How it signs in | Flows |
|---|---|---|
| Visitor | no sign-in (public site) | 01, 02 |

## Routes and states

| Route | States | Covered by |
|---|---|---|
| / (home, `#pricing-calculator`) | filled (default values), recalculated, IDR | 01 |
| / (home, `#comparison`) | collapsed, info popover open, all expanded | 02 |
| /about, /faqs, /contact, /developers, /legal | filled | not in this preview (scope) |

## Flows

| # | Flow | Role | Steps | States shown | Est. length |
|---|---|---|---|---|---|
| 01 | Estimate your subscription revenue | Visitor | 6 | currency switch, recalculation, lifetime value, projection | 1:30 |
| 02 | Compare Growthacker with the alternatives | Visitor | 6 | popover, expanded table | 1:26 |

Step by step: see `flows/01-estimate-subscription-revenue.md`, `flows/02-compare-growthacker.md` and the step scripts in `scripts/`.

## Production writes and cleanup

None. Both flows only read the page and use the client-side calculator (verified: no network requests while typing). No forms are submitted, no discovery call is booked, nothing needs cleanup.

## Design review plan

Round 1: rehearsal screenshots of every step, review sheet, `impeccable detect` desktop and mobile, overlay audit. Round 2: re-screenshots after the overlay fix, wording check, `validate_scripts.py --strict`. `break-ui` is skipped (never on production); site findings cannot be fixed (no source) and are reported in BUGS.md.

## Decisions I made

| # | Decision | Why | Change it by saying |
|---|---|---|---|
| 1 | TARGET=production, read-only flows only | it is a live public site and no source code is available | "record on localhost from the repo" |
| 2 | Two flows, not every route | the request is a README preview | "cover every page" |
| 3 | English, sound off | the site is in English; no TTS key needed for a preview | "add id" / "sound on with gemini" |
| 4 | Calculator in IDR with Rp 150.000 × 24 months × 25 clients | realistic numbers for an Indonesian subscription business | "use USD" |
| 5 | Mobile take for flow 01 only | the calculator is the most interactive screen on a phone | "add mobile for 02" |
| 6 | Approval gate auto-approved | the requester asked not to be asked | — |

## Changes since the last version

v1, none.
