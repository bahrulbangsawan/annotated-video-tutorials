#!/usr/bin/env python3
"""SOUND=on only. Prepare narration clips before the take, then build and mux
the narration track after it, without touching the video stream.

Clips live at OUTPUT_DIR/audio/<lang>/NN-slug/SS.wav, one per card:
00 = opening, 01..N = steps, N+1 = closing. Generating them is provider work
(read the provider's current docs first); this script only checks and places them.

  # 1. after generating clips: normalise to about -16 LUFS, reject silent or
  #    clipped clips, measure durations and write them into the step script
  narration.py prep --script tutorials/scripts/03-add-user.en.json \
      --audio-dir tutorials/audio/en/03-add-user

  # 2. record the take silently to videos/<lang>/NN-slug.silent.mp4

  # 3. place each clip at its card's real start, mux with -c:v copy, verify
  narration.py mux --script ... --timings tutorials/.work/timings/en/03-add-user.json \
      --audio-dir tutorials/audio/en/03-add-user \
      --silent tutorials/videos/en/03-add-user.silent.mp4 --out tutorials/videos/en/03-add-user.mp4
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def dur(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).stdout)


def volume(p, ss=None, t=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if t is not None:
        cmd += ["-t", f"{t:.3f}"]
    cmd += ["-i", str(p), "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True).stderr
    mean = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    peak = re.search(r"max_volume: (-?[\d.]+) dB", err)
    return (float(mean.group(1)) if mean else -99.0, float(peak.group(1)) if peak else -99.0)


def vmd5(p):
    return run(["ffmpeg", "-v", "error", "-i", str(p), "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"]).stdout.strip()


def cards(script):
    return [script["opening"], *script["steps"], script["closing"]]


def cmd_prep(a):
    sp = Path(a.script)
    s = json.loads(sp.read_text(encoding="utf-8"))
    d = Path(a.audio_dir)
    bad = 0
    for i, c in enumerate(cards(s)):
        clip = d / f"{i:02d}.wav"
        if not clip.exists() or clip.stat().st_size < 1000:
            print(f"FAIL {clip}: missing or empty")
            bad += 1
            continue
        tmp = clip.with_suffix(".norm.wav")
        run(["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
             "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(tmp)])
        shutil.move(tmp, clip)
        mean, peak = volume(clip)
        length = dur(clip)
        problems = []
        if mean < -40:
            problems.append(f"silent (mean {mean} dB)")
        if peak >= -0.1:
            problems.append(f"clipping (peak {peak} dB)")
        if length < 0.4:
            problems.append(f"too short ({length:.2f}s)")
        c["audio"] = str(Path("audio") / s["lang"] / s["flow"] / clip.name)
        c["audioDuration"] = round(length, 3)
        print(f"{'FAIL' if problems else 'PASS'} {clip.name} {length:6.2f}s mean {mean:6.1f} dB peak {peak:5.1f} dB {'; '.join(problems)}")
        bad += bool(problems)
    sp.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"durations written to {sp}")
    sys.exit(1 if bad else 0)


def cmd_mux(a):
    s = json.loads(Path(a.script).read_text(encoding="utf-8"))
    t = json.loads(Path(a.timings).read_text(encoding="utf-8"))
    if t.get("status") != "ok":
        raise SystemExit("timings come from a failed take")
    silent, out = Path(a.silent), Path(a.out)
    d = Path(a.audio_dir)
    cs = sorted(t["cards"], key=lambda c: c["n"])
    clips = [d / f"{i:02d}.wav" for i in range(len(cards(s)))]
    if len(cs) != len(clips):
        raise SystemExit(f"{len(cs)} timed cards but {len(clips)} clips")
    vdur = dur(silent)
    # Clips never overlap: each must end before the next card starts.
    for i, (c, clip) in enumerate(zip(cs, clips)):
        end = c["start"] + dur(clip)
        limit = cs[i + 1]["start"] if i + 1 < len(cs) else vdur
        if end > limit + 0.01:
            raise SystemExit(f"clip {clip.name} ({dur(clip):.2f}s) runs past the next card at {limit:.2f}s; "
                             "the take held this card too briefly. Re-record with the clip duration in the script.")
    inputs, filters = [], []
    for i, (c, clip) in enumerate(zip(cs, clips)):
        inputs += ["-i", str(clip)]
        ms = int(round(c["start"] * 1000))
        filters.append(f"[{i + 1}:a]aresample=48000,adelay={ms}:all=1[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(clips)))
    filters.append(f"{mix}amix=inputs={len(clips)}:normalize=0:dropout_transition=0,apad,atrim=0:{vdur:.3f}[nar]")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_out = Path(tmp) / out.name
        run(["ffmpeg", "-v", "error", "-y", "-i", str(silent), *inputs, "-filter_complex", ";".join(filters),
             "-map", "0:v:0", "-map", "[nar]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
             "-movflags", "+faststart", str(tmp_out)])
        shutil.move(tmp_out, out)
    # Verification
    h1, h2 = vmd5(silent), vmd5(out)
    streams = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)]).stdout)["streams"]
    n_audio = sum(1 for x in streams if x["codec_type"] == "audio")
    vd = float(next(x for x in streams if x["codec_type"] == "video").get("duration", 0))
    vd0 = float(json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(silent)]).stdout)["streams"][0].get("duration", 0))
    ok = True
    print(f"video stream md5  silent {h1}  muxed {h2}  {'IDENTICAL' if h1 == h2 else 'DIFFERENT'}")
    ok &= h1 == h2
    print(f"audio streams     {n_audio} (want 1)")
    ok &= n_audio == 1
    print(f"video duration    silent {vd0:.3f}s  muxed {vd:.3f}s")
    ok &= abs(vd - vd0) < 0.05
    for c, clip in zip(cs, clips):
        mean, _ = volume(out, ss=c["start"] + 0.05, t=max(0.3, dur(clip) - 0.1))
        audible = mean > -40
        ok &= audible
        print(f"clip {clip.name} at {c['start']:7.2f}s  mean {mean:6.1f} dB  {'audible' if audible else 'SILENT'}")
    ok &= sync_report(out, cs, clips, a.sync_out)
    print("MUX OK" if ok else "MUX FAILED")
    sys.exit(0 if ok else 1)


def onsets(p):
    """Speech onsets (s) in the muxed narration, from ffmpeg silencedetect."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-map", "0:a:0", "-af",
                          "silencedetect=noise=-45dB:d=0.25", "-f", "null", "-"], capture_output=True, text=True).stderr
    first = [0.0] if not re.search(r"silence_start: 0(\.0+)?\b", err) else []
    return first + [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]


