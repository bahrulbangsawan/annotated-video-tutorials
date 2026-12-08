#!/usr/bin/env python3
"""Validate step scripts (scripts/NN-slug.<lang>.json) before any take.

Checks the annotation spec's limits and the data rules, and prints each card's
reading hold so you can see the expected video length.

  python3 validate_scripts.py tutorials/scripts/*.json
  python3 validate_scripts.py --strict tutorials/scripts/03-add-user.id.json

Exit 0 when every script passes, 1 otherwise.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

TITLE_MAX = 40
EXPLANATION_MAX = 160
ACTIONS = {
    "none", "click", "dblclick", "hover", "type", "keyboard", "press", "select", "check",
    "uncheck", "upload", "download", "drag", "navigate", "scroll", "eval",
}
# Placeholder data the prompt forbids in anything typed, seeded or shown.
BANNED = [r"\btest(ing)?\b", r"\basdf\b", r"lorem", r"ipsum", r"john\s+doe", r"jane\s+doe",
          r"\bfoo\b", r"\bbar\b", r"\bqwerty\b", r"example@example", r"\bxxx+\b", r"\bdummy\b"]
NAME_RE = re.compile(r"^\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*\.[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)*\.json$")


def sentences(text):
    parts = [p for p in re.split(r"(?<=[.!?。])\s+", text.strip()) if p]
    return len(parts)


def hold_seconds(card):
    chars = len(" ".join(str(card.get(k, "")) for k in ("title", "explanation", "audience", "prepare", "summary", "next")).strip())
    reading = 2.5 + chars / 15
    narration = (card.get("audioDuration") or 0) + 0.5 if card.get("audioDuration") else 0
    return max(reading, narration)


def check(path, strict):
    errs, warns = [], []
    p = Path(path)
    if not NAME_RE.match(p.name):
        errs.append(f"file name must be NN-slug.<lang>.json (lowercase slug), got {p.name}")
    try:
        s = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"invalid JSON: {e}"], [], 0
    for k in ("flow", "lang", "startUrl", "opening", "steps", "closing"):
        if k not in s:
            errs.append(f"missing top-level field '{k}'")
    if errs:
        return errs, warns, 0
    stem = p.name.rsplit(".", 2)[0]
    if s["flow"] != stem:
        errs.append(f"'flow' is {s['flow']!r} but the file name says {stem!r}")
    if s.get("viewport", "desktop") == "mobile" and not s["flow"].endswith("-mobile"):
        errs.append("a mobile take's flow slug must end with -mobile")
    lang = s["lang"]
    labels = s.get("labels", {})
    if not lang.lower().startswith("en"):
        for k in ("step", "audience", "prepare", "next"):
            if k not in labels:
                errs.append(f"labels.{k} must be given in {lang} (the card shows it)")
    if "{n}" not in labels.get("step", "Step {n} of {total}") or "{total}" not in labels.get("step", "Step {n} of {total}"):
        errs.append("labels.step must contain {n} and {total}")

    op, cl = s["opening"], s["closing"]
    for k in ("title", "audience", "prepare"):
        if not op.get(k):
            errs.append(f"opening.{k} is required (title, who it is for, what to prepare)")
    for k in ("title", "summary", "next"):
        if not cl.get(k):
            errs.append(f"closing.{k} is required ('Done' title, what was done, what happens next)")

    ids = set()
    total = hold_seconds(op) + hold_seconds(cl)
    rows = []
    for i, st in enumerate(s["steps"], 1):
        where = f"step {i} ({st.get('id', '?')})"
        sid = st.get("id")
        if not sid or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", sid):
            errs.append(f"{where}: id must be lowercase-hyphenated (used in screenshot names)")
        if sid in ids:
            errs.append(f"{where}: duplicate id")
        ids.add(sid)
        t, e = st.get("title", ""), st.get("explanation", "")
        if not t:
            errs.append(f"{where}: title missing")
        if len(t) > TITLE_MAX:
            errs.append(f"{where}: title is {len(t)} chars (max {TITLE_MAX}): {t!r}")
        if not e:
            errs.append(f"{where}: explanation missing")
        if len(e) > EXPLANATION_MAX:
            errs.append(f"{where}: explanation is {len(e)} chars (max {EXPLANATION_MAX})")
        if e and sentences(e) > 2:
            errs.append(f"{where}: explanation has {sentences(e)} sentences (one or two)")
        if not st.get("centered") and not st.get("target"):
            errs.append(f"{where}: target selector required (or centered: true for a moment outside the page)")
        if st.get("target", "").startswith("@"):
            errs.append(f"{where}: use a stable CSS selector, not an agent-browser @ref (refs change between runs)")
        a = st.get("action", {"type": "none"})
        if a.get("type") not in ACTIONS:
            errs.append(f"{where}: unknown action type {a.get('type')!r}")
        if a.get("type") == "type" and not a.get("text"):
            errs.append(f"{where}: type action needs text")
        typed = " ".join(str(a.get(k, "")) for k in ("text", "value"))
        for pat in BANNED:
            if re.search(pat, typed, re.I):
                errs.append(f"{where}: typed value {typed.strip()!r} looks like placeholder data ({pat})")
        if a.get("type") in ("click", "upload", "download") and not st.get("waitFor") and strict:
            warns.append(f"{where}: no waitFor; the result hold will start before the app has answered")
        h = hold_seconds(st)
        total += h + (1.5 if a.get("type", "none") != "none" else 0) + 0.8
        rows.append((i, sid, len(t), len(e), round(h, 1)))
    for pat in BANNED:
        blob = json.dumps({k: s[k] for k in ("opening", "closing")}, ensure_ascii=False)
        if re.search(pat, blob, re.I):
            warns.append(f"opening/closing text matches placeholder pattern {pat}")
    return errs, warns, (total, rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--strict", action="store_true", help="also warn about missing waitFor")
    a = ap.parse_args()
    bad = 0
    for f in a.files:
        errs, warns, info = check(f, a.strict)
        status = "FAIL" if errs else "PASS"
        est = f" est. {math.ceil(info[0])} s" if info else ""
        print(f"{status} {f}{est}")
        if info and not errs:
            for i, sid, tl, el, h in info[1]:
                print(f"     {i:02d} {sid:<28} title {tl:>2}/{TITLE_MAX}  expl {el:>3}/{EXPLANATION_MAX}  hold {h}s")
        for e in errs:
            print(f"   - {e}")
        for w in warns:
            print(f"   ~ {w}")
        bad += bool(errs)
    print(f"\n{len(a.files) - bad}/{len(a.files)} scripts pass")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
