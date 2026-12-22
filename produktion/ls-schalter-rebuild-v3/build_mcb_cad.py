"""
build_mcb_cad.py – Präzise IEC-60898-1-CAD-Geometrie eines 1TE-Leitungsschutzschalters (B16)
in Build123d (0.12.0). Exportiert jedes Bauteil als sauberes, wasserdichtes STL-Mesh in
Einheiten 1 BU = 10 cm (mm * 0.01) direkt auf die externe SSD für Blender 5.2 Cycles.

Koordinatensystem (in mm, vor Skalierung * 0.01):
  X: Tiefe  (-34 mm = Frontseite, +34 mm = Hutschienen-Rückseite)
  Y: Breite (-8.75 mm = offene Schnittseite vorn, +8.75 mm = Rückschale)
  Z: Höhe   (-42.5 mm = unten, +42.5 mm = oben)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import build123d as bd

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-rebuild-v3/cad_parts")
OUT_DIR.mkdir(parents=True, exist_ok=True)
SCALE = 0.01  # 1 mm -> 0.01 Blender-Einheiten (85 mm = 0.85 BU)


def _export(shape: bd.Shape, name: str, tol: float = 0.06) -> str:
    scaled = shape.scale(SCALE)
    out = OUT_DIR / f"{name}.stl"
    bd.export_stl(scaled, str(out), tolerance=tol, angular_tolerance=0.12)
    return str(out)


def _outer_profile_xz() -> list[tuple[float, float]]:
    """Gestuftes IEC-60898-1-Standardprofil (1TE: 85 mm hoch, 68 mm tief, 45 mm Frontnase)."""
    return [
        (34.0, -42.5),
        (34.0, -17.8),   # Hutschienen-Aussparung unten
        (26.8, -17.8),
        (26.8, 17.8),    # Hutschienen-Aussparung oben
        (34.0, 17.8),
        (34.0, 42.5),
        (2.0, 42.5),     # Oberkante Hauptkörper
        (2.0, 22.5),     # Stufe zur 45-mm-Frontnase
        (-34.0, 22.5),   # Obere Frontkante
        (-34.0, -22.5),  # Untere Frontkante
        (2.0, -22.5),
        (2.0, -42.5),    # Unterkante Hauptkörper
    ]


def build_housing_back() -> bd.Solid:
    """Hintere Gehäuseschale mit echten Innenkammern, Schraubdomen & Hutschienen-Slot."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*_outer_profile_xz(), align=None)
            bd.fillet(bd.vertices(), radius=1.8)
        # Rückschale: Y von +8.75 bis +1.2 mm (7.55 mm Wandstärke + Boden)
        # Achtung: BuildSketch(Plane.XZ) extrudiert entlang -Y bei positivem amount
        bd.extrude(amount=9.0, both=False)
        bd.Location((0, 0, 0))
    back = bp.part.moved(bd.Location((0, 8.75, 0)))

    # Innenkavitäten ausfräsen (lassen echte 2.0 mm Außenwände & Trennrippen stehen!)
    cavities = [
        # Obere Spulen- & Klemmenkammer
        bd.Box(24.0, 7.6, 17.5).moved(bd.Location((8.5, 3.0, 14.5))),
        # Untere Löschkammer-Aussparung
        bd.Box(26.5, 7.6, 20.5).moved(bd.Location((-14.0, 3.0, -14.5))),
        # Rechte Bimetallkammer
        bd.Box(14.5, 7.6, 31.0).moved(bd.Location((18.0, 3.0, -6.5))),
        # Zentrale Schaltschloss-Kammer
        bd.Box(27.0, 7.6, 19.0).moved(bd.Location((-10.5, 3.0, 3.5))),
        # Obere Anschlussklemmen-Tasche
        bd.Box(14.0, 7.6, 14.0).moved(bd.Location((14.0, 3.0, 34.0))),
        # Untere Anschlussklemmen-Tasche
        bd.Box(14.0, 7.6, 14.0).moved(bd.Location((14.0, 3.0, -34.0))),
        # Kipphebel-Schlitz in der Frontnase
        bd.Box(10.0, 8.2, 16.0).moved(bd.Location((-32.0, 3.0, 0.0))),
    ]
    for cav in cavities:
        back = back - cav

    # 6 Schrauben-/Nietdome (Durchgangsbohrung Ø 2.8 mm) an realistischen Positionen
    rivets = [(29.5, 36.5), (29.5, -36.5), (29.5, 22.0), (-29.0, 18.0), (-29.0, -18.0), (6.0, -37.5)]
    for rx, rz in rivets:
        boss = bd.Cylinder(2.5, 3.0).rotate(bd.Axis.X, 90).moved(bd.Location((rx, 1.3, rz)))
        hole = bd.Cylinder(1.35, 16.0).rotate(bd.Axis.X, 90).moved(bd.Location((rx, 4.0, rz)))
        back = (back + boss) - hole
    return back


