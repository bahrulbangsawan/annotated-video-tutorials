#!/usr/bin/env python3
"""Write captions/<lang>/NN-slug.vtt from the step script and the accepted
take's real timings (written by play_take.mjs).

One cue per card: the opening card, every numbered step, the closing card.
Cue text is the card's own text, word for word.

  python3 make_vtt.py --script tutorials/scripts/03-add-user.en.json \
      --timings tutorials/.work/timings/en/03-add-user.json \
      --out tutorials/captions/en/03-add-user.vtt
"""
import argparse
import json
from pathlib import Path


def ts(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int(sec % 3600 // 60)
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def card_lines(script, kind, card, n=None, total=None):
    """The exact text the overlay shows, line by line (same rules as play_take)."""
    L = script.get("labels", {})
    if kind == "opening":
        lines = [card["title"]]
        if card.get("explanation"):
            lines.append(card["explanation"])
        if card.get("audience"):
            lines.append(f"{L.get('audience', 'For:')} {card['audience']}")
        if card.get("prepare"):
            lines.append(f"{L.get('prepare', 'You need:')} {card['prepare']}")
        return lines
    if kind == "closing":
        lines = [card["title"], card.get("summary") or card.get("explanation", "")]
        if card.get("next"):
            lines.append(f"{L.get('next', 'Next:')} {card['next']}")
        return [x for x in lines if x]
    return [card["title"], card["explanation"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--timings", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    s = json.loads(Path(a.script).read_text(encoding="utf-8"))
    t = json.loads(Path(a.timings).read_text(encoding="utf-8"))
    if t.get("status") != "ok":
        raise SystemExit(f"timings are from a failed take ({t.get('failure')}); captions only come from an accepted take")
    cards = sorted(t["cards"], key=lambda c: c["n"])
    total = len(s["steps"])
    if len(cards) != total + 2:
        raise SystemExit(f"timings have {len(cards)} cards, script needs {total + 2}")
    end_of_video = t.get("duration") or cards[-1]["end"]
    out = ["WEBVTT", ""]
    for i, c in enumerate(cards):
        start = c["start"]
        end = cards[i + 1]["start"] if i + 1 < len(cards) else end_of_video
        if c["n"] == 0:
            lines = card_lines(s, "opening", s["opening"])
            cid = "opening"
        elif c["n"] == total + 1:
            lines = card_lines(s, "closing", s["closing"])
            cid = "closing"
        else:
            st = s["steps"][c["n"] - 1]
            lines = card_lines(s, "step", st)
            cid = f"step-{c['n']:02d}"
        out += [cid, f"{ts(start)} --> {ts(end)}", *lines, ""]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {a.out} ({len(cards)} cues)")


if __name__ == "__main__":
    main()
