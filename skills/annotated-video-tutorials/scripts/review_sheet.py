#!/usr/bin/env python3
"""Build the review sheet for one review round: every flow's step screenshots
next to its card text, with automatic wording checks, as one HTML page plus a
Markdown checklist. Used in stage 3 (round 1: find what to fix) and stage 4
(round 2: confirm the fixes and judge the wording).

  review_sheet.py --out-dir tutorials --round 1 --lang en \
      --shots-root tutorials/.work/review/round-1/shots

Expects screenshots at <shots-root>/<flow>/SS-<id>.png (play_take.mjs
--mode rehearse --shots <shots-root>/<flow>). Writes:
  <out-dir>/.work/review/round-<n>/index.html   open it, look at every image
  <out-dir>/.work/review/round-<n>/REVIEW.md    checklist + findings table to fill
Exit 1 if any wording rule fails (limits, sentence count, filler words).
"""
import argparse
import html
import json
import os
import re
from pathlib import Path

FILLER = {
    "en": ["simply", "just", "easily", "basically", "quickly", "seamlessly", "effortlessly", "in order to",
           "please note", "note that", "click here", "utilize", "leverage", "robust", "powerful"],
    "id": ["cukup", "dengan mudah", "secara mudah", "silakan", "harap diperhatikan", "perlu diketahui", "klik di sini"],
}


def sentences(t):
    return len([p for p in re.split(r"(?<=[.!?])\s+", t.strip()) if p])


def words(t):
    return len(t.split())


def wording(step, lang):
    t, e = step.get("title", ""), step.get("explanation", "")
    flags = []
    if len(t) > 40:
        flags.append(f"title {len(t)}>40")
    if len(e) > 160:
        flags.append(f"explanation {len(e)}>160")
    if sentences(e) > 2:
        flags.append(f"{sentences(e)} sentences")
    longest = max((words(s) for s in re.split(r"(?<=[.!?])\s+", e) if s), default=0)
    if longest > 22:
        flags.append(f"sentence of {longest} words")
    for f in FILLER.get(lang.split("-")[0], []):
        if re.search(rf"\b{re.escape(f)}\b", (t + " " + e).lower()):
            flags.append(f"filler '{f}'")
    if "!" in t + e:
        flags.append("exclamation mark")
    if re.search(r"[\U0001F300-\U0001FAFF]", t + e):
        flags.append("emoji")
    if "\u2014" in t + e or " - " in t + " " + e:
        flags.append("dash as punctuation (use a comma, colon or full stop)")
    return flags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--lang", required=True)
    ap.add_argument("--shots-root", required=True)
    a = ap.parse_args()
    out = Path(a.out_dir)
    rdir = out / ".work" / "review" / f"round-{a.round}"
    rdir.mkdir(parents=True, exist_ok=True)
    scripts = sorted((out / "scripts").glob(f"*.{a.lang}.json"))
    sections, md, bad = [], [], 0
    md += [f"# Review round {a.round} ({a.lang})", "",
           "Look at every screenshot. For each problem add a row below, then log it in BUGS.md and fix it.", "",
           "Per step check: right element spotlighted · card readable and not covering its target · no overlap, "
           "clipping, layout shift or broken state · realistic data (no empty dropdowns) · correct validation · "
           "no AI slop (see references/design-review.md) · wording short, clear, matches the UI labels.", ""]
    total_steps = 0
    for sp in scripts:
        s = json.loads(sp.read_text(encoding="utf-8"))
        flow = s["flow"]
        shots = Path(a.shots_root) / flow
        rows = []
        md += [f"## {flow} — {s['opening']['title']}", "", "| # | Title | Explanation | Screenshot | Wording |", "|---|---|---|---|---|"]
        for i, st in enumerate(s["steps"], 1):
            total_steps += 1
            img = next(iter(sorted(shots.glob(f"{i:02d}-*.png"))), None)
            flags = wording(st, a.lang)
            bad += bool(flags)
            rel = os.path.relpath(img, rdir) if img else None
            md.append(f"| {i} | {st['title']} | {st['explanation']} | {f'[png]({rel})' if rel else 'MISSING'} | {'; '.join(flags) or 'ok'} |")
            rows.append(
                f"<figure><div class=n>{i}</div>"
                + (f"<a href='{html.escape(rel)}'><img src='{html.escape(rel)}' loading=lazy></a>" if rel else "<div class=miss>screenshot missing</div>")
                + f"<figcaption><b>{html.escape(st['title'])}</b> <span>{len(st['title'])}/40</span><br>{html.escape(st['explanation'])} <span>{len(st['explanation'])}/160</span>"
                + (f"<div class=flag>{html.escape('; '.join(flags))}</div>" if flags else "")
                + "</figcaption></figure>")
        md += ["", "Findings:", "", "| Step | Problem | Type | Fix / skill | BUG id |", "|---|---|---|---|---|", "", ""]
        sections.append(f"<section><h2>{html.escape(flow)} · {html.escape(s['opening']['title'])}</h2>"
                        f"<p>{html.escape(s.get('role', ''))} · {len(s['steps'])} steps · {html.escape(s.get('viewport', 'desktop'))}</p>"
                        f"<div class=grid>{''.join(rows)}</div></section>")
    page = f"""<!doctype html><meta charset=utf-8><title>Review round {a.round} · {a.lang}</title>
<style>body{{font:15px/1.45 system-ui,sans-serif;margin:24px;background:#f6f7f9;color:#111}}h1{{margin:0 0 4px}}
section{{margin:28px 0}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:16px}}
figure{{margin:0;background:#fff;border:1px solid #e3e5e8;border-radius:10px;overflow:hidden;position:relative}}
img{{width:100%;display:block;border-bottom:1px solid #eee}}figcaption{{padding:10px 12px}}figcaption span{{color:#888;font-size:12px}}
.n{{position:absolute;top:8px;left:8px;background:#111;color:#fff;border-radius:6px;padding:2px 8px;font-weight:600}}
.flag{{margin-top:6px;color:#b42318;font-weight:600}}.miss{{padding:40px;text-align:center;color:#b42318}}</style>
<h1>Review round {a.round} · {a.lang}</h1><p>{len(scripts)} flows · {total_steps} steps · {bad} steps with wording flags</p>
{''.join(sections)}"""
    (rdir / "index.html").write_text(page, encoding="utf-8")
    (rdir / "REVIEW.md").write_text("\n".join(md), encoding="utf-8")
    print(f"wrote {rdir/'index.html'} and {rdir/'REVIEW.md'}: {len(scripts)} flows, {total_steps} steps, {bad} with wording flags")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
