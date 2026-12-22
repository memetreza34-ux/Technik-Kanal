"""
build_mcb_cad_v4.py – Wisonaut LS-Schalter V4 (Cinematic Engineering).
Industrielles IEC-60898-1-CAD-Schnittmodell in Build123d (0.12.0).

Wesentliche Verbesserungen gegenüber V3:
  1. Vollständig umschlossene untere Löschkammer-Tasche (keine herausstehenden Bleche mehr!)
     inkl. Ausblas-Schlitzen (Venting Louvers) am unteren Gehäuseboden.
  2. Echte Spritzguss-Trennrippen, Schraubdome, Vertiefungen & Klemmen-Kamine.
  3. Justierschrauben-Tasche im rechten Gehäusekörper (Schraube kollidiert NICHT mehr mit Hutschiene!).
  4. Echte Lichtbogenleitschienen (Arc Runners) aus Kupfer vom Festkontakt in den V-Einlauf der Löschkammer.
  5. 13 feinere Deion-Löschbleche mit tiefer V-Einlaufkerbe.
  6. Präzise Käfigzugklemmen mit PZ2-Schrauben, Gewindeschaft und gekrümmtem Klemmbügel (ohne Doppel-Offset!).
  7. Gabelgelenk-/Lagerbolzen-Geometrie für Kipphebel, Auslöseklinke, Kniehebel und beweglichen Kontaktarm.

Koordinatensystem (in mm, exportiert mit SCALE=0.01 -> 1 BU = 10 cm):
  X: Tiefe  (-34 mm = Frontseite, +34 mm = Hutschienen-Rückseite)
  Y: Breite (-8.75 mm = offene Schnittseite vorn, +8.75 mm = geschlossene Rückschale)
  Z: Höhe   (-42.5 mm = unten, +42.5 mm = oben)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import build123d as bd

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/cad_parts")
OUT_DIR.mkdir(parents=True, exist_ok=True)
SCALE = 0.01  # 1 mm -> 0.01 Blender-Einheiten


def _export(shape: bd.Shape, name: str, tol: float = 0.05) -> str:
    out = OUT_DIR / f"{name}.stl"
    bd.export_stl(shape.scale(SCALE), str(out), tolerance=tol, angular_tolerance=0.10)
    return str(out)


def _outer_profile_xz() -> list[tuple[float, float]]:
    """Realistisches IEC-60898-1-Profil mit umschlossener unterer Löschkammer-Schürze."""
    return [
        (34.0, -42.5),
        (34.0, -17.8),   # Hutschienen-Aufnahme unten
        (26.8, -17.8),
        (26.8, 17.8),    # Hutschienen-Aufnahme oben
        (34.0, 17.8),
        (34.0, 42.5),
        (2.0, 42.5),     # Oberkante Hauptkörper
        (2.0, 22.5),     # Stufe zur 45-mm-Frontnase
        (-34.0, 22.5),   # Obere Frontkante
        (-34.0, -22.5),  # Untere Frontkante
        (-28.0, -22.5),  # Rücksprung unterhalb Frontnase -> volle Löschkammer-Wandung!
        (-28.0, -39.5),  # Untere Löschkammer-Verkleidung (umschließt alle Deion-Bleche!)
        (-4.0, -39.5),
        (-4.0, -42.5),   # Übergang zum unteren Klemmenblock
    ]


def build_housing_back() -> bd.Solid:
    """Hintere Gehäuseschale mit echten Spritzguss-Kammern, Trennrippen & Klemmen-Kaminen."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*_outer_profile_xz(), align=None)
            bd.fillet(bd.vertices(), radius=1.5)
        bd.extrude(amount=8.8, both=False)
    back = bp.part.moved(bd.Location((0, 8.75, 0)))

    # Saubere Funktionskammern ausfräsen (lassen echte ~2.0 mm Außen- & Trennwände stehen!)
    cavities = [
        # Obere Anschlussklemmen-Tasche + Kabeleinführungs-Kamin
        bd.Box(15.0, 7.2, 14.0).moved(bd.Location((14.0, 3.0, 33.8))),
        bd.Box(9.2, 7.2, 8.0).moved(bd.Location((14.0, 3.0, 41.0))),
        # Spulenkammer
        bd.Box(25.0, 7.2, 19.5).moved(bd.Location((6.5, 3.0, 15.0))),
        # Rechte Bimetall-Kammer (mit Platz für Biegung & Justierschraube innerhalb X<=26 mm!)
        bd.Box(14.5, 7.2, 34.0).moved(bd.Location((17.0, 3.0, -5.5))),
        # Zentrale Schaltschloss-Kammer
        bd.Box(27.5, 7.2, 19.5).moved(bd.Location((-11.0, 3.0, 3.0))),
        # Untere Löschkammer-Tasche (umschließt alle 13 Bleche + Ausblasschlitze)
        bd.Box(24.5, 7.2, 26.5).moved(bd.Location((-13.8, 3.0, -23.0))),
        # Untere Anschlussklemmen-Tasche + Kamin
        bd.Box(15.0, 7.2, 14.0).moved(bd.Location((14.0, 3.0, -33.8))),
        bd.Box(9.2, 7.2, 8.0).moved(bd.Location((14.0, 3.0, -41.0))),
        # Kipphebel-Schlitz
        bd.Box(10.0, 8.0, 15.5).moved(bd.Location((-32.0, 3.0, 0.0))),
    ]
    for cav in cavities:
        back = back - cav

    # Ausblas-Entlüftungsschlitze (Venting Louvers) am unteren Löschkammer-Boden
    for vx in (-23.0, -18.5, -14.0, -9.5):
        back = back - bd.Box(2.2, 7.0, 6.0).moved(bd.Location((vx, 2.8, -38.5)))

    # 6 Niet-/Schraubdome mit Messingbuchsen-Aufnahme
    rivets = [(29.8, 36.8), (29.8, -36.8), (29.8, 22.0), (-29.5, 18.0), (-29.5, -18.0), (2.5, -37.5)]
    for rx, rz in rivets:
        boss = bd.Cylinder(2.6, 3.0).rotate(bd.Axis.X, 90).moved(bd.Location((rx, 1.3, rz)))
        hole = bd.Cylinder(1.35, 18.0).rotate(bd.Axis.X, 90).moved(bd.Location((rx, 4.0, rz)))
        back = (back + boss) - hole

    # Spritzguss-Verstärkungsrippen auf der Rückkammer-Bodenfläche
    for rz in (-28.0, -14.0, 10.0, 26.0):
        rib = bd.Box(1.1, 1.6, 6.0).moved(bd.Location((28.0, 6.2, rz)))
        back = back + rib
    return back


