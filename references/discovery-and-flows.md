# Stage 1: discovery, flows, plan, coverage and step scripts

## Contents
0. The plan document (PLAN.md)
1. Discover routes, roles and states
2. Group into flows
3. Flow definition files
4. COVERAGE.md
5. Step scripts: format
6. Step scripts: writing the cards
7. Selectors that survive
8. Localisation

## 0. The plan document (PLAN.md)

Everything this file describes ends up in `OUTPUT_DIR/PLAN.md`
(template: `assets/templates/PLAN.md`), which the human approves in Stage 2
before any screenshot round or recording. Write it for a person who has not
read the code: what will be recorded, how many videos, how long, as which
role, with which data, and what you decided on their behalf.

- **Counts first.** Flows, videos (flows × languages × viewports), total
  estimated length from `validate_scripts.py`. The human budgets time from
  these numbers.
- **Every flow step by step**, with each card's title and explanation as it
  will appear. Reviewing words here is far cheaper than after recording.
- **No open questions.** Every unknown gets a decision, a reason and the
  phrase that changes it, in "Decisions I made". Examples: which roles get
  their own videos, whether mobile is included, which states get a separate
  flow, which voice, what data to seed, which dev surface is hidden how.
- **Production only:** "Production writes and cleanup": every record each
  flow creates, edits or deletes, its fictional data and its cleanup.
- **Revisions:** each new version lists what changed and which feedback it
  answers in "Changes since the last version", and is re-checked as a whole by
  a fresh reviewer subagent before it goes back to the human. Flow
  definitions, scripts and COVERAGE.md are updated to match the plan before
  asking again.

Use parallel discovery subagents per front end or package
(`parallel-work.md`); you merge their lists into the plan.

## 1. Discover routes, roles and states

Read before guessing: README, `CLAUDE.md`/`AGENTS.md`, package scripts,
`.env.example`, the router or routes folder, middleware/guards, auth config,
seed scripts, fixtures, i18n folders.

Where routes usually live (check, do not assume):

| Stack | Look at |
|---|---|
| Next.js | `app/**/page.*`, `layout.*`, `error.*`, `not-found.*`, `pages/**`, `middleware.*` |
| Remix / React Router | `app/routes/**`, `routes.ts`, `createBrowserRouter(` |
| SvelteKit | `src/routes/**/+page.svelte`, `+layout`, `+error`, hooks |
| Nuxt / Vue Router | `pages/**`, `router/index.*` |
| Angular | `*.routes.ts`, `RouterModule.forRoot` |
| TanStack Router | `routes/**`, `routeTree.gen.ts` |
| Rails / Laravel / Django | `config/routes.rb`, `routes/web.php`, `urls.py` plus templates |
| Several front ends | every package with its own router (monorepo `apps/*`) |

Produce three lists, printed into the transcript and saved in
`OUTPUT_DIR/.work/discovery.md`:

- **Routes**: every route of every front end, including layouts, error,
  not-found and permission-denied routes, with params by name.
- **Roles**: every role, what it can do, and how to sign in as it locally
  (seed user, dev sign-in panel, magic link printed to the console, OTP in a
  local mail catcher). Prefer the app's real sign-in UI; a hidden dev sign-in
  is fine to use off camera.
- **States per route**: from this set, plus any workflow status the app
  defines (`draft`, `submitted`, `approved`, `rejected`, ...):
  `empty`, `loading`, `filled`, `validation-error`, `server-error`, `success`,
  `forbidden`, `not-found`, `dark` (only where a dark mode exists).

## 2. Group into flows

- A flow is what one user in one role does to reach one goal, named by that
  goal: "Add User", "Reset Password", "Approve Leave Request". One flow is one
  video, start to finish.
- Together the flows cover 100% of features and states for every role. A
  state that cannot be reached inside a natural flow gets its own short flow
  ("See what happens when the server is down" via a local fault you can
  trigger honestly, e.g. stopping a local service) or a written reason in its
  COVERAGE row.
- Include the forbidden state: a flow where a lower role meets a page it may
  not use shows the permission check working.
- Order: sign-up / sign-in flows first, then flows that create data, then
  flows that consume it, then admin and error flows.
- Number flows `01`, `02`, ... in that order. Numbers are permanent: a retired
  number is never reused, new flows get the next free number.
- Slug: lowercase, hyphens: `03-add-user`. Mobile take: `03-add-user-mobile`.

## 3. Flow definition files

`flows/NN-slug.md` from `assets/templates/flow.md`: title, goal, role,
preconditions and required data, routes passed through, numbered UX steps
(user action → system response), states and branches covered, error
handling, source files or globs implementing it, version, changelog.

The source globs matter: `manifest_tool.py` fingerprints them to decide in a
later run whether the flow changed. List the route files, components, API
handlers and server actions the flow touches, not the whole `src/`.

## 4. COVERAGE.md

From `assets/templates/COVERAGE.md`. One row per route × state × viewport
that exists. Columns (keep these exact names; `verify_outputs.py` reads them):

`App | Route | State | Role | Flow | Video | Timestamp | Route screenshot | Reason`

- `Flow` links `flows/NN-slug.md`; `Video` links the video where the state
  appears; `Timestamp` is `mm:ss` (filled in Stage 6 from timings);
  `Route screenshot` links the Stage 6 route PNG.
