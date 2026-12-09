/*
 * Recording-only product-tour overlay for annotated video tutorials.
 *
 * Injected into the page by agent-browser (via --init-script or `eval`), never
 * bundled into the app. Exposes window.__tour with a small step-by-step API:
 *
 *   __tour.configure({ theme, motion, mobile })
 *   __tour.scrollTo(selector)            -> Promise<{ ok, clipped }>
 *   __tour.step({ target, counter, title, body, avoid, placement })
 *                                        -> Promise<{ ok, side, warnings }>
 *   __tour.center({ eyebrow, title, body, lines })  -> Promise<{ ok }>
 *   __tour.clear()                       -> Promise<{ ok }>
 *   __tour.audit()                       -> { ok, warnings, card, spot }
 *   __tour.events                        -> [{ type, id, t, text }]
 *
 * Design rules (keep them when editing; they come from the skill's annotation spec):
 * - The overlay never takes pointer events, so real clicks reach the app.
 * - The spotlight follows its target every frame (scroll, layout shift), and
 *   moves between targets with one shared easing curve. It never jumps.
 * - Centred cards reuse the spotlight: it morphs into the card's own box.
 * - The card is placed on the side with the most free space and never covers
 *   the target or any `avoid` element. If it cannot, audit() reports it and
 *   the take must be discarded.
 * - Motion values live in MOTION below, once, for every video.
 */
