# Targets: localhost or production

`TARGET` is asked in Stage 1. It decides where the tutorials are recorded and
what you may change. Write the choice and everything below that applies into
`PLAN.md` so the human approves it explicitly.

## TARGET=localhost

The app runs on this machine from the project's own code. You may seed, edit
and delete local data freely, and bug fixes show up in the videos immediately.

### Every dev app must be running

A flow often crosses more than one app: a web front end calling an API, an
auth server, an admin panel, a worker that sends the email whose link the
flow opens. If one of them is down, the take fails halfway or, worse, records
an error state as if it were normal.

1. Find every app: workspace packages (`package.json` workspaces,
   `pnpm-workspace.yaml`, `turbo.json`, `nx.json`), `Procfile`/`Procfile.dev`,
   `docker-compose*.yml`, `Makefile`, the README's "run locally" section,
   `.env.example` URLs (`API_URL`, `AUTH_URL`, `NEXT_PUBLIC_*`), and the
   front end's network calls during the first rehearsal.
2. Include the supporting services a flow needs: database, cache, queue
   worker, local mail catcher (Mailpit, MailHog, Inbucket) for OTP and magic
   links, object storage emulator for uploads, payment provider test mode.
3. Start each one the way the project documents (Sawit's Run panel or
   terminals when the human's setup uses Sawit; otherwise visible terminals,
   never a hidden background shell the human cannot see or stop). Databases:
   use the project's documented setup.
4. Prove it:
   ```bash
   python3 $AVT/scripts/check_apps.py --target localhost \
     --app web=http://localhost:3000 --app admin=http://localhost:3001 \
     --app api=http://localhost:4000/health --app mail=http://localhost:8025
   python3 $AVT/scripts/check_apps.py --target localhost --scan   # anything listening you forgot?
   ```
   Every app must PASS (port listening and HTTP < 500). Paste the table into
   the transcript and into `PLAN.md` ("Apps and ports").
5. Run it again before every recording session and after every bug fix that
   restarts a server.

A port already taken by something else is not "up": check that the process on
it is this project's app (`--scan` shows the process name). Never stop a
process you did not start without asking.

## TARGET=production

The videos show the real, deployed site. Users see exactly what they will
use, but nothing you fix locally appears until it is deployed, and every write
touches a live system.

### What to ask (the Stage 1 follow-up)

- The production URL of each app the flows use (HTTPS).
- One dedicated tutorial account per role, created by the human for this
  purpose (for example a demo workspace or tenant). Never use a real
  customer's or employee's account. The human signs in or provides the
  credentials through the environment; never ask them to paste a password into
  the chat and never write one to a file.
- Whether a demo workspace or sandbox mode exists that keeps tutorial data
  away from real users.

### What you may do

- Read anything the tutorial accounts can see.
- Create, edit or delete only the records the approved `PLAN.md` lists, per
  flow, under "Production writes": what is created, with which fictional data,
  and how it is removed afterwards (through the UI as the same account, or
  left in the demo workspace if the human says so).
- After every take, run the cleanup and log it in the flow's row of
  `PLAN.md`'s cleanup log. Anything that could not be removed is reported.

### What you never do on production

- Touch real users' data, or act as a real user.
- Send real email, SMS or push notifications to anyone other than the human's
  own test inbox; trigger real payments, payouts, refunds or orders; call
  destructive admin actions (bulk delete, data export of real users, role
  changes of real people).
- Seed data through the database or internal APIs. Seeding happens only
  through the UI as a tutorial account, and only what the plan lists.
- Load the site: one browser session against production at a time, no
  `break-ui` stress data, no rapid retries. `fix-layout-shift` and
  `interrupt-ui` checks read the live pages but their fixes go into local code.
- Inject anything except the recording-only overlay through agent-browser.

### Bugs found on production

Fix them in the local code as usual (Stage 3), verified locally with the
project's tests. The production video can only show the fix after the human
deploys it, so the flow is marked `blocked: awaiting deploy` with the BUGS.md
IDs. Tell the human which fixes are waiting; when they say it is deployed,
re-check the live site and continue with that flow. A flow is never recorded
on production while its known bug is still live.

### Clean screen on production

Production has no dev toolbars, but it may have chat widgets, cookie banners,
announcement bars, A/B test popups and analytics consent prompts. Close them
the way a user would before the take, or with the overlay's `hide` list as a
last resort (recording only, never in the app). There is no recording-mode
flag on production.

### GOAL CHECK line 7 on production

Scan the local production build output as usual, and also save the live HTML
of the start page of every app and scan it:

```bash
mkdir -p OUTPUT_DIR/.work/live
curl -sS https://app.example.com/ -o OUTPUT_DIR/.work/live/app.html
bash $AVT/scripts/check_prod_build.sh <build dir> OUTPUT_DIR/.work/live
```
