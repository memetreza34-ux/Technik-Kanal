"""
storyboard_bridge.py – Schlanke Brücke zwischen storyboard.json, Blender-Szenen und compose.py.
Erlaubt es, Szenen-Zeitfenster, Animations-Events und zeitgesteuerte Sound-Events
direkt aus derselben storyboard.json zu lesen (100 % abwärtskompatibel).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def load_storyboard(path: str | os.PathLike) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list):
        raise ValueError(f"Ungültiges Storyboard: {path}")
    return data


def compute_scene_windows(sb: dict[str, Any]) -> dict[str, tuple[float, float]]:
    """Liefert {scene_id: (start_sec, end_sec)} in fortlaufender Reihenfolge."""
    windows: dict[str, tuple[float, float]] = {}
    t = 0.0
    for sc in sb.get("scenes", []):
        dur = float(sc.get("duration", 0.0))
        sid = str(sc.get("scene_id", ""))
        windows[sid] = (round(t, 3), round(t + dur, 3))
        t += dur
    return windows


def total_duration(sb: dict[str, Any]) -> float:
    return round(sum(float(sc.get("duration", 0.0)) for sc in sb.get("scenes", [])), 3)


def extract_compose_sfx(sb: dict[str, Any], repo_root: str | os.PathLike) -> list[dict[str, Any]]:
    """
    Wandelt storyboard.json `sound_events` in das compose.py `sfx`-Array um.
    Wenn `absolute_t` gesetzt ist, wird es direkt genutzt; sonst `scene_start + t`.
    """
    root = Path(repo_root)
    sfx_list: list[dict[str, Any]] = []
    t = 0.0
    for sc in sb.get("scenes", []):
        dur = float(sc.get("duration", 0.0))
        for se in sc.get("sound_events", []):
            sfx_name = se.get("sfx")
            if not sfx_name:
                continue
            abs_t = float(se["absolute_t"]) if "absolute_t" in se and se["absolute_t"] is not None else t + float(se.get("t", 0.0))
            rel = sfx_name if sfx_name.startswith("public/sfx/") else os.path.join("public", "sfx", sfx_name)
            sfx_list.append({
                "t": round(abs_t, 3),
                "path": str(root / rel),
                "volume": float(se.get("volume", 0.25)),
                "event": str(se.get("event", sc.get("scene_id", ""))),
            })
        t += dur
    sfx_list.sort(key=lambda x: x["t"])
    return sfx_list
