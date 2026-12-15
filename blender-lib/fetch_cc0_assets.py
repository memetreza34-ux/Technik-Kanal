#!/usr/bin/env python3
"""Lädt kostenlose CC0-Studio-HDRIs und PBR-Texturen von Poly Haven auf die T7-SSD.

Nutzung:
  python3 blender-lib/fetch_cc0_assets.py
"""

import json
import urllib.request
from pathlib import Path

BASE = Path("/Volumes/T7/Technik-Ausgaben/blender-lib/assets")
HDRIS = ("studio_small_09", "brown_photostudio_02", "warm_restaurant_night", "kloppenheim_02")
PBRS = (
    "metal_plate",
    "bi_stretch",
    "american_walnut_veneer",
    "brown_leather",
    "concrete_floor_worn_001",
    "oak_veneer_01",
    "plastered_wall_02",
)


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "WisonautBlenderLib/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 1000:
        print(f"Vorhanden: {dest}")
        return
    req = urllib.request.Request(url, headers={"User-Agent": "WisonautBlenderLib/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        dest.write_bytes(r.read())
    print(f"Geladen: {dest} ({dest.stat().st_size // 1024} KB)")


def main() -> None:
    (BASE / "hdri").mkdir(parents=True, exist_ok=True)
    (BASE / "pbr").mkdir(parents=True, exist_ok=True)

    for hid in HDRIS:
        files = fetch_json(f"https://api.polyhaven.com/files/{hid}")
        hdr_info = files["hdri"]["2k"].get("hdr") or files["hdri"]["2k"].get("exr")
        ext = "hdr" if "hdr" in files["hdri"]["2k"] else "exr"
        download(hdr_info["url"], BASE / "hdri" / f"{hid}_2k.{ext}")

    for tid in PBRS:
        files = fetch_json(f"https://api.polyhaven.com/files/{tid}")
        tdir = BASE / "pbr" / tid
        tdir.mkdir(parents=True, exist_ok=True)
        for map_key, out_name in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
            if map_key in files and "1k" in files[map_key]:
                fmt = "jpg" if "jpg" in files[map_key]["1k"] else list(files[map_key]["1k"].keys())[0]
                download(files[map_key]["1k"][fmt]["url"], tdir / f"{out_name}.{fmt}")

    print("✓ Alle CC0-Assets bereit unter:", BASE)


if __name__ == "__main__":
    main()
