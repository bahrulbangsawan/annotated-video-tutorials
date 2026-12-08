#!/usr/bin/env python3
"""Contact sheet of an accepted-or-candidate take: one frame per card, taken
after the card has settled, tiled with the card number. Use it with
agent-browser's own --contact-sheet (which shows every visual change) to
review every take by eye before accepting it.

Reading frames does not modify the video.

  python3 contact_sheet.py --video tutorials/videos/en/03-add-user.mp4 \
      --timings tutorials/.work/timings/en/03-add-user.json \
      --out tutorials/.work/contact/en/03-add-user.png [--offset 2.2]
"""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--timings", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--offset", type=float, default=2.2, help="seconds after card start (card fully in)")
    ap.add_argument("--cols", type=int, default=3)
    a = ap.parse_args()
    t = json.loads(Path(a.timings).read_text(encoding="utf-8"))
    cards = sorted(t["cards"], key=lambda c: c["n"])
    with tempfile.TemporaryDirectory() as tmp:
        frames = []
        for c in cards:
            # Card fully in: after scroll + spotlight travel + card fade.
            at = min(c["start"] + a.offset, c["start"] + (c["end"] - c["start"]) / 2)
            f = Path(tmp) / f"{c['n']:03d}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.3f}", "-i", a.video, "-frames:v", "1",
                            "-vf", "scale=640:-2", str(f)], check=True)
            frames.append(f)
            # second frame right after the action, before the next card
            if c.get("id") not in ("opening", "closing"):
                g = Path(tmp) / f"{c['n']:03d}b.png"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(c['start'], c['end'] - 0.4):.3f}", "-i", a.video,
                                "-frames:v", "1", "-vf", "scale=640:-2", str(g)], check=True)
                frames.append(g)
        rows = math.ceil(len(frames) / a.cols)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        pattern = str(Path(tmp) / "*.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", pattern,
                        "-vf", f"tile={a.cols}x{rows}:padding=8:margin=8:color=white", "-frames:v", "1", a.out], check=True)
    print(f"wrote {a.out}: {len(frames)} frames ({len(cards)} cards; for each step: card settled, then result)")


if __name__ == "__main__":
    main()
