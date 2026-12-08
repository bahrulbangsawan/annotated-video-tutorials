// Scripted visual QA for the current page (bug gate 2, step 1).
// Run:  agent-browser eval --stdin < scripts/visual_checks.js
// Returns JSON: horizontal overflow, elements past the viewport, clipped text,
// overlapping interactive elements, broken images, fonts still loading.
// The tour overlay is ignored. Every hit is a candidate finding: confirm it on
// a screenshot before logging it in BUGS.md.
(() => {
  const vw = document.documentElement.clientWidth;
  const vh = window.innerHeight;
  const skip = (el) => el.closest('#__tour-root, agent-browser-recording-cursor, [data-tour-helper]');
  const visible = (el) => {
    const s = getComputedStyle(el);
    if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const describe = (el) => {
    let d = el.tagName.toLowerCase();
    if (el.id) d += '#' + el.id;
    else if (el.getAttribute('data-testid')) d += `[data-testid="${el.getAttribute('data-testid')}"]`;
    else if (el.classList.length) d += '.' + [...el.classList].slice(0, 2).join('.');
    const text = (el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 40);
    return text ? `${d} "${text}"` : d;
  };
  const all = [...document.querySelectorAll('body *')].filter((el) => !skip(el) && visible(el));

  const pageOverflowX = document.documentElement.scrollWidth > vw + 1;
  const offscreen = [];
  const clippedText = [];
  for (const el of all) {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    if (s.position !== 'fixed' && (r.right > vw + 1 || r.left < -1) && r.width < vw * 3) {
      // Ignore children of horizontally scrolling containers (carousels, tables).
      let p = el.parentElement, scroller = false;
      while (p && p !== document.body) {
        const ps = getComputedStyle(p);
        if (/(auto|scroll|hidden)/.test(ps.overflowX)) { scroller = true; break; }
        p = p.parentElement;
      }
      if (!scroller) offscreen.push(describe(el));
    }
    const hasOwnText = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (hasOwnText && (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 2)) {
      if (/(hidden|clip)/.test(s.overflow + s.overflowX + s.overflowY) || s.textOverflow === 'ellipsis' || +s.webkitLineClamp > 0)
        clippedText.push(describe(el) + (s.textOverflow === 'ellipsis' ? ' (ellipsis)' : ''));
    }
  }

  const interactive = all.filter((el) => el.matches('a[href], button, input, select, textarea, [role="button"], [role="link"], [tabindex]:not([tabindex="-1"])'));
  const overlaps = [];
  for (let i = 0; i < interactive.length; i++) {
    const a = interactive[i].getBoundingClientRect();
    for (let j = i + 1; j < interactive.length; j++) {
      const A = interactive[i], B = interactive[j];
      if (A.contains(B) || B.contains(A)) continue;
      const b = B.getBoundingClientRect();
      const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (w > 2 && h > 2) overlaps.push(`${describe(A)} x ${describe(B)} (${Math.round(w)}x${Math.round(h)}px)`);
    }
    if (overlaps.length > 50) break;
  }

  const brokenImages = [...document.images]
    .filter((img) => !skip(img) && img.complete && img.naturalWidth === 0 && img.getAttribute('src'))
    .map((img) => img.getAttribute('src'));

  return {
    url: location.href,
    viewport: `${vw}x${vh}`,
    fontsStatus: document.fonts ? document.fonts.status : 'n/a',
    pageOverflowX,
    offscreen: offscreen.slice(0, 40),
    clippedText: clippedText.slice(0, 40),
    overlaps: overlaps.slice(0, 40),
    brokenImages,
    clean: !pageOverflowX && !offscreen.length && !clippedText.length && !overlaps.length && !brokenImages.length,
  };
})();