def build_housing_front_closed() -> bd.Solid:
    """Geschlossene vordere Gehäuseschale (für Produktaufnahme & Nachbar-Automaten)."""
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*_outer_profile_xz(), align=None)
            bd.fillet(bd.vertices(), radius=1.8)
        bd.extrude(amount=8.75, both=False)
    front = bp.part.moved(bd.Location((0, 0.0, 0)))

    # Kipphebel-Aussparung & Sichtfenster für Schaltstellungsanzeige (I/O)
    front = front - bd.Box(9.0, 12.0, 15.0).moved(bd.Location((-32.5, -4.5, 0.0)))
    # Obere & untere Klemmenöffnung
    front = front - bd.Box(10.0, 10.0, 10.0).moved(bd.Location((14.0, -4.0, 41.5)))
    front = front - bd.Box(10.0, 10.0, 10.0).moved(bd.Location((14.0, -4.0, -41.5)))
    # Schraubenzugangslöcher vorn oben/unten
    for sz in (32.0, -32.0):
        front = front - bd.Cylinder(4.0, 14.0).rotate(bd.Axis.Y, 90).moved(bd.Location((14.0, -4.0, sz)))
    # 6 Niet-Vertiefungen
    for rx, rz in [(29.5, 36.5), (29.5, -36.5), (29.5, 22.0), (-29.0, 18.0), (-29.0, -18.0), (6.0, -37.5)]:
        front = front - bd.Cylinder(1.6, 12.0).rotate(bd.Axis.X, 90).moved(bd.Location((rx, -8.5, rz)))
    return front


def build_housing_frame_cutaway() -> bd.Solid:
    """Dünner vorderer Schnittkanten-Rahmen (saubere angeschnittene Wandstärke statt nacktem Klotz)."""
    full = build_housing_front_closed()
    cut_window = bd.Box(58.0, 22.0, 74.0).moved(bd.Location((0.0, -4.5, 0.0)))
    return full - cut_window


def build_toggle_lever() -> bd.Solid:
    """Ergonomischer gebogener Kipphebel mit Griffrippe und Lagerauge (Pivot bei X=-23, Z=0)."""
    with bd.BuildPart() as bp:
        # Hebelarm im XZ-Querschnitt
        pts = [
            (0.0, -4.2), (6.0, -4.2), (6.0, 4.2), (0.0, 4.2),
            (-16.0, 3.0), (-18.5, 5.2), (-21.0, 4.6), (-20.0, -2.6),
            (-16.0, -2.2),
        ]
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=1.0)
        bd.extrude(amount=6.2, both=True)
        # Lagerbohrung Ø 3.2 mm
        hole = bd.Cylinder(1.6, 16.0).rotate(bd.Axis.X, 90)
        bp.part = bp.part - hole
    return bp.part


