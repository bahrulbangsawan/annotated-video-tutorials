#!/usr/bin/env python3
"""Write guides/<lang>/NN-slug.md from the step script, the accepted take's
timings and the manifest. Step numbers, titles and explanations are copied
from the script, so guide, cards and captions match word for word.

  python3 make_guide.py --out-dir tutorials --script tutorials/scripts/03-add-user.en.json \
      --timings tutorials/.work/timings/en/03-add-user.json [--manifest tutorials/manifest.json]

Headings come from LABELS for en and id. For another language put a
"guideLabels" object in the script with the same keys, written in that language.
"""
import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

LABELS = {
    "en": {
        "audience": "Audience", "role": "Role", "version": "Flow version", "recorded": "Recorded",
        "prereq": "Before you start", "video": "Video", "captions": "Captions", "duration": "Duration",
        "narration": "Narration", "yes": "Yes", "no": "No (written explanations only)",
        "steps": "Steps", "states": "What you will see", "errors": "If something goes wrong",
        "routes": "Pages in this flow", "flowdef": "Flow definition", "screenshot": "Screenshot",
        "watch": "Watch the video", "done": "When you finish",
    },
    "id": {
        "audience": "Untuk", "role": "Peran", "version": "Versi alur", "recorded": "Direkam",
        "prereq": "Sebelum mulai", "video": "Video", "captions": "Teks", "duration": "Durasi",
        "narration": "Narasi", "yes": "Ya", "no": "Tidak (hanya penjelasan tertulis)",
        "steps": "Langkah", "states": "Yang akan Anda lihat", "errors": "Jika terjadi masalah",
        "routes": "Halaman dalam alur ini", "flowdef": "Definisi alur", "screenshot": "Tangkapan layar",
        "watch": "Tonton video", "done": "Setelah selesai",
    },
}


def mmss(sec):
    sec = int(round(sec))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def ffprobe_duration(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                             capture_output=True, text=True, check=True).stdout.strip()
        return float(out)
    except Exception:  # noqa: BLE001
        return None


def rel(target, start_dir):
    return os.path.relpath(target, start_dir).replace(os.sep, "/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True, help="OUTPUT_DIR, e.g. tutorials")
    ap.add_argument("--script", required=True)
    ap.add_argument("--timings", required=True)
    ap.add_argument("--manifest")
    ap.add_argument("--sound", choices=["on", "off"], default="off")
    a = ap.parse_args()

    root = Path(a.out_dir)
    s = json.loads(Path(a.script).read_text(encoding="utf-8"))
    t = json.loads(Path(a.timings).read_text(encoding="utf-8"))
    if t.get("status") != "ok":
        raise SystemExit("timings are from a failed take; guides only come from an accepted take")
    lang, flow = s["lang"], s["flow"]
    base = lang.split("-")[0].lower()
    L = {**LABELS["en"], **LABELS.get(base, {}), **s.get("guideLabels", {})}
    if base not in LABELS and "guideLabels" not in s:
        raise SystemExit(f"no guide headings for {lang}: add 'guideLabels' to the script in that language")

    guide = root / "guides" / lang / f"{flow}.md"
    gdir = guide.parent
    video = root / "videos" / lang / f"{flow}.mp4"
    vtt = root / "captions" / lang / f"{flow}.vtt"
    flow_base = flow[:-7] if flow.endswith("-mobile") else flow
    flow_md = root / "flows" / f"{flow_base}.md"
    shots = root / "screenshots" / "steps" / lang / flow

    version, recorded = s.get("version", "1.0.0"), datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if a.manifest and Path(a.manifest).exists():
        m = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
        for f in m.get("flows", []):
            if f.get("slug") == flow_base or f"{f.get('number', 0):02d}-{f.get('slug')}" == flow_base:
                version = f.get("version", version)
                for md in f.get("media", []):
                    if md.get("lang") == lang and md.get("video", "").endswith(f"{flow}.mp4"):
                        recorded = md.get("recordedAt", recorded)
    duration = ffprobe_duration(video) or t.get("duration") or 0
    cards = {c["n"]: c for c in t["cards"]}
    total = len(s["steps"])
    stepL = s.get("labels", {}).get("step", "Step {n} of {total}")

    out = [f"# {s['opening']['title']}", ""]
    out += [f"- **{L['audience']}:** {s['opening'].get('audience', '')}",
            f"- **{L['role']}:** {s.get('role', '')}",
            f"- **{L['version']}:** {version}",
            f"- **{L['recorded']}:** {recorded}", ""]
    out += [f"## {L['prereq']}", ""]
    prereq = [s["opening"].get("prepare")] + list(s.get("prerequisites", []))
    out += [f"- {p}" for p in prereq if p] + [""]
    out += [f"## {L['watch']}", "",
            f"- **{L['video']}:** [{video.name}]({rel(video, gdir)})",
            f"- **{L['captions']}:** [{vtt.name}]({rel(vtt, gdir)})",
            f"- **{L['duration']}:** {mmss(duration)}",
            f"- **{L['narration']}:** {L['yes'] if a.sound == 'on' else L['no']}", ""]
    out += [f"## {L['steps']}", ""]
    for i, st in enumerate(s["steps"], 1):
        c = cards.get(i, {})
        counter = stepL.replace("{n}", str(i)).replace("{total}", str(total))
        out += [f"### {i}. {st['title']}", "",
                f"`{mmss(c.get('start', 0))}` · {counter}", "",
                st["explanation"], ""]
        shot = c.get("screenshot")
        shot_path = Path(shot) if shot else None
        if not shot_path or not shot_path.exists():
            cand = sorted(shots.glob(f"{i:02d}-*.png"))
            shot_path = cand[0] if cand else None
        if shot_path:
            out += [f"![{L['screenshot']} {i}: {st['title']}]({rel(shot_path.resolve(), gdir.resolve())})", ""]
        else:
            out += [f"> MISSING step screenshot for step {i}", ""]
    if s.get("states"):
        out += [f"## {L['states']}", ""] + [f"- {x}" for x in s["states"]] + [""]
    if s.get("onError"):
        out += [f"## {L['errors']}", ""] + [f"- {x}" for x in s["onError"]] + [""]
    out += [f"## {L['done']}", "", s["closing"].get("summary", ""), ""]
    if s["closing"].get("next"):
        out += [s["closing"]["next"], ""]
    if s.get("routes"):
        out += [f"## {L['routes']}", ""]
        for r in s["routes"]:
            img = root / r["screenshot"] if r.get("screenshot") else None
            link = f" — [{L['screenshot']}]({rel(img, gdir)})" if img else ""
            out.append(f"- `{r['path']}`{link}")
        out.append("")
    out += [f"## {L['flowdef']}", "", f"[{flow_md.name}]({rel(flow_md, gdir)})", ""]

    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {guide}")


if __name__ == "__main__":
    main()
