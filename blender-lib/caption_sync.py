#!/usr/bin/env python3
"""Liest aus captions.json exakte Sekunden- und Frame-Zeitstempel für Schlüsselwörter.

Beispiel:
  python3 caption_sync.py shorts/2026-11-28_wirbelstrombremse/audio/captions.json 30 \
    hook:ICE bremsscheibe:glüht magnet:Magnetfeld gegenfeld:Lenz
"""

import json
import sys


def find_cues(captions_path: str, pairs: list[str], fps: int = 30) -> dict[str, dict]:
    with open(captions_path, "r", encoding="utf-8") as fh:
        words = json.load(fh)

    out = {}
    for pair in pairs:
        if ":" in pair:
            cue_id, kw = pair.split(":", 1)
        else:
            cue_id, kw = pair, pair
        kw_low = kw.lower()
        for w in words:
            txt = w.get("text", "").strip()
            if kw_low in txt.lower():
                sec = w["startMs"] / 1000.0
                out[cue_id] = {
                    "word": txt,
                    "sec": round(sec, 3),
                    "frame": int(round(sec * fps)),
                }
                break
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: caption_sync.py <captions.json> [fps] <id:keyword ...>")
        sys.exit(1)

    path = sys.argv[1]
    idx = 2
    fps = 30
    if sys.argv[idx].isdigit():
        fps = int(sys.argv[idx])
        idx += 1

    cues = find_cues(path, sys.argv[idx:], fps=fps)
    print(json.dumps(cues, ensure_ascii=False, indent=2))