def build_screw_terminal(name_prefix: str) -> dict[str, bd.Shape]:
    """Präzise Käfigzugklemme aus Messing + Kreuzschlitz-/PZ2-Schraube."""
    cage_outer = bd.Box(11.5, 11.0, 11.5)
    cage_inner = bd.Box(8.0, 12.2, 6.2).moved(bd.Location((0.0, 0.0, -1.2)))
    cage = cage_outer - cage_inner
    # Obere Gewindebohrung
    cage = cage - bd.Cylinder(2.6, 6.0).moved(bd.Location((0.0, 0.0, 4.2)))

    # Schraube mit Kopf & Kreuzschlitz
    shaft = bd.Cylinder(2.35, 8.0).moved(bd.Location((0.0, 0.0, 2.0)))
    head = bd.Cylinder(4.0, 2.6).moved(bd.Location((0.0, 0.0, 6.8)))
    slot1 = bd.Box(5.6, 1.1, 1.6).moved(bd.Location((0.0, 0.0, 8.0)))
    slot2 = bd.Box(1.1, 5.6, 1.6).moved(bd.Location((0.0, 0.0, 8.0)))
    screw = (shaft + head) - slot1 - slot2

    # Stahl-Klemmbügel
    stirrup = bd.Box(7.2, 10.2, 1.2).moved(bd.Location((0.0, 0.0, 0.5)))
    return {
        f"{name_prefix}_cage": cage,
        f"{name_prefix}_screw": screw,
        f"{name_prefix}_stirrup": stirrup,
    }


def build_din_rail(length_mm: float = 280.0) -> bd.Solid:
    """Genormte 35-mm-Hutschiene (EN 60715) mit Langlöchern."""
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
    # Langlöcher entlang Y
    for y in range(-120, 121, 25):
        slot = bd.Box(4.0, 12.0, 5.2).moved(bd.Location((7.0, y, 0.0)))
        rail = rail - slot
    return rail


def build_din_clip() -> bd.Solid:
    """Federnder Hutschienen-Rastriegel unten am Gehäuse."""
    pts = [
        (-4.0, 4.0), (4.0, 4.0), (4.0, -7.5), (2.2, -9.0),
        (-2.2, -9.0), (-4.0, -7.5),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=0.6)
        bd.extrude(amount=5.5, both=True)
        hole = bd.Box(4.2, 13.0, 3.2).moved(bd.Location((0.0, 0.0, -4.5)))
        bp.part = bp.part - hole
    return bp.part


def build_coil_bobbin() -> bd.Solid:
    """Spulenkörper (PA66) mit vorderem & hinterem Flansch für die Magnetspule."""
    tube = bd.Cylinder(5.4, 17.2) - bd.Cylinder(4.1, 19.0)
    flange_a = (bd.Cylinder(9.2, 1.3) - bd.Cylinder(4.1, 3.0)).moved(bd.Location((0, 0, 8.2)))
    flange_b = (bd.Cylinder(9.2, 1.3) - bd.Cylinder(4.1, 3.0)).moved(bd.Location((0, 0, -8.2)))
    return (tube + flange_a + flange_b).rotate(bd.Axis.Y, 90)


def build_plunger_and_core() -> dict[str, bd.Solid]:
    """Gestufter Schlaganker (Stahl) + fester Eisenkern + Messing-Stößel."""
    core = bd.Cylinder(3.8, 7.5).rotate(bd.Axis.Y, 90).moved(bd.Location((6.5, 0, 0)))
    plunger_body = bd.Cylinder(3.7, 11.5).rotate(bd.Axis.Y, 90).moved(bd.Location((-2.8, 0, 0)))
    plunger_collar = bd.Cylinder(4.2, 2.0).rotate(bd.Axis.Y, 90).moved(bd.Location((-7.8, 0, 0)))
    plunger = plunger_body + plunger_collar
    striker = bd.Cylinder(1.5, 11.0).rotate(bd.Axis.Y, 90).moved(bd.Location((-13.2, 0, 0)))
    return {"coil_core": core, "plunger": plunger, "striker": striker}