(() => {
  if (window.__tour && window.__tour.__installed) return;

  // One style for all videos. Overridden by configure({ theme }) with the
  // app's own tokens (font family, surface, text, accent, radius).
  const THEME = {
    font: '', // empty = inherit the app's body font
    surface: '#ffffff',
    text: '#0f172a',
    muted: '#475569',
    accent: '#2563eb',
    dim: 'rgba(2, 6, 23, 0.58)',
    radius: 14,
    spotRadius: 10,
    spotPadding: 8,
    cardWidth: 420,
    cardWidthMobile: 340,
    titleSize: 22,
    bodySize: 18,
    titleSizeMobile: 17,
    bodySizeMobile: 15,
    counterSize: 14,
    gap: 18, // space between spotlight and card
    margin: 16, // minimum distance from the viewport edge
    arrow: 10,
  };

  // Motion values, defined once (designed with emil-design-eng / animate /
  // choreograph; must pass review-animations before the first real take).
  const MOTION = {
    moveMs: 520, // spotlight travel between targets
    moveCurve: [0.65, 0, 0.35, 1], // ease-in-out: element already on screen moving
    cardInMs: 260,
    cardOutMs: 160,
    cardCurve: 'cubic-bezier(0.23, 1, 0.32, 1)', // ease-out for entering
    cardOffset: 8, // px the card travels while fading in
    fadeMs: 240, // overlay fade in/out
    cardDelayMs: 40, // card follows the spotlight once it lands, it does not race it
  };

  let mobile = window.innerWidth < 600;
  const Z = 2147483000; // below agent-browser's cursor overlay so the pointer stays on top

  // ---------- cubic-bezier easing (same maths as CSS) ----------
  function bezier([x1, y1, x2, y2]) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sx = (t) => ((ax * t + bx) * t + cx) * t;
    const sy = (t) => ((ay * t + by) * t + cy) * t;
    const dx = (t) => (3 * ax * t + 2 * bx) * t + cx;
    return (x) => {
      let t = x;
      for (let i = 0; i < 8; i++) {
        const e = sx(t) - x;
        if (Math.abs(e) < 1e-5) break;
        const d = dx(t);
        if (Math.abs(d) < 1e-6) break;
        t -= e / d;
      }
      return sy(Math.min(1, Math.max(0, t)));
    };
  }

  // ---------- DOM ----------
  let root, spot, card, arrow, elCounter, elEyebrow, elTitle, elBody, elLines, styleEl;

  // The root hangs off <html>, so "inherit" would give the browser default
  // font. Use the app's own body font unless the theme names one.
  function appFont() {
    try {
      return getComputedStyle(document.body || document.documentElement).fontFamily || 'system-ui, sans-serif';
    } catch (e) {
      return 'system-ui, sans-serif';
    }
  }

  function css() {
    const t = THEME;
    const font = t.font || appFont();
    return `
      #__tour-root{position:fixed;inset:0;z-index:${Z};pointer-events:none;contain:layout style;}
      #__tour-root *{box-sizing:border-box;pointer-events:none;}
      #__tour-spot{position:fixed;left:0;top:0;width:0;height:0;border-radius:${t.spotRadius}px;
        box-shadow:0 0 0 200vmax ${t.dim};opacity:0;will-change:transform,width,height,opacity;
        transition:opacity ${MOTION.fadeMs}ms ease;}
      #__tour-spot.on{opacity:1;}
      #__tour-spot.ring::after{content:'';position:absolute;inset:-2px;border-radius:inherit;
        box-shadow:0 0 0 2px ${t.accent};}
      #__tour-card{position:fixed;left:0;top:0;width:${t.cardWidth}px;max-width:calc(100vw - ${2 * t.margin}px);
        background:${t.surface};color:${t.text};border-radius:${t.radius}px;padding:20px 22px 22px;
        font-family:${font};-webkit-font-smoothing:antialiased;
        box-shadow:0 1px 2px rgba(0,0,0,.08),0 12px 32px rgba(0,0,0,.18);
        opacity:0;transform:translate3d(var(--x,0),var(--y,0),0) translate(var(--ox,0px),var(--oy,${MOTION.cardOffset}px));
        transition:opacity ${MOTION.cardOutMs}ms ease, transform ${MOTION.cardOutMs}ms ease;}
      #__tour-card.on{opacity:1;transform:translate3d(var(--x,0),var(--y,0),0);
        transition:opacity ${MOTION.cardInMs}ms ${MOTION.cardCurve}, transform ${MOTION.cardInMs}ms ${MOTION.cardCurve};}
      #__tour-card.centered{text-align:left;width:min(560px, calc(100vw - ${2 * t.margin}px));padding:28px 30px 30px;}
      #__tour-counter{font-size:${t.counterSize}px;font-weight:600;letter-spacing:.02em;color:${t.accent};
        margin:0 0 6px;font-variant-numeric:tabular-nums;}
      #__tour-eyebrow{font-size:${t.counterSize}px;font-weight:600;color:${t.accent};margin:0 0 8px;}
      #__tour-title{font-size:${t.titleSize}px;line-height:1.25;font-weight:650;margin:0 0 6px;text-wrap:balance;}
      #__tour-body{font-size:${t.bodySize}px;line-height:1.45;color:${t.muted};margin:0;text-wrap:pretty;}
      #__tour-card.centered #__tour-title{font-size:${t.titleSize + 8}px;}
      #__tour-lines{margin:14px 0 0;padding:0;list-style:none;font-size:${t.bodySize}px;line-height:1.45;color:${t.text};}
      #__tour-lines li{margin:6px 0 0;}
      #__tour-lines li b{font-weight:600;}
      #__tour-arrow{position:absolute;width:${t.arrow * 2}px;height:${t.arrow * 2}px;background:${t.surface};
        transform:rotate(45deg);border-radius:3px;}
      #__tour-root.mobile #__tour-card{width:${t.cardWidthMobile}px;padding:16px 18px 18px;}
      #__tour-root.mobile #__tour-title{font-size:${t.titleSizeMobile}px;}
      #__tour-root.mobile #__tour-body,#__tour-root.mobile #__tour-lines{font-size:${t.bodySizeMobile}px;}
      #__tour-root.mobile #__tour-card.centered #__tour-title{font-size:${t.titleSizeMobile + 5}px;}
      @media (prefers-reduced-motion: reduce){#__tour-card{transform:translate3d(var(--x,0),var(--y,0),0)!important;}}
    `;
  }

  function mount() {
    if (root && document.documentElement.contains(root)) return;
    styleEl = document.createElement('style');
    styleEl.id = '__tour-style';
    styleEl.textContent = css();
    root = document.createElement('div');
    root.id = '__tour-root';
    root.setAttribute('aria-hidden', 'true');
    root.setAttribute('data-tour-helper', 'recording-only');
    root.innerHTML = `
      <div id="__tour-spot"></div>
      <div id="__tour-card">
        <div id="__tour-arrow"></div>
        <p id="__tour-counter"></p>
        <p id="__tour-eyebrow"></p>
        <h2 id="__tour-title"></h2>
        <p id="__tour-body"></p>
        <ul id="__tour-lines"></ul>
      </div>`;
    (document.head || document.documentElement).appendChild(styleEl);
    document.documentElement.appendChild(root);
    spot = root.querySelector('#__tour-spot');
    card = root.querySelector('#__tour-card');
    arrow = root.querySelector('#__tour-arrow');
    elCounter = root.querySelector('#__tour-counter');
    elEyebrow = root.querySelector('#__tour-eyebrow');
    elTitle = root.querySelector('#__tour-title');
    elBody = root.querySelector('#__tour-body');
    elLines = root.querySelector('#__tour-lines');
    root.classList.toggle('mobile', mobile);
  }

  // ---------- state ----------
  const S = {
    rect: null, // current spotlight rect {x,y,w,h,r}
    from: null,
    tween: null, // {start, dur, ease}
    target: null, // Element or 'card'
    avoid: [],
    side: null,
    placement: 'auto',
    warnings: [],
    raf: 0,
    tick: 0,
  };
  const events = [];
  const log = (type, extra = {}) => events.push({ type, t: Date.now(), ...extra });
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const vw = () => document.documentElement.clientWidth || window.innerWidth;
  const vh = () => window.innerHeight;

  function resolve(target) {
    if (!target) return null;
    if (target instanceof Element) return target;
    try {
      return document.querySelector(target);
    } catch (e) {
      return null;
    }
  }

  // Padded spotlight box, kept inside the viewport (2 px inset) so a
  // full-width element still gets a whole, unclipped spotlight.
  function padRect(r) {
    const p = THEME.spotPadding, i = 2;
    const x1 = Math.max(r.left - p, i), y1 = Math.max(r.top - p, i);
    const x2 = Math.min(r.right + p, vw() - i), y2 = Math.min(r.bottom + p, vh() - i);
    return { x: x1, y: y1, w: Math.max(0, x2 - x1), h: Math.max(0, y2 - y1), r: THEME.spotRadius };
  }

  function liveTargetRect() {
    if (S.target === 'card') {
      const c = card.getBoundingClientRect();
      return { x: c.left, y: c.top, w: c.width, h: c.height, r: THEME.radius };
    }
    if (S.target && S.target.isConnected) return padRect(S.target.getBoundingClientRect());
    return S.rect;
  }

  function applySpot(r) {
    spot.style.transform = `translate3d(${r.x}px, ${r.y}px, 0)`;
    spot.style.width = `${r.w}px`;
    spot.style.height = `${r.h}px`;
    spot.style.borderRadius = `${r.r}px`;
  }

  function frame(now) {
    S.raf = requestAnimationFrame(frame);
    const goal = liveTargetRect();
    if (!goal) return;
    let r = goal;
    if (S.tween) {
      const p = Math.min(1, (now - S.tween.start) / S.tween.dur);
      const e = S.tween.ease(p);
      const f = S.from;
      r = {
        x: f.x + (goal.x - f.x) * e,
        y: f.y + (goal.y - f.y) * e,
        w: f.w + (goal.w - f.w) * e,
        h: f.h + (goal.h - f.h) * e,
        r: f.r + (goal.r - f.r) * e,
      };
      if (p >= 1) S.tween = null;
    }
    S.rect = r;
    applySpot(r);
    if (S.target !== 'card' && S.side) {
      // A result can appear under the card after the action (a message, a
      // new row). Re-check a few times a second and move the card off it.
      if (++S.tick % 8 === 0 && !S.tween && cardCollides(goal)) S.side = chooseSide(goal, cardSize(), true);
      placeCard(goal, S.side);
    }
  }

  function restingCard() {
    const size = cardSize();
    return {
      x: parseFloat(card.style.getPropertyValue('--x')) || 0,
      y: parseFloat(card.style.getPropertyValue('--y')) || 0,
      w: size.w,
      h: size.h,
    };
  }

  function cardCollides(t) {
    const c = restingCard();
    return intersects(c, t) || avoidRects().some((a) => intersects(c, a));
  }

  function ensureLoop() {
    if (!S.raf) S.raf = requestAnimationFrame(frame);
  }

  function moveSpotTo(target) {
    const goal = target === 'card' ? null : padRect(target.getBoundingClientRect());
    S.target = target;
    if (!S.rect) {
      // First appearance: start at the goal and fade in, no travel.
      S.rect = goal || liveTargetRect();
      applySpot(S.rect);
      S.tween = null;
      return MOTION.fadeMs;
    }
    S.from = { ...S.rect };
    S.tween = { start: performance.now(), dur: MOTION.moveMs, ease: bezier(MOTION.moveCurve) };
    return MOTION.moveMs;
  }

  // ---------- card placement ----------
  function setCardText({ counter = '', eyebrow = '', title = '', body = '', lines = [] }) {
    elCounter.textContent = counter;
    elCounter.style.display = counter ? '' : 'none';
    elEyebrow.textContent = eyebrow;
    elEyebrow.style.display = eyebrow ? '' : 'none';
    elTitle.textContent = title;
    elBody.textContent = body;
    elBody.style.display = body ? '' : 'none';
    elLines.innerHTML = '';
    for (const l of lines) {
      const li = document.createElement('li');
      if (l && typeof l === 'object') {
        const b = document.createElement('b');
        b.textContent = l.label + ' ';
        li.appendChild(b);
        li.appendChild(document.createTextNode(l.text));
      } else li.textContent = l;
      elLines.appendChild(li);
    }
    elLines.style.display = lines.length ? '' : 'none';
  }

  function cardSize() {
    // Measure without transform side effects.
    const w = card.offsetWidth;
    const h = card.offsetHeight;
    return { w, h };
  }

  function intersects(a, b) {
    return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
  }

  function candidate(side, t, size) {
    const g = THEME.gap, m = THEME.margin;
    let x, y;
    if (side === 'bottom' || side === 'top') {
      x = t.x + t.w / 2 - size.w / 2;
      y = side === 'bottom' ? t.y + t.h + g : t.y - g - size.h;
    } else {
      y = t.y + t.h / 2 - size.h / 2;
      x = side === 'right' ? t.x + t.w + g : t.x - g - size.w;
    }
    const cx = Math.min(Math.max(x, m), vw() - m - size.w);
    const cy = Math.min(Math.max(y, m), vh() - m - size.h);
    const fits =
      (side === 'bottom' && t.y + t.h + g + size.h <= vh() - m) ||
      (side === 'top' && t.y - g - size.h >= m) ||
      (side === 'right' && t.x + t.w + g + size.w <= vw() - m) ||
      (side === 'left' && t.x - g - size.w >= m);
    return { side, x: cx, y: cy, w: size.w, h: size.h, fits };
  }

  function avoidRects() {
    return S.avoid
      .map(resolve)
      .filter(Boolean)
      .map((el) => padRect(el.getBoundingClientRect()));
  }

  function chooseSide(t, size, quiet = false) {
    const sides = mobile ? ['bottom', 'top'] : ['bottom', 'right', 'top', 'left'];
    const space = {
      bottom: vh() - (t.y + t.h),
      top: t.y,
      right: vw() - (t.x + t.w),
      left: t.x,
    };
    const forced = S.placement && S.placement !== 'auto' ? [S.placement] : [];
    const order = forced.concat(sides.filter((s) => !forced.includes(s)).sort((a, b) => space[b] - space[a]));
    const avoid = avoidRects();
    for (const s of order) {
      const c = candidate(s, t, size);
      if (c.fits && !intersects(c, t) && !avoid.some((a) => intersects(c, a))) return s;
    }
    if (!quiet) S.warnings.push('card-cannot-avoid-target');
    return S.side || order[0];
  }

  function placeCard(t, side) {
    const size = cardSize();
    // Enter from the spotlight's direction, so the card reads as coming out of it.
    const o = MOTION.cardOffset;
    const off = { bottom: [0, -o], top: [0, o], right: [-o, 0], left: [o, 0] }[side] || [0, o];
    card.style.setProperty('--ox', `${off[0]}px`);
    card.style.setProperty('--oy', `${off[1]}px`);
    const c = candidate(side, t, size);
    card.style.setProperty('--x', `${Math.round(c.x)}px`);
    card.style.setProperty('--y', `${Math.round(c.y)}px`);
    // Arrow points at the spotlight centre, clamped to the card edge.
    const a = THEME.arrow;
    arrow.style.display = '';
    if (side === 'bottom' || side === 'top') {
      const ax = Math.min(Math.max(t.x + t.w / 2 - c.x - a, 16), c.w - 16 - 2 * a);
      arrow.style.left = `${ax}px`;
      arrow.style.top = side === 'bottom' ? `${-a}px` : `${c.h - a}px`;
    } else {
      const ay = Math.min(Math.max(t.y + t.h / 2 - c.y - a, 16), c.h - 16 - 2 * a);
      arrow.style.top = `${ay}px`;
      arrow.style.left = side === 'right' ? `${-a}px` : `${c.w - a}px`;
    }
  }

  function centreCard() {
    const size = cardSize();
    card.style.setProperty('--ox', '0px');
    card.style.setProperty('--oy', `${MOTION.cardOffset}px`);
    card.style.setProperty('--x', `${Math.round((vw() - size.w) / 2)}px`);
    card.style.setProperty('--y', `${Math.round((vh() - size.h) / 2)}px`);
    arrow.style.display = 'none';
  }

  async function hideCard() {
    if (!card.classList.contains('on')) return;
    card.classList.remove('on');
    await sleep(MOTION.cardOutMs);
  }

  // ---------- public API ----------
  function inViewport(r, slack = 0) {
    return r.top >= -slack && r.left >= -slack && r.bottom <= vh() + slack && r.right <= vw() + slack;
  }

  async function scrollTo(selector) {
    mount();
    const el = resolve(selector);
    if (!el) return { ok: false, error: `target not found: ${selector}` };
    const r = el.getBoundingClientRect();
    const p = THEME.spotPadding + THEME.margin;
    const fully = r.top >= p && r.bottom <= vh() - p && r.left >= p && r.right <= vw() - p;
    if (!fully) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center', inline: 'nearest' });
      // Wait for smooth scroll to settle (no movement for 150 ms, max 2.5 s).
      let last = null, still = 0;
      const t0 = performance.now();
      while (performance.now() - t0 < 2500) {
        await sleep(50);
        const y = el.getBoundingClientRect().top;
        if (last !== null && Math.abs(y - last) < 0.5) {
          still += 50;
          if (still >= 150) break;
        } else still = 0;
        last = y;
      }
    }
    const after = el.getBoundingClientRect();
    log('scroll', { id: String(selector) });
    return { ok: true, clipped: !inViewport(after) };
  }

  async function step({ id, target, counter, title, body, avoid = [], placement = 'auto' }) {
    mount();
    ensureLoop();
    const el = resolve(target);
    if (!el) return { ok: false, error: `target not found: ${target}` };
    S.warnings = [];
    S.avoid = avoid;
    S.placement = placement;
    await hideCard();
    card.classList.remove('centered');
    spot.classList.add('ring');
    setCardText({ counter, title, body });
    const moveMs = moveSpotTo(el);
    spot.classList.add('on');
    S.side = null;
    S.side = chooseSide(padRect(el.getBoundingClientRect()), cardSize());
    placeCard(padRect(el.getBoundingClientRect()), S.side);
    await sleep(moveMs + MOTION.cardDelayMs);
    card.classList.add('on');
    await sleep(MOTION.cardInMs);
    const a = audit();
    log('step', { id, text: [counter, title, body].filter(Boolean).join(' | '), side: S.side, warnings: a.warnings });
    return { ok: a.ok, side: S.side, warnings: a.warnings };
  }

  async function center({ id, eyebrow = '', title = '', body = '', lines = [] }) {
    mount();
    ensureLoop();
    S.warnings = [];
    S.avoid = [];
    S.side = null;
    await hideCard();
    spot.classList.remove('ring');
    card.classList.add('centered');
    setCardText({ eyebrow, title, body, lines });
    centreCard();
    const moveMs = moveSpotTo('card');
    spot.classList.add('on');
    await sleep(moveMs);
    card.classList.add('on');
    await sleep(MOTION.cardInMs);
    const a = audit();
    log('center', { id, text: [eyebrow, title, body, ...lines.map((l) => (typeof l === 'object' ? `${l.label} ${l.text}` : l))].filter(Boolean).join(' | '), warnings: a.warnings });
    return { ok: a.ok, warnings: a.warnings };
  }

  async function clear() {
    if (!root) return { ok: true };
    card.classList.remove('on');
    spot.classList.remove('on');
    await sleep(Math.max(MOTION.cardOutMs, MOTION.fadeMs));
    S.rect = null;
    S.target = null;
    S.side = null;
    log('clear');
    return { ok: true };
  }

  // Checks the take relies on: card fully on screen, card not covering the
  // target or avoid elements, spotlight not clipped, text size minimums.
  function audit() {
    const warnings = [...S.warnings];
    if (!root) return { ok: true, warnings };
    const c = card.getBoundingClientRect();
    const cr = { x: c.left, y: c.top, w: c.width, h: c.height };
    if (card.classList.contains('on') || card.classList.contains('centered') || S.side) {
      // Use the resting position (transform var), not the mid-animation one.
      const x = parseFloat(card.style.getPropertyValue('--x')) || 0;
      const y = parseFloat(card.style.getPropertyValue('--y')) || 0;
      cr.x = x;
      cr.y = y;
      if (x < 0 || y < 0 || x + cr.w > vw() || y + cr.h > vh()) warnings.push('card-clipped-by-viewport');
    }
    if (S.target && S.target !== 'card' && S.target.isConnected) {
      const raw = S.target.getBoundingClientRect();
      const t = padRect(raw);
      // The element itself must be fully on screen; its padding may be trimmed.
      if (raw.left < -0.5 || raw.top < -0.5 || raw.right > vw() + 0.5 || raw.bottom > vh() + 0.5)
        warnings.push('target-clipped-by-viewport');
      if (intersects(cr, t)) warnings.push('card-covers-target');
      if (avoidRects().some((a) => intersects(cr, a))) warnings.push('card-covers-avoid-element');
    }
    const min = mobile ? 15 : 18;
    const bodyPx = parseFloat(getComputedStyle(elBody).fontSize);
    if (elBody.textContent && bodyPx < min) warnings.push(`card-text-too-small:${bodyPx}px`);
    if (elTitle.scrollWidth > elTitle.clientWidth + 1 || elBody.scrollWidth > elBody.clientWidth + 1)
      warnings.push('card-text-overflow');
    const uniq = [...new Set(warnings)];
    return { ok: uniq.length === 0, warnings: uniq, card: cr, spot: S.rect };
  }

  // Last-resort hiding of development-only surfaces (devtools buttons, dev
  // badges) when the tool has no switch of its own. Never use it to hide a bug.
  let hideEl = null;
  function applyHide(selectors) {
    if (!hideEl) {
      hideEl = document.createElement('style');
      hideEl.id = '__tour-hide';
      (document.head || document.documentElement).appendChild(hideEl);
    }
    hideEl.textContent = selectors.length ? `${selectors.join(',')}{display:none!important;}` : '';
  }

  function configure(opts = {}) {
    if (Array.isArray(opts.hide)) applyHide(opts.hide);
    if (opts.theme) Object.assign(THEME, opts.theme);
    if (opts.motion) Object.assign(MOTION, opts.motion);
    if (typeof opts.mobile === 'boolean') mobile = opts.mobile;
    else mobile = window.innerWidth < 600;
    if (styleEl) styleEl.textContent = css();
    if (root) root.classList.toggle('mobile', mobile);
    return { ok: true, theme: THEME, motion: MOTION, mobile };
  }

  window.__tour = {
    __installed: true,
    configure,
    scrollTo,
    step,
    center,
    clear,
    audit,
    events,
    get theme() {
      return { ...THEME };
    },
    get motion() {
      return { ...MOTION };
    },
  };

  // Re-apply a theme stashed by the driver before navigation (survives reloads
  // because the driver writes it to sessionStorage).
  try {
    const saved = sessionStorage.getItem('__tour_config');
    if (saved) configure(JSON.parse(saved));
  } catch (e) {}

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount, { once: true });
  else mount();
})();
