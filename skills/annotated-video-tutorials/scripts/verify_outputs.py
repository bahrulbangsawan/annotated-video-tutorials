#!/usr/bin/env python3
"""Evidence for GOAL CHECK lines 3, 5 and 6, plus the word-for-word and
step-screenshot rules. Prints a PASS/FAIL line per check with the proof.

  python3 verify_outputs.py --out-dir tutorials --langs en,id

Checks
  counts     active flows (x viewports) = videos = guides = captions, per language
  hashes     manifest sha256 = file on disk, for every video (and silent twin)
  words      card text shown in the take = script = captions = guide, per step
  shots      every guide step embeds an existing step screenshot
  bugs       BUGS.md has no open entry (each is fixed-verified, or blocked with a reason)
  coverage   every COVERAGE.md row has video + timestamp + screenshot (files exist) or a reason
Exit 0 only when all pass.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from make_vtt import card_lines  # noqa: E402

EMPTY = {"", "-", "—", "–", "n/a", "tbd", "todo"}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def parse_vtt(path):
    cues = {}
    blocks = Path(path).read_text(encoding="utf-8").split("\n\n")
    for b in blocks:
        lines = [x for x in b.strip().split("\n") if x]
        if len(lines) >= 2 and "-->" in lines[1]:
            cues[lines[0]] = lines[2:]
    return cues


def report(name, ok, lines):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    for l in lines:
        print(f"    {l}")
    return ok


def check_counts_hashes(out, m, langs):
    count_lines, hash_lines = [], []
    ok_c = ok_h = True
    active = [f for f in m["flows"] if f.get("status") == "active"]
    viewports = m.get("parameters", {}).get("viewports", ["desktop"])
    for lang in langs:
        expected = []
        for f in active:
            fid = f"{int(f['number']):02d}-{f['slug']}"
            for vp in viewports:
                if vp == "mobile" and not f.get("mobile", True):
                    continue
                expected.append(fid + ("-mobile" if vp == "mobile" else ""))
        vids = sorted(p.stem for p in (out / "videos" / lang).glob("*.mp4") if not p.name.endswith(".silent.mp4"))
        guides = sorted(p.stem for p in (out / "guides" / lang).glob("*.md"))
        caps = sorted(p.stem for p in (out / "captions" / lang).glob("*.vtt"))
        same = sorted(expected) == vids == guides == caps
        ok_c &= same
        count_lines.append(f"{lang}: active flows={len(active)} expected takes={len(expected)} videos={len(vids)} guides={len(guides)} captions={len(caps)} -> {'equal' if same else 'MISMATCH'}")
        if not same:
            for label, have in (("videos", vids), ("guides", guides), ("captions", caps)):
                miss = sorted(set(expected) - set(have))
                extra = sorted(set(have) - set(expected))
                if miss or extra:
                    count_lines.append(f"   {label}: missing {miss} extra {extra}")
    for f in m["flows"]:
        for md in f.get("media", []):
            for key, hkey in (("video", "sha256"), ("silentVideo", "silentSha256")):
                if not md.get(key):
                    continue
                p = out / md[key]
                if not p.exists():
                    ok_h = False
                    hash_lines.append(f"MISSING {md[key]}")
                    continue
                good = sha256(p) == md.get(hkey)
                ok_h &= good
                hash_lines.append(f"{'match   ' if good else 'MISMATCH'} {md[key]} {md.get(hkey, '')[:12]}")
    return ok_c, count_lines, ok_h, hash_lines


def check_words_shots(out, m, langs):
    lines, shot_lines = [], []
    ok_w = ok_s = True
    for f in m["flows"]:
        if f.get("status") != "active":
            continue
        for md in f.get("media", []):
            if md["lang"] not in langs:
                continue
            tag = Path(md["video"]).stem
            s = json.loads((out / md["script"]).read_text(encoding="utf-8"))
            cap_p, guide_p, tim_p = out / md["captions"], out / md["guide"], out / md["timings"]
            problems = []
            cues = parse_vtt(cap_p) if cap_p.exists() else {}
            guide = guide_p.read_text(encoding="utf-8") if guide_p.exists() else ""
            shown = json.loads(tim_p.read_text(encoding="utf-8")).get("shown", []) if tim_p.exists() else []
            shown_by_id = {e.get("id"): norm(e.get("text", "")) for e in shown}
            total = len(s["steps"])
            if not cap_p.exists():
                problems.append("captions missing")
            if not guide:
                problems.append("guide missing")
            if not shown:
                problems.append("no shown-card log in timings (was the take recorded with play_take.mjs?)")
            for i, st in enumerate(s["steps"], 1):
                want = [norm(x) for x in card_lines(s, "step", st)]
                cue = [norm(x) for x in cues.get(f"step-{i:02d}", [])]
                if cue != want:
                    problems.append(f"step {i}: caption {cue} != script {want}")
                head = f"### {i}. {st['title']}"
                if head not in guide or st["explanation"] not in guide:
                    problems.append(f"step {i}: guide title/explanation differ from script")
                if shown and not all(w in shown_by_id.get(st["id"], "") for w in want):
                    problems.append(f"step {i}: on-screen card text differs from script")
                # step screenshot embedded and present
                sec = guide.split(head, 1)[1].split("\n### ", 1)[0] if head in guide else ""
                img = re.search(r"!\[[^\]]*\]\(([^)]+)\)", sec)
                if not img or not (guide_p.parent / img.group(1)).exists():
                    ok_s = False
                    shot_lines.append(f"{md['lang']}/{tag} step {i}: screenshot missing")
            for kind, cid in (("opening", "opening"), ("closing", "closing")):
                want = [norm(x) for x in card_lines(s, kind, s[kind])]
                if [norm(x) for x in cues.get(cid, [])] != want:
                    problems.append(f"{kind}: caption differs from script")
            ok_w &= not problems
            lines.append(f"{md['lang']}/{tag}: {total} steps, " + ("cards = captions = guide" if not problems else "; ".join(problems[:4])))
    if not shot_lines:
        shot_lines.append("every guide step embeds an existing step screenshot")
    return ok_w, lines, ok_s, shot_lines


def check_bugs(out):
    p = out / "BUGS.md"
    if not p.exists():
        return False, ["BUGS.md missing"]
    text = re.sub(r"<!--.*?-->", "", p.read_text(encoding="utf-8"), flags=re.S)  # template examples
    entries = re.split(r"\n(?=## )", text)
    lines, ok, n = [], True, 0
    for e in entries:
        m = re.match(r"## (BUG-\d+)", e)
        if not m:
            continue
        n += 1
        st = re.search(r"\*\*Status:\*\*\s*([^\n]+)", e)
        status = norm(st.group(1)).lower() if st else "missing"
        reason = re.search(r"\*\*(Blocked reason|Reason):\*\*\s*([^\n]+)", e)
        verified = re.search(r"\*\*Verification:\*\*\s*([^\n]+)", e)
        if status.startswith("fixed") and verified and norm(verified.group(1)).lower() not in EMPTY:
            res = "fixed-verified"
        elif status.startswith("blocked") and reason and norm(reason.group(2)).lower() not in EMPTY:
            res = "blocked-with-reason"
        else:
            res = f"OPEN ({status})"
            ok = False
        lines.append(f"{m.group(1)}: {res}")
    lines.insert(0, f"{n} entries, {sum('OPEN' in l for l in lines)} open")
    return ok, lines


def check_coverage(out):
    p = out / "COVERAGE.md"
    if not p.exists():
        return False, ["COVERAGE.md missing"]
    text = re.sub(r"<!--.*?-->", "", p.read_text(encoding="utf-8"), flags=re.S)  # template examples
    rows = [l for l in text.splitlines() if l.startswith("|")]
    if len(rows) < 3:
        return False, ["COVERAGE.md has no table rows"]
    head = [norm(c).lower() for c in rows[0].strip("|").split("|")]
    need = ["video", "timestamp", "route screenshot", "reason"]
    for k in need:
        if k not in head:
            return False, [f"COVERAGE.md table needs a '{k}' column; has {head}"]
    idx = {k: head.index(k) for k in need}
    bad, total = [], 0
    for r in rows[2:]:
        cells = [norm(c) for c in r.strip("|").split("|")]
        if len(cells) < len(head):
            cells += [""] * (len(head) - len(cells))
        total += 1
        link = lambda c: (re.search(r"\(([^)]+)\)", c).group(1) if re.search(r"\(([^)]+)\)", c) else c)  # noqa: E731
        vid, tsv, shot, reason = (cells[idx[k]] for k in need)
        has_reason = reason.lower() not in EMPTY
        complete = all(x.lower() not in EMPTY for x in (vid, tsv, shot)) and re.fullmatch(r"\d{1,2}:\d{2}", tsv or "") is not None
        files_ok = complete and (out / link(vid)).exists() and (out / link(shot)).exists()
        if not files_ok and not has_reason:
            bad.append(" | ".join(cells[:4]))
    lines = [f"{total} rows, {total - len(bad)} complete or with a written reason, {len(bad)} incomplete"]
    lines += [f"incomplete: {b}" for b in bad[:30]]
    return not bad, lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--langs", required=True)
    a = ap.parse_args()
    out = Path(a.out_dir)
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    langs = [x.strip() for x in a.langs.split(",") if x.strip()]
    ok_c, lc, ok_h, lh = check_counts_hashes(out, m, langs)
    ok_w, lw, ok_s, ls = check_words_shots(out, m, langs)
    ok_b, lb = check_bugs(out)
    ok_v, lv = check_coverage(out)
    results = [
        report("counts: flows = videos = guides = captions per language", ok_c, lc),
        report("hashes: manifest sha256 = files on disk", ok_h, lh),
        report("words: cards = captions = guide steps", ok_w, lw),
        report("shots: every guide step has its step screenshot", ok_s, ls),
        report("bugs: BUGS.md has zero open entries", ok_b, lb),
        report("coverage: every row has video, timestamp, screenshot or a reason", ok_v, lv),
    ]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