def build_arc_chute_plate() -> bd.Solid:
    """Einzelnes Deion-Löschblech mit V-förmiger Einlaufkerbe (realistisches Stanzteil)."""
    pts = [
        (-9.0, -7.0), (9.0, -7.0), (9.0, 7.0), (-9.0, 7.0),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Polygon(*pts, align=None)
            # V-Kerbe zur Kontaktseite (+X)
            with bd.Locations((9.0, 0.0)):
                bd.Polygon((-7.0, -4.2), (1.0, 0.0), (-7.0, 4.2), align=None, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=0.85, both=True)
    return bp.part


def build_busbar(points_xz: list[tuple[float, float]], width: float = 4.2, thickness: float = 1.6) -> bd.Solid:
    """Gefräste/gebogene Kupferschiene (Strombahn) entlang einer XZ-Kontur."""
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
            bd.fillet(bd.vertices(), radius=min(0.45, half * 0.55))
        bd.extrude(amount=width * 0.5, both=True)
    return bp.part


def build_moving_contact_arm() -> bd.Solid:
    """Beweglicher Schaltkontaktarm aus Kupfer mit Lagerauge und Kontaktniet-Sitz (Pivot bei 0,0)."""
    pts = [
        (-3.2, 2.5), (3.0, 2.5), (4.5, -10.0), (2.2, -13.5),
        (-0.8, -13.0), (0.8, -9.2), (-2.8, -1.5),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=0.6)
        bd.extrude(amount=2.6, both=True)
        bp.part = bp.part - bd.Cylinder(1.5, 8.0).rotate(bd.Axis.X, 90)
    return bp.part


def build_fixed_contact_carrier() -> bd.Solid:
    """Fester Kontaktträger mit Kupfer-Stromschiene zur Lichtbogen-Leitschiene."""
    pts = [
        (-2.5, 2.5), (2.8, 2.5), (2.8, -8.5), (-5.5, -14.0),
        (-7.0, -12.4), (0.2, -7.2), (-2.5, -1.0),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=0.6)
        bd.extrude(amount=2.8, both=True)
    return bp.part


def build_latch_plate() -> bd.Solid:
    """Auslöseklinke / Schaltschloss-Riegel (Stahlblech-Stanzteil mit Rastnase)."""
    pts = [
        (-4.5, 2.2), (10.5, 2.2), (11.5, -0.5), (7.5, -1.2),
        (5.5, 0.2), (-1.5, -0.5), (-4.0, -3.5), (-6.0, -2.5),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            bd.Polygon(*pts, align=None)
            bd.fillet(bd.vertices(), radius=0.4)
        bd.extrude(amount=1.4, both=True)
        bp.part = bp.part - bd.Cylinder(1.3, 6.0).rotate(bd.Axis.X, 90)
    return bp.part


def main():
    manifest: dict[str, str] = {}

    manifest["housing_back"] = _export(build_housing_back(), "housing_back")
    manifest["housing_front_closed"] = _export(build_housing_front_closed(), "housing_front_closed")
    manifest["housing_frame_cutaway"] = _export(build_housing_frame_cutaway(), "housing_frame_cutaway")
    manifest["toggle_lever"] = _export(build_toggle_lever(), "toggle_lever")
    manifest["din_rail"] = _export(build_din_rail(320.0), "din_rail")
    manifest["din_clip"] = _export(build_din_clip(), "din_clip")
    manifest["coil_bobbin"] = _export(build_coil_bobbin(), "coil_bobbin")

    for k, shp in build_plunger_and_core().items():
        manifest[k] = _export(shp, k)

    for k, shp in build_screw_terminal("term_in").items():
        manifest[k] = _export(shp, k)
    for k, shp in build_screw_terminal("term_out").items():
        manifest[k] = _export(shp, k)

    manifest["arc_chute_plate"] = _export(build_arc_chute_plate(), "arc_chute_plate")
    manifest["moving_contact_arm"] = _export(build_moving_contact_arm(), "moving_contact_arm")
    manifest["fixed_contact_carrier"] = _export(build_fixed_contact_carrier(), "fixed_contact_carrier")
    manifest["latch_plate"] = _export(build_latch_plate(), "latch_plate")

    # Gebogene Hauptstrombahnen (Kupfer)
    manifest["busbar_top_to_coil"] = _export(
        build_busbar([(14.0, 31.0), (14.0, 18.0), (11.5, 16.0)], width=4.0, thickness=1.5),
        "busbar_top_to_coil",
    )
    manifest["busbar_coil_to_fixed"] = _export(
        build_busbar([(-5.0, 10.5), (-3.0, 2.0), (2.2, -3.5), (2.2, -9.5)], width=3.8, thickness=1.5),
        "busbar_coil_to_fixed",
    )
    manifest["busbar_bimetal_to_out"] = _export(
        build_busbar([(18.5, -19.5), (18.5, -27.0), (14.0, -31.5)], width=4.4, thickness=1.8),
        "busbar_bimetal_to_out",
    )

    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"CAD_EXPORT_DONE: {len(manifest)} STL-Bauteile -> {manifest_path}")


if __name__ == "__main__":
    main()