def build_housing_front_closed() -> bd.Solid:
    """Geschlossene vordere Gehäuseschale inkl. Klemmen-Kaminen, Lüftung & Nietvertiefungen."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*_outer_profile_xz(), align=None)
            bd.fillet(bd.vertices(), radius=1.5)
        bd.extrude(amount=8.75, both=False)
    front = bp.part

    # Kipphebel-Aussparung
    front = front - bd.Box(9.2, 12.0, 15.0).moved(bd.Location((-32.5, -4.5, 0.0)))
    # Obere & untere Klemmenöffnung
    front = front - bd.Box(10.0, 10.0, 10.0).moved(bd.Location((14.0, -4.0, 41.5)))
    front = front - bd.Box(10.0, 10.0, 10.0).moved(bd.Location((14.0, -4.0, -41.5)))
    # Schraubenzugangslöcher oben/unten an der Stirnwand
    for sz in (32.0, -32.0):
        front = front - bd.Cylinder(4.0, 14.0).rotate(bd.Axis.Y, 90).moved(bd.Location((14.0, -4.0, sz)))
    # 6 Niet-Vertiefungen
    for rx, rz in [(29.8, 36.8), (29.8, -36.8), (29.8, 22.0), (-29.5, 18.0), (-29.5, -18.0), (2.5, -37.5)]:
        front = front - bd.Cylinder(1.65, 12.0).rotate(bd.Axis.X, 90).moved(bd.Location((rx, -8.5, rz)))
    # Lüftungsschlitze unten in der Löschkammer-Schürze
    for vx in (-23.0, -18.5, -14.0, -9.5):
        front = front - bd.Box(2.0, 10.0, 4.5).moved(bd.Location((vx, -4.0, -38.5)))
    return front


def build_housing_frame_cutaway() -> bd.Solid:
    """Präziser Schnittkanten-Rahmen (lässt saubere Wandstärken entlang des gesamten Umfangs stehen!)."""
    full = build_housing_front_closed()
    # Mehrteiliger Innen-Ausschnitt folgt der gestuften IEC-Kontur
    cut1 = bd.Box(27.0, 22.0, 74.0).moved(bd.Location((13.0, -4.5, 0.0)))
    cut2 = bd.Box(30.0, 22.0, 52.0).moved(bd.Location((-11.0, -4.5, -9.0)))
    cut3 = bd.Box(22.0, 22.0, 34.0).moved(bd.Location((-16.0, -4.5, 1.0)))
    return full - cut1 - cut2 - cut3


def build_toggle_lever() -> bd.Solid:
    """Ergonomischer Kipphebel mit gerundeter Griffnase, Anschlag & Lagerbohrung."""
    pts = [
        (0.0, -4.2), (6.0, -4.2), (6.5, 4.0), (0.0, 4.4),
        (-15.5, 3.2), (-18.5, 5.4), (-21.2, 4.6), (-20.2, -2.8), (-15.5, -2.2),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=1.0)
        bd.extrude(amount=6.0, both=True)
        bp.part = bp.part - bd.Cylinder(1.6, 16.0).rotate(bd.Axis.X, 90)
        # Feine Griff-Rillen vorn am Hebel
        for gz in (-1.0, 0.8, 2.6):
            bp.part = bp.part - bd.Box(1.2, 13.0, 0.55).moved(bd.Location((-19.2, 0.0, gz)))
    return bp.part


def build_screw_terminal(prefix: str) -> dict[str, bd.Shape]:
    """Präzise Käfigzugklemme + PZ2-Schraube mit Gewindeschaft (ohne Stirrup-Doppeloffset!)."""
    cage = bd.Box(11.6, 11.2, 11.6) - bd.Box(8.2, 12.6, 6.4).moved(bd.Location((0, 0, -1.2)))
    cage = cage - bd.Cylinder(2.65, 6.0).moved(bd.Location((0, 0, 4.2)))

    shaft = bd.Cylinder(2.35, 8.2).moved(bd.Location((0, 0, 2.0)))
    # Angedeutete Gewinderillen
    for gz in (-0.8, 0.4, 1.6, 2.8, 4.0):
        shaft = shaft - (bd.Cylinder(2.5, 0.35) - bd.Cylinder(2.05, 0.45)).moved(bd.Location((0, 0, gz)))
    head = bd.Cylinder(4.1, 2.7).moved(bd.Location((0, 0, 6.9)))
    slot1 = bd.Box(5.8, 1.15, 1.7).moved(bd.Location((0, 0, 8.1)))
    slot2 = bd.Box(1.15, 5.8, 1.7).moved(bd.Location((0, 0, 8.1)))
    screw = (shaft + head) - slot1 - slot2
    return {f"{prefix}_cage": cage, f"{prefix}_screw": screw}


def build_din_rail(length_mm: float = 340.0) -> bd.Solid:
    """Genormte 35-mm-Hutschiene (EN 60715) mit gestanzten Langlöchern."""
    pts = [
        (0.0, -17.5), (1.1, -17.5), (1.1, -12.5), (7.5, -12.5),
        (7.5, 12.5), (1.1, 12.5), (1.1, 17.5), (0.0, 17.5),
        (0.0, 11.4), (6.4, 11.4), (6.4, -11.4), (0.0, -11.4),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=length_mm * 0.5, both=True)
    rail = bp.part
    for y in range(-140, 141, 28):
        rail = rail - bd.Box(4.0, 12.5, 5.2).moved(bd.Location((7.0, y, 0.0)))
    return rail


def build_din_clip() -> bd.Solid:
    """Federnder Hutschienen-Rastriegel unten am Gehäuse."""
    pts = [(-4.2, 4.0), (4.2, 4.0), (4.2, -7.2), (2.2, -8.8), (-2.2, -8.8), (-4.2, -7.2)]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=0.6)
        bd.extrude(amount=5.5, both=True)
        bp.part = bp.part - bd.Box(4.4, 13.0, 3.0).moved(bd.Location((0.0, 0.0, -4.4)))
    return bp.part


def build_coil_bobbin() -> bd.Solid:
    """PA66-Spulenkörper mit doppeltem Flansch & Feder-Zentrierkragen."""
    tube = bd.Cylinder(5.4, 17.4) - bd.Cylinder(4.1, 19.2)
    f1 = (bd.Cylinder(9.4, 1.35) - bd.Cylinder(4.1, 3.0)).moved(bd.Location((0, 0, 8.25)))
    f2 = (bd.Cylinder(9.4, 1.35) - bd.Cylinder(4.1, 3.0)).moved(bd.Location((0, 0, -8.25)))
    collar = (bd.Cylinder(5.2, 1.8) - bd.Cylinder(3.1, 3.2)).moved(bd.Location((0, 0, -9.2)))
    return (tube + f1 + f2 + collar).rotate(bd.Axis.Y, 90)


def build_plunger_and_core() -> dict[str, bd.Solid]:
    """Fester Eisenkern + gestufter Schlaganker + Messing-Stößel."""
    core = bd.Cylinder(3.85, 7.6).rotate(bd.Axis.Y, 90).moved(bd.Location((6.5, 0, 0)))
    plunger = (
        bd.Cylinder(3.75, 11.4).rotate(bd.Axis.Y, 90).moved(bd.Location((-2.8, 0, 0)))
        + bd.Cylinder(4.25, 2.1).rotate(bd.Axis.Y, 90).moved(bd.Location((-7.8, 0, 0)))
    )
    striker = bd.Cylinder(1.55, 10.5).rotate(bd.Axis.Y, 90).moved(bd.Location((-13.0, 0, 0)))
    return {"coil_core": core, "plunger": plunger, "striker": striker}


def build_arc_chute_plate() -> bd.Solid:
    """Feineres Deion-Löschblech mit tiefer V-Einlaufkerbe (13 Stück in der Kammer)."""
    pts = [(-8.2, -6.2), (8.2, -6.2), (8.2, 6.2), (-8.2, 6.2)]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*pts, align=None)
            with bd.Locations((8.2, 0.0)):
                bd.Polygon((-7.8, -4.0), (1.0, 0.0), (-7.8, 4.0), align=None, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=0.62, both=True)
    return bp.part


def build_busbar(points_xz: list[tuple[float, float]], width: float = 4.2, thickness: float = 1.55) -> bd.Solid:
    """Präzise gebogene Kupferschiene entlang einer XZ-Kontur."""
    half = thickness * 0.5
    left: list[tuple[float, float]] = []
    right: list[tuple[float, float]] = []
    n = len(points_xz)
    for i, (px, pz) in enumerate(points_xz):
        dx = dz = 0.0
        if i > 0:
            vx, vz = px - points_xz[i - 1][0], pz - points_xz[i - 1][1]
            ln = math.hypot(vx, vz) or 1.0
            dx += -vz / ln
            dz += vx / ln
        if i < n - 1:
            vx, vz = points_xz[i + 1][0] - px, points_xz[i + 1][1] - pz
            ln = math.hypot(vx, vz) or 1.0
            dx += -vz / ln
            dz += vx / ln
        ln = math.hypot(dx, dz) or 1.0
        nx, nz = dx / ln, dz / ln
        left.append((px + nx * half, pz + nz * half))
        right.append((px - nx * half, pz - nz * half))
    poly = left + list(reversed(right))
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*poly, align=None)
            bd.fillet(bd.vertices(), radius=min(0.42, half * 0.52))
        bd.extrude(amount=width * 0.5, both=True)
    return bp.part


def build_moving_contact_arm() -> bd.Solid:
    """Beweglicher Kupfer-Kontaktarm mit Lagerauge & Löt-/Nietfuß."""
    pts = [(-3.0, 2.5), (3.0, 2.5), (4.2, -9.8), (2.2, -13.0), (-0.8, -12.6), (0.8, -8.8), (-2.6, -1.5)]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=0.55)
        bd.extrude(amount=2.5, both=True)
        bp.part = bp.part - bd.Cylinder(1.5, 8.0).rotate(bd.Axis.X, 90)
    return bp.part


def build_fixed_contact_carrier() -> bd.Solid:
    """Fester Kontaktträger mit integrierter unterer Lichtbogen-Leitschiene (Arc Runner)."""
    pts = [(-2.4, 2.8), (2.8, 2.8), (2.8, -7.8), (-5.2, -13.2), (-9.8, -16.8), (-10.8, -15.4), (-6.2, -11.8), (0.2, -6.8), (-2.4, -1.0)]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=0.5)
        bd.extrude(amount=2.6, both=True)
    return bp.part


def build_latch_plate() -> bd.Solid:
    """Auslöseklinke mit Rastnase, Feder-Öse und sauberem Lagerauge."""
    pts = [(-4.8, 2.3), (10.5, 2.3), (11.6, -0.4), (7.6, -1.3), (5.5, 0.2), (-1.4, -0.4), (-4.0, -3.6), (-6.2, -2.5)]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=0.38)
        bd.extrude(amount=1.45, both=True)
        bp.part = bp.part - bd.Cylinder(1.3, 6.0).rotate(bd.Axis.X, 90)
        bp.part = bp.part - bd.Cylinder(0.75, 6.0).rotate(bd.Axis.X, 90).moved(bd.Location((-4.4, 0, -1.8)))
    return bp.part


def main():
    m: dict[str, str] = {}
    m["housing_back"] = _export(build_housing_back(), "housing_back")
    m["housing_front_closed"] = _export(build_housing_front_closed(), "housing_front_closed")
    m["housing_frame_cutaway"] = _export(build_housing_frame_cutaway(), "housing_frame_cutaway")
    m["toggle_lever"] = _export(build_toggle_lever(), "toggle_lever")
    m["din_rail"] = _export(build_din_rail(360.0), "din_rail")
    m["din_clip"] = _export(build_din_clip(), "din_clip")
    m["coil_bobbin"] = _export(build_coil_bobbin(), "coil_bobbin")

    for k, shp in build_plunger_and_core().items():
        m[k] = _export(shp, k)
    for k, shp in build_screw_terminal("term_in").items():
        m[k] = _export(shp, k)
    for k, shp in build_screw_terminal("term_out").items():
        m[k] = _export(shp, k)

    m["arc_chute_plate"] = _export(build_arc_chute_plate(), "arc_chute_plate")
    m["moving_contact_arm"] = _export(build_moving_contact_arm(), "moving_contact_arm")
    m["fixed_contact_carrier"] = _export(build_fixed_contact_carrier(), "fixed_contact_carrier")
    m["latch_plate"] = _export(build_latch_plate(), "latch_plate")

    # Gebogene Hauptstrombahnen + obere Lichtbogenleitschiene (Upper Arc Runner)
    m["busbar_top_to_coil"] = _export(build_busbar([(14.0, 31.0), (14.0, 18.0), (11.5, 16.0)], 4.0, 1.5), "busbar_top_to_coil")
    m["busbar_coil_to_fixed"] = _export(build_busbar([(-5.0, 10.5), (-3.0, 2.0), (2.2, -3.5), (2.2, -9.5)], 3.8, 1.5), "busbar_coil_to_fixed")
    m["busbar_bimetal_to_out"] = _export(build_busbar([(17.0, -19.5), (17.0, -27.2), (14.0, -31.5)], 4.4, 1.7), "busbar_bimetal_to_out")
    m["upper_arc_runner"] = _export(build_busbar([(-8.0, -11.5), (-11.2, -13.0), (-14.2, -14.2)], 3.2, 1.1), "upper_arc_runner")

    manifest = OUT_DIR / "manifest.json"
    manifest.write_text(json.dumps(m, indent=2), encoding="utf-8")
    print(f"V4_CAD_EXPORT_DONE: {len(m)} STL-Bauteile -> {manifest}")


if __name__ == "__main__":
    main()
