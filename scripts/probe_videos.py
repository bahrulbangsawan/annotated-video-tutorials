#!/usr/bin/env python3
"""ffprobe table for every tutorial video (GOAL CHECK line 4).

  python3 probe_videos.py --out-dir tutorials --sound off
  python3 probe_videos.py --out-dir tutorials --sound on

Rules checked per file:
  - desktop takes 1920x1080, mobile takes (slug ends -mobile) 390x844
  - H.264, 30 fps (r_frame_rate and avg_frame_rate both 30/1)
  - SOUND=off: 0 audio streams
  - SOUND=on: NN-slug.silent.mp4 has 0 audio streams; NN-slug.mp4 has exactly 1,
    its video stream hash equals the silent take's, and durations match
Exit 0 when every row passes.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

SIZES = {"desktop": (1920, 1080), "mobile": (390, 844)}


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def video_md5(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"],
                         capture_output=True, text=True, check=True).stdout.strip()
    return out.replace("MD5=", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--sound", choices=["on", "off"], required=True)
    a = ap.parse_args()
    vids = sorted(Path(a.out_dir, "videos").glob("*/*.mp4"))
    if not vids:
        print("FAIL no videos found under", Path(a.out_dir, "videos"))
        sys.exit(1)
    hdr = f"{'file':<58} {'size':>9} {'codec':<6} {'fps':<7} {'audio':>5} {'dur(s)':>7}  result"
    print(hdr)
    print("-" * len(hdr))
    bad = 0
    for v in vids:
        info = probe(v)
        vs = [s for s in info["streams"] if s["codec_type"] == "video"]
        aus = [s for s in info["streams"] if s["codec_type"] == "audio"]
        problems = []
        if len(vs) != 1:
            problems.append(f"{len(vs)} video streams")
            vs = vs or [{}]
        s0 = vs[0]
        name = v.name
        silent = name.endswith(".silent.mp4")
        stem = name[: -len(".silent.mp4")] if silent else name[: -len(".mp4")]
        vp = "mobile" if stem.endswith("-mobile") else "desktop"
        w, h = s0.get("width"), s0.get("height")
        if (w, h) != SIZES[vp]:
            problems.append(f"{w}x{h} != {SIZES[vp][0]}x{SIZES[vp][1]} ({vp})")
        if s0.get("codec_name") != "h264":
            problems.append(f"codec {s0.get('codec_name')}")
        fps = s0.get("r_frame_rate")
        if fps != "30/1" or s0.get("avg_frame_rate") not in ("30/1",):
            problems.append(f"fps r={fps} avg={s0.get('avg_frame_rate')}")
        want_audio = 0 if (a.sound == "off" or silent) else 1
        if len(aus) != want_audio:
            problems.append(f"{len(aus)} audio streams, want {want_audio}")
        if a.sound == "on" and not silent:
            twin = v.with_name(stem + ".silent.mp4")
            if not twin.exists():
                problems.append("missing .silent.mp4 twin")
            else:
                if video_md5(v) != video_md5(twin):
                    problems.append("video stream hash differs from silent take")
                d1 = float(s0.get("duration") or info["format"]["duration"])
                d2 = float(probe(twin)["format"]["duration"])
                if abs(d1 - d2) > 0.05:
                    problems.append(f"duration {d1:.2f} != silent {d2:.2f}")
        if a.sound == "off" and silent:
            problems.append(".silent.mp4 exists but SOUND=off")
        dur = float(info["format"].get("duration", 0))
        rel = f"{v.parent.name}/{name}"
        res = "PASS" if not problems else "FAIL " + "; ".join(problems)
        bad += bool(problems)
        print(f"{rel:<58} {f'{w}x{h}':>9} {s0.get('codec_name', '?'):<6} {fps or '?':<7} {len(aus):>5} {dur:>7.1f}  {res}")
    print(f"\n{len(vids) - bad}/{len(vids)} videos pass")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