def sync_report(out, cs, clips, sync_out=None):
    """Second-by-second proof that narration follows the spotlight.

    For each card: the voice must start within 0.20 s of the card appearing,
    finish before the step's action starts (so the viewer hears the
    instruction before seeing it done) and before the next card appears.
    """
    ons = onsets(out)
    rows, ok = [], True
    print(f"{'card':<10} {'card on':>8} {'voice on':>9} {'drift':>6} {'voice off':>10} {'action':>7} {'next card':>10}  sync")
    for i, (c, clip) in enumerate(zip(cs, clips)):
        near = [o for o in ons if c["start"] - 0.3 <= o <= c["start"] + 0.6]
        von = min(near, key=lambda o: abs(o - c["start"])) if near else None
        voff = c["start"] + dur(clip)
        action = c.get("actionAt")
        nxt = cs[i + 1]["start"] if i + 1 < len(cs) else None
        probs = []
        if von is None:
            probs.append("no voice onset")
        elif abs(von - c["start"]) > 0.20:
            probs.append(f"drift {von - c['start']:+.2f}s")
        if action is not None and voff > action + 0.05:
            probs.append("voice still talking when the action starts")
        if nxt is not None and voff > nxt:
            probs.append("voice runs into the next card")
        ok &= not probs
        row = {"card": c.get("id", c["n"]), "card_on": c["start"], "voice_on": von, "voice_off": round(voff, 3),
               "action": action, "next_card": nxt, "ok": not probs, "problems": probs}
        rows.append(row)
        f = lambda v: f"{v:.2f}" if isinstance(v, (int, float)) else "-"  # noqa: E731
        drift = f"{von - c['start']:+.2f}" if von is not None else "-"
        print(f"{str(row['card'])[:10]:<10} {f(c['start']):>8} {f(von):>9} {drift:>6} {f(voff):>10} {f(action):>7} {f(nxt):>10}  "
              + ("OK" if not probs else "FAIL " + "; ".join(probs)))
    if sync_out:
        Path(sync_out).parent.mkdir(parents=True, exist_ok=True)
        Path(sync_out).write_text(json.dumps(rows, indent=1))
    print("SYNC OK" if ok else "SYNC FAILED")
    return ok


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep")
    p.add_argument("--script", required=True)
    p.add_argument("--audio-dir", required=True)
    p = sub.add_parser("mux")
    for k in ("--script", "--timings", "--audio-dir", "--silent", "--out"):
        p.add_argument(k, required=True)
    p.add_argument("--sync-out", help="write the per-card sync table as JSON (evidence)")
    a = ap.parse_args()
    (cmd_prep if a.cmd == "prep" else cmd_mux)(a)


if __name__ == "__main__":
    main()
