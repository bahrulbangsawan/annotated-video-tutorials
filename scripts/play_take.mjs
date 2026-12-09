#!/usr/bin/env node
/**
 * Play one step script (scripts/NN-slug.<lang>.json) through agent-browser,
 * with the tour overlay drawn live in the page.
 *
 * Modes
 *   rehearse  run the flow without recording (bug gates, Method B screenshots)
 *   record    one continuous take to --video, pointer visible, 30 fps
 *
 * Usage
 *   node play_take.mjs --script tutorials/scripts/03-add-user.en.json \
 *     --base-url http://localhost:3000 --mode record \
 *     --video tutorials/videos/en/03-add-user.mp4 \
 *     --timings tutorials/.work/timings/en/03-add-user.json \
 *     [--shots tutorials/screenshots/steps/en/03-add-user] \
 *     [--theme tutorials/.work/tour-theme.json] [--viewport desktop|mobile] \
 *     [--session tut] [--record-param record=1] [--type-delay 70] \
 *     [--contact-sheet --contact-dir tutorials/.work/contact/en] [--no-open] [--dry-run]
 *
 * Exit codes: 0 = take accepted by the automatic checks, 2 = take failed
 * (discard it and record the whole flow again after fixing the cause),
 * 1 = usage error. The automatic checks do NOT replace the contact-sheet
 * review by eye.
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const TOUR_JS = path.join(HERE, '..', 'assets', 'tour', 'tour.js');

// ---------- args ----------
const args = {};
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (!a.startsWith('--')) continue;
  const key = a.slice(2);
  const next = argv[i + 1];
  if (next === undefined || next.startsWith('--')) args[key] = true;
  else {
    args[key] = next;
    i++;
  }
}
if (!args.script || !args['base-url']) {
  console.error('usage: play_take.mjs --script <file> --base-url <url> [--mode rehearse|record] ...');
  process.exit(1);
}
const MODE = args.mode || 'rehearse';
const SESSION = args.session || 'tutorials';
const TYPE_DELAY = Number(args['type-delay'] || 70);
const script = JSON.parse(fs.readFileSync(args.script, 'utf8'));
const VIEWPORT = args.viewport || script.viewport || 'desktop';
const SIZES = { desktop: [1920, 1080], mobile: [390, 844] };
if (!SIZES[VIEWPORT]) throw new Error(`unknown viewport ${VIEWPORT}`);
if (MODE === 'record' && !args.video) {
  console.error('--mode record needs --video');
  process.exit(1);
}

// ---------- agent-browser ----------
function ab(cmdArgs, { json = false, allowFail = false } = {}) {
  const full = ['--session', SESSION, ...(json ? ['--json'] : []), ...cmdArgs];
  if (args['dry-run']) {
    console.log('[dry-run] agent-browser', full.join(' '));
    return json ? { success: true, data: { result: { ok: true } } } : '';
  }
  try {
    const out = execFileSync('agent-browser', full, { encoding: 'utf8', stdio: ['pipe', 'pipe', 'pipe'], maxBuffer: 64 * 1024 * 1024 });
    return json ? JSON.parse(out) : out;
  } catch (e) {
    if (allowFail) return null;
    const msg = (e.stderr || e.stdout || e.message || '').toString().trim();
    throw new TakeError(`agent-browser ${cmdArgs.slice(0, 2).join(' ')} failed: ${msg}`);
  }
}
class TakeError extends Error {}

// Evaluate JS in the page and return its (awaited) value.
function evalJs(code) {
  const b64 = Buffer.from(`(async () => { ${code} })()`).toString('base64');
  const res = ab(['eval', '-b', b64], { json: true });
  if (!res || res.success === false) throw new TakeError(`eval failed: ${JSON.stringify(res)}`);
  const d = res.data ?? res;
  return d.result !== undefined ? d.result : d;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const wait = (ms) => (args['dry-run'] ? Promise.resolve() : sleep(ms));

// ---------- tour helper ----------
const tourSource = fs.readFileSync(TOUR_JS, 'utf8');
// --theme points at the one shared tour config for every video:
// { "theme": {...app tokens...}, "motion": {...}, "hide": ["<dev-surface selector>", ...] }
const cfg = args.theme ? JSON.parse(fs.readFileSync(args.theme, 'utf8')) : {};
const tourConfig = {
  theme: cfg.theme || {},
  ...(cfg.motion ? { motion: cfg.motion } : {}),
  hide: cfg.hide || [],
  mobile: VIEWPORT === 'mobile',
};

function ensureTour() {
  const has = evalJs('return !!(window.__tour && window.__tour.__installed);');
  if (has === true) return;
  ab(['eval', '-b', Buffer.from(tourSource).toString('base64')], { json: true });
  evalJs(`sessionStorage.setItem('__tour_config', ${JSON.stringify(JSON.stringify(tourConfig))}); return window.__tour.configure(${JSON.stringify(tourConfig)});`);
}

// ---------- timing rules (annotation spec) ----------
function cardChars(c) {
  return [c.title, c.explanation, c.audience, c.prepare, c.summary, c.next].filter(Boolean).join(' ').length;
}
function holdMs(c) {
  const reading = 2500 + (cardChars(c) / 15) * 1000;
  const narration = c.audioDuration ? c.audioDuration * 1000 + 500 : 0;
  return Math.ceil(Math.max(reading, narration, c.minHoldMs || 0));
}

function fill(template, vars) {
  return template.replace(/\{(\w+)\}/g, (_, k) => (vars[k] !== undefined ? vars[k] : `{${k}}`));
}

function url(u) {
  const full = new URL(u, args['base-url']);
  if (args['record-param']) {
    const [k, v = '1'] = String(args['record-param']).split('=');
    full.searchParams.set(k, v);
  }
  return full.toString();
}

async function settle() {
  ab(['wait', '--load', 'networkidle'], { allowFail: true });
  evalJs('await document.fonts.ready; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return document.fonts.status;');
  await wait(400);
}

// ---------- pointer ----------
// agent-browser's --cursor overlay only draws the pointer for real mouse
// movement, so every pointer action glides there first and presses in place.
// That keeps the pointer visible and moving like a person would move it.
let pointer = null;

function centerOf(sel) {
  const b = evalJs(`const el = document.querySelector(${JSON.stringify(sel)}); if (!el) return null; const r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height };`);
  if (!b) throw new TakeError(`target not found: ${sel}`);
  return b;
}

function glideTo(x, y) {
  const [vw, vh] = SIZES[VIEWPORT];
  const from = pointer || { x: vw / 2, y: vh * 0.62 };
  const dist = Math.hypot(x - from.x, y - from.y);
  const n = Math.max(8, Math.min(28, Math.round(dist / 45)));
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const cmds = [];
  for (let i = 1; i <= n; i++) {
    const e = ease(i / n);
    cmds.push(`mouse move ${Math.round(from.x + (x - from.x) * e)} ${Math.round(from.y + (y - from.y) * e)}`, 'wait 16');
  }
  ab(['batch', '--bail', ...cmds]);
  pointer = { x, y };
}

function glideToTarget(sel) {
  const b = centerOf(sel);
  glideTo(b.x, b.y);
  return b;
}

function pressHere(count = 1) {
  const cmds = [];
  for (let i = 0; i < count; i++) cmds.push('mouse down', 'wait 70', 'mouse up', 'wait 60');
  ab(['batch', '--bail', ...cmds]);
}

// ---------- actions ----------
async function perform(step) {
  const a = step.action || { type: 'none' };
  const sel = a.target || step.target;
  switch (a.type) {
    case 'none':
      break;
    case 'click':
      glideToTarget(sel);
      await wait(120);
      pressHere(1);
      break;
    case 'dblclick':
      glideToTarget(sel);
      await wait(120);
      pressHere(2);
      break;
    case 'hover':
      glideToTarget(sel);
      break;
    case 'type':
      // Point at the field, click into it, then type character by character
      // at human pace; --clear only when asked.
      glideToTarget(sel);
      await wait(120);
      pressHere(1);
      ab(['type', sel, ...(a.clear ? ['--clear'] : []), '--delay', String(a.delay || TYPE_DELAY), '--', a.text]);
      break;
    case 'keyboard':
      ab(['keyboard', 'type', a.text]);
      break;
    case 'press':
      ab(['press', a.key]);
      break;
    case 'select':
      glideToTarget(sel);
      await wait(150);
      ab(['select', sel, ...[].concat(a.value)]);
      break;
    case 'check':
      glideToTarget(sel);
      await wait(120);
      ab(['check', sel]);
      break;
    case 'uncheck':
      glideToTarget(sel);
      await wait(120);
      ab(['uncheck', sel]);
      break;
    case 'upload':
      glideToTarget(sel);
      ab(['upload', sel, ...[].concat(a.files).map((f) => path.resolve(f))]);
      break;
    case 'download':
      glideToTarget(sel);
      await wait(120);
      ab(['download', sel, path.resolve(a.path)]);
      break;
    case 'drag': {
      glideToTarget(sel);
      ab(['mouse', 'down']);
      const to = centerOf(a.to);
      glideTo(to.x, to.y);
      ab(['mouse', 'up']);
      break;
    }
    case 'navigate':
      ab(['open', url(a.url)]);
      pointer = null;
      break;
    case 'scroll':
      ab(['scroll', a.direction || 'down', String(a.px || 400)]);
      break;
    case 'eval':
      evalJs(a.code);
      break;
    default:
      throw new TakeError(`unknown action type ${a.type} in step ${step.id}`);
  }
  // Wait for the result of the action before the result hold.
  const w = step.waitFor || a.waitFor;
  if (w) {
    if (w.selector) ab(['wait', w.selector, ...(w.state ? ['--state', w.state] : [])]);
    if (w.text) ab(['wait', '--text', w.text]);
    if (w.url) ab(['wait', '--url', w.url]);
    if (w.fn) ab(['wait', '--fn', w.fn]);
    if (w.load) ab(['wait', '--load', w.load], { allowFail: true });
  }
  if (a.type === 'navigate' || step.navigates) {
    await settle();
  }
}

// ---------- page health during the take ----------
function pageErrors() {
  const out = ab(['errors'], { json: true, allowFail: true });
  const list = out?.data?.errors || out?.data || [];
  return Array.isArray(list) ? list : [];
}

// ---------- main ----------
const timings = {
  flow: script.flow,
  lang: script.lang,
  viewport: VIEWPORT,
  mode: MODE,
  scriptFile: path.resolve(args.script),
  startedAt: new Date().toISOString(),
  t0: null,
  cards: [],
  warnings: [],
};
let recording = false;
let tStopGlobal = 0;

// The resting pointer must never sit on the card's text (common on mobile,
// where the card sits right above the field the pointer just used). If it
// does, glide it to the nearest free spot outside the card and the target.
function keepPointerOffCard(targetSel) {
  if (!pointer) return;
  const r = evalJs(`const c=document.getElementById('__tour-card'); const t=document.querySelector(${JSON.stringify(targetSel || 'body')});
    const a=c&&c.getBoundingClientRect(), b=t&&t.getBoundingClientRect();
    return { card: a && {l:a.left,t:a.top,r:a.right,b:a.bottom}, target: b && {l:b.left,t:b.top,r:b.right,b:b.bottom} };`);
  if (!r || !r.card) return;
  const pad = 14;
  const hit = (q, x, y) => q && x > q.l - pad && x < q.r + pad && y > q.t - pad && y < q.b + pad;
  if (!hit(r.card, pointer.x, pointer.y)) return;
  const [vw, vh] = SIZES[VIEWPORT];
  const tg = r.target || r.card;
  const cands = [
    [tg.r + 28, (tg.t + tg.b) / 2], [tg.r - 24, tg.b + 30], [(tg.l + tg.r) / 2, tg.b + 34],
    [r.card.r + 30, (r.card.t + r.card.b) / 2], [r.card.l - 30, (r.card.t + r.card.b) / 2],
    [(r.card.l + r.card.r) / 2, r.card.b + 34], [(r.card.l + r.card.r) / 2, r.card.t - 34],
  ].map(([x, y]) => [Math.round(Math.min(Math.max(x, 16), vw - 16)), Math.round(Math.min(Math.max(y, 16), vh - 16))]);
  const free = cands.find(([x, y]) => !hit(r.card, x, y) && !hit(r.target, x, y));
  if (free) glideTo(free[0], free[1]);
}

async function showCard(kind, card, n, total) {
  const t = Date.now();
  let res;
  if (kind === 'step' && !card.centered) {
    if (card.target) {
      const s = evalJs(`return await window.__tour.scrollTo(${JSON.stringify(card.target)});`);
      if (s && s.ok === false) throw new TakeError(`step ${n}: ${s.error}`);
      if (s && s.clipped) timings.warnings.push(`step ${n}: target still clipped after scroll`);
    }
    // On a result step the pointer must not sit on the result it explains.
    if (pointer && (!card.action || card.action.type === 'none')) {
      const b = centerOf(card.target);
      const inside = Math.abs(pointer.x - b.x) < b.w / 2 + 12 && Math.abs(pointer.y - b.y) < b.h / 2 + 12;
      if (inside) {
        const [vw, vh] = SIZES[VIEWPORT];
        const x = Math.min(b.x + b.w / 2 + 28, vw - 24); // just past the right edge
        const below = b.y + b.h / 2 + 36;
        const y = below < vh - 12 ? below : b.y - b.h / 2 - 36; // below, else above
        glideTo(Math.round(x), Math.round(y));
      }
    }
    const counter = fill(script.labels?.step || 'Step {n} of {total}', { n, total });
    const payload = { id: card.id, target: card.target, counter, title: card.title, body: card.explanation, avoid: card.avoid || [], placement: card.placement || 'auto' };
    res = evalJs(`return await window.__tour.step(${JSON.stringify(payload)});`);
    keepPointerOffCard(card.target);
  } else {
    const L = script.labels || {};
    let payload;
    if (kind === 'opening') {
      payload = {
        id: 'opening',
        eyebrow: card.eyebrow || '',
        title: card.title,
        body: card.explanation || '',
        lines: [
          card.audience && { label: L.audience || 'For:', text: card.audience },
          card.prepare && { label: L.prepare || 'You need:', text: card.prepare },
        ].filter(Boolean),
      };
    } else if (kind === 'closing') {
      payload = {
        id: 'closing',
        eyebrow: '',
        title: card.title,
        body: card.summary || card.explanation || '',
        lines: card.next ? [{ label: L.next || 'Next:', text: card.next }] : [],
      };
    } else {
      // A numbered step shown as a centred card: a moment outside the page.
      const counter = fill(L.step || 'Step {n} of {total}', { n, total });
      payload = { id: card.id, eyebrow: counter, title: card.title, body: card.explanation };
    }
    res = evalJs(`return await window.__tour.center(${JSON.stringify(payload)});`);
  }
  if (res && res.ok === false) {
    const why = res.error || (res.warnings || []).join(', ');
    throw new TakeError(`${kind} ${n ?? ''}: overlay check failed: ${why}`);
  }
  return t;
}

function shot(n, card) {
  if (!args.shots) return;
  fs.mkdirSync(args.shots, { recursive: true });
  const ss = String(n).padStart(2, '0');
  const slug = (card.slug || card.id || `step-${ss}`).toLowerCase().replace(/[^a-z0-9_-]+/g, '-');
  // Absolute: the agent-browser daemon resolves relative paths against its own cwd.
  const file = path.resolve(args.shots, `${ss}-${slug}.png`);
  ab(['screenshot', file]);
  return file;
}

async function run() {
  const [w, h] = SIZES[VIEWPORT];
  ab(['set', 'viewport', String(w), String(h)]);
  if (!args['no-open']) ab(['open', url(script.startUrl || '/')]);
  await settle();
  const dpr = evalJs('return [window.devicePixelRatio, window.innerWidth, window.innerHeight];');
  if (!args['dry-run'] && (dpr[0] !== 1 || dpr[1] !== w || dpr[2] !== h))
    throw new TakeError(`viewport is ${dpr[1]}x${dpr[2]} @${dpr[0]}x, need ${w}x${h} @1x (do not pass a scale to set viewport)`);
  ensureTour();
  ab(['errors', '--clear'], { allowFail: true });
  ab(['console', '--clear'], { allowFail: true });

  if (MODE === 'record') {
    fs.mkdirSync(path.dirname(args.video), { recursive: true });
    if (fs.existsSync(args.video)) fs.unlinkSync(args.video);
    ab(['record', 'start', path.resolve(args.video), '--fps', '30', '--cursor', ...(args['contact-sheet'] ? ['--contact-sheet'] : [])]);
    recording = true;
    timings.t0 = Date.now();
    // Put the pointer on screen from the first second, resting below centre.
    glideTo(Math.round(w / 2), Math.round(h * 0.62));
    await wait(600); // a calm first frame before the opening card
  } else timings.t0 = Date.now();

  const steps = script.steps;
  const total = steps.length;

  // Opening card
  {
    const t = await showCard('opening', script.opening, 0, total);
    await wait(holdMs(script.opening));
    timings.cards.push({ n: 0, id: 'opening', start: (t - timings.t0) / 1000, end: (Date.now() - timings.t0) / 1000 });
  }

  for (let i = 0; i < steps.length; i++) {
    const s = steps[i];
    const n = i + 1;
    ensureTour();
    const t = await showCard('step', s, n, total);
    await wait(holdMs(s));
    const actionAt = (Date.now() - timings.t0) / 1000;
    const file = shot(n, s);
    await perform(s);
    ensureTour();
    // Result hold: about 1.5 s with spotlight and card still visible.
    await wait(s.resultHoldMs ?? (s.action && s.action.type !== 'none' ? 1500 : 0));
    const audit = evalJs('return window.__tour ? window.__tour.audit() : { ok: false, warnings: ["overlay-missing"] };');
    const errs = pageErrors();
    timings.cards.push({
      n,
      id: s.id,
      start: (t - timings.t0) / 1000,
      end: (Date.now() - timings.t0) / 1000,
      actionAt,
      screenshot: file,
      overlayWarnings: audit?.warnings || [],
      pageErrors: errs.length,
    });
    if (errs.length && !s.expectErrors) throw new TakeError(`step ${n} (${s.id}): page errors: ${JSON.stringify(errs).slice(0, 400)}`);
  }

  // Closing card
  {
    const t = await showCard('closing', script.closing, total + 1, total);
    await wait(holdMs(script.closing));
    timings.cards.push({ n: total + 1, id: 'closing', start: (t - timings.t0) / 1000, end: (Date.now() - timings.t0) / 1000 });
  }
  evalJs('return await window.__tour.clear();');
  await wait(700);

  // What the viewer actually saw, read back from the overlay's own log (used
  // for the word-for-word check against captions and guides).
  timings.shown = evalJs('return window.__tour ? window.__tour.events.filter(e => e.type === "step" || e.type === "center") : [];');

  if (recording) {
    tStopGlobal = Date.now();
    const res = ab(['record', 'stop'], { json: true });
    recording = false;
    timings.record = res?.data || res;
    // Keep videos/ for videos only: move agent-browser's contact sheet.
    const sheet = timings.record?.contactSheetPath;
    if (sheet && args['contact-dir'] && fs.existsSync(sheet)) {
      fs.mkdirSync(args['contact-dir'], { recursive: true });
      const dest = path.join(args['contact-dir'], path.basename(sheet));
      fs.renameSync(sheet, dest);
      timings.record.contactSheetPath = dest;
    }
  }
  timings.duration = timings.cards.at(-1).end + 0.7;

  // Calibrate: capture starts a little before `record start` returns, so the
  // video runs ahead of the host clock. Shift every timestamp by the measured
  // difference so captions, guide timestamps and narration land on the card.
  if (MODE === 'record' && !args['dry-run']) {
    const out = execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path.resolve(args.video)], { encoding: 'utf8' });
    const videoDur = parseFloat(out);
    const hostDur = (tStopGlobal - timings.t0) / 1000;
    const offset = Math.min(2, Math.max(0, videoDur - hostDur));
    for (const c of timings.cards) {
      c.start = +(c.start + offset).toFixed(3);
      c.end = +(c.end + offset).toFixed(3);
      if (c.actionAt != null) c.actionAt = +(c.actionAt + offset).toFixed(3);
    }
    timings.clockOffset = +offset.toFixed(3);
    timings.duration = videoDur;
  }
}

try {
  await run();
  const failed = timings.cards.filter((c) => (c.overlayWarnings || []).length);
  if (failed.length) {
    timings.status = 'failed';
    timings.failure = `overlay warnings: ${failed.map((c) => `${c.n}:${c.overlayWarnings.join('+')}`).join(', ')}`;
  } else timings.status = 'ok';
} catch (e) {
  timings.status = 'failed';
  timings.failure = e.message;
  if (recording) ab(['record', 'stop'], { allowFail: true });
}
if (args.timings) {
  fs.mkdirSync(path.dirname(args.timings), { recursive: true });
  fs.writeFileSync(args.timings, JSON.stringify(timings, null, 2));
}
if (timings.status === 'ok') {
  console.log(`TAKE OK ${script.flow} [${script.lang}/${VIEWPORT}] ${MODE} cards=${timings.cards.length} duration=${timings.duration?.toFixed(1)}s`);
  process.exit(0);
} else {
  console.error(`TAKE FAILED ${script.flow} [${script.lang}/${VIEWPORT}] ${MODE}: ${timings.failure}`);
  console.error('Discard this take. Fix the cause, then record the whole flow again.');
  process.exit(2);
}