- `Reason` is only for rows that genuinely cannot have a video or screenshot,
  in a full sentence ("`/admin/billing` `server-error`: the payment provider
  sandbox cannot be made to fail locally without changing auth code").
- Before recording, every row must have a flow and a planned screenshot path,
  or a reason.

## 5. Step scripts: format

One file per flow × language × viewport: `scripts/NN-slug.<lang>.json` (and
`scripts/NN-slug-mobile.<lang>.json` for the mobile take). Example:
`assets/templates/step-script.example.json`.

```jsonc
{
  "flow": "03-add-user",            // = file stem; ends with -mobile for mobile takes
  "lang": "en",
  "viewport": "desktop",            // or "mobile"
  "version": "1.0.0",
  "role": "Workspace admin",
  "startUrl": "/settings/users",    // relative to --base-url
  "labels": {                       // shown on cards; required for non-English
    "step": "Step {n} of {total}", "audience": "For:", "prepare": "You need:", "next": "Next:"
  },
  "guideLabels": {},                // guide headings, only for languages other than en/id
  "opening": { "title": "Add a user to your workspace", "audience": "Workspace admins",
               "prepare": "The new colleague's name, work email and role" },
  "steps": [
    { "id": "open-form", "target": "[data-testid=add-user]",
      "title": "Open the new user form",
      "explanation": "Click Add user. The form opens on the right so the list stays visible.",
      "action": { "type": "click" },
      "waitFor": { "selector": "[role=dialog]", "state": "visible" } },
    { "id": "submit-empty", "target": "button[type=submit]",
      "title": "Try saving an empty form", "explanation": "...",
      "action": { "type": "click" }, "waitFor": { "text": "Email is required" } },
    { "id": "email-required", "target": "#email-error",
      "title": "Email is required", "explanation": "...", "action": { "type": "none" } }
  ],
  "closing": { "title": "Done", "summary": "Dewi Lestari can now sign in as an Editor.",
               "next": "She receives an invitation email valid for 7 days." },
  "states": ["Validation error when the email is missing", "Success message after saving"],
  "onError": ["If the email is already used, open the existing user instead."],
  "routes": [ { "path": "/settings/users", "screenshot": "screenshots/routes/app/_settings_users--filled--desktop.png" } ],
  "prerequisites": ["Signed in as a workspace admin"]
}
```

Step fields:

| Field | Meaning |
|---|---|
| `id` | lowercase-hyphenated, unique; used in the step screenshot name `SS-<id>.png` |
| `target` | CSS selector of the ONE element the step is about |
| `title`, `explanation` | card text; ≤ 40 and ≤ 160 chars; 1-2 sentences |
| `action` | `none`, `click`, `dblclick`, `hover`, `type` (`text`, `clear?`, `delay?`), `keyboard` (`text`), `press` (`key`), `select` (`value`), `check`, `uncheck`, `upload` (`files`), `download` (`path`), `drag` (`to`), `navigate` (`url`), `scroll` (`direction`, `px`), `eval` (`code`, last resort) |
| `action.target` | when the action hits a different element than the spotlight (rare) |
| `waitFor` | `{selector, state}`, `{text}`, `{url}`, `{fn}`, `{load}`: the result to wait for |
| `avoid` | selectors the card must not cover (the result that appears after the action) |
| `placement` | force `top`/`bottom`/`left`/`right` when auto is wrong |
| `centered` | `true` for a numbered moment outside the page (OS file picker, passkey prompt, download opening): centred card, no spotlight |
| `navigates` | `true` when the action causes a full page load |
| `resultHoldMs` | override the ~1.5 s result hold |
| `expectErrors` | `true` only when the flow deliberately shows an error the app logs (server-error flow) |
| `narration` | optional spoken phrasing; default is title + explanation |
| `audio`, `audioDuration` | written by `narration.py prep` |

Results are steps: after a submit, the next step's `target` is the message,
badge or new row, with `action: none`.

## 6. Step scripts: writing the cards

The viewer has never seen the app and may have the sound off. Each card must
let them do the step themselves.

- Title says what the step does, as an action or a result: "Choose the
  user's role", "Email is required". Not "Step 3", not "Role".
- Explanation says what to do and why, addressed to the viewer: "Pick Editor.
  Editors can change content but not billing." Quote UI labels exactly as
  they appear on screen.
- One idea per card. If you need a third sentence, split the step.
- Concrete, domain-real values, never filler. No "simply", "just", "easily",
  no emoji, no exclamation marks.
- Opening card: what this tutorial achieves, who it is for, what to have
  ready. Closing card: "Done" in the language, what was achieved, what
  happens next (an email arrives, the request goes to a manager, ...).
- Typed data is realistic for the domain and locale (an Indonesian clinic:
  "Siti Rahmawati", "+62 812-3456-7890", NIK-shaped IDs; a US SaaS: "Maya
  Chen", "maya.chen@northwind-labs.com"). Use reserved example domains or
  clearly fictional companies for email so nothing reaches a real inbox.
- Run `python3 $AVT/scripts/validate_scripts.py OUTPUT_DIR/scripts/*.json`
  and fix every FAIL before recording.

## 7. Selectors that survive

Targets are CSS selectors evaluated in the page (agent-browser `@e` refs
change between runs and are rejected). Prefer, in order:
`[data-testid=...]` → `#id` → `[aria-label="..."]`, `[name=...]`,
`button[type=submit]` → a short structural selector scoped by a stable parent.
If the element has no stable hook, adding a `data-testid` to the app is an
allowed minimal change (list it in the final report). Check each selector
matches exactly one visible element during the rehearsal:
`agent-browser eval "document.querySelectorAll('<sel>').length"`.

## 8. Localisation

- One script per language. Titles, explanations, opening, closing, `labels`
  and (for languages other than en/id) `guideLabels` are all in that language.
- If the app supports the locale, switch the UI to it for the take (locale
  route, cookie, `Accept-Language` via `agent-browser set headers`, or the
  app's language switch) and quote the localised labels. If not, keep the
  app's language and quote its labels exactly.
- Counter format follows the language: `"Langkah {n} dari {total}"`.
