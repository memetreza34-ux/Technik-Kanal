"""Wiederverwendbarer Geometrie- und Kinematik-Prüfer für Wisonaut (Blender + Pure-Python).

Fängt typische CAD-/Animationsfehler zuverlässig ab:
  - Leere Bauteil-Listen (kein irreführendes PASS bei fehlender Geometrie!)
  - Falsche Skalierung und Offsets (z. B. Build123d `.scale()` Top-Level-Location-Bug)
  - Bounding-Box-Ausreißer und Weltkoordinaten-Drift
  - Unangewendete/ungleichmäßige Eltern-Kind-Skalierungen
  - Falsche Kontaktabstände **inkl. lateraler Flächen-Ausrichtung auf den Nebenachsen**
  - Unbeabsichtigte Durchdringungen mit optionaler **3D-OBB/SAT-Prüfung** für gedrehte Bauteile
  - Kausale Bewegungsreihenfolgen (z. B. Antrieb < Klinke < Kontaktarm)
  - Sprunghafte Bewegungspfade zwischen Frames (in `run_geometry_qa` und `run_sequence_qa`)

Funktioniert sowohl direkt in Blender (`extract_blender_parts`) als auch mit
reinen Python-Testfixtures (`PartBox`) ohne `bpy`-Abhängigkeit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


Vec3 = Tuple[float, float, float]
Axis = str  # "x", "y", "z"
_AXIS_IDX = {"x": 0, "y": 1, "z": 2}
_AXES = ("x", "y", "z")


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(v: Vec3) -> float:
    return (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) ** 0.5


def _normalize_vec(v: Vec3) -> Optional[Vec3]:
    n = _norm(v)
    if n < 1e-8:
        return None
    return (v[0] / n, v[1] / n, v[2] / n)


@dataclass
class PartBox:
    """Repräsentation einer evaluierten Bauteil-Bounding-Box in Weltkoordinaten.

    Optional können `obb_corners` (8 Welt-Ecken) und `obb_axes` (3 normierte
    Welt-Achsen der lokalen Orientierung) gesetzt werden, um gedrehte Bauteile
    exakt per 3D-SAT (Separating Axis Theorem) gegen AABB-Fehlalarme zu prüfen.
    """

    name: str
    min_xyz: Vec3
    max_xyz: Vec3
    scale_xyz: Vec3 = (1.0, 1.0, 1.0)
    parent: Optional[str] = None
    metadata: Dict[str, object] = field(default_factory=dict)
    obb_corners: Optional[Tuple[Vec3, ...]] = None
    obb_axes: Optional[Tuple[Vec3, Vec3, Vec3]] = None

    @property
    def center(self) -> Vec3:
        return (
            0.5 * (self.min_xyz[0] + self.max_xyz[0]),
            0.5 * (self.min_xyz[1] + self.max_xyz[1]),
            0.5 * (self.min_xyz[2] + self.max_xyz[2]),
        )

    @property
    def size(self) -> Vec3:
        return (
            self.max_xyz[0] - self.min_xyz[0],
            self.max_xyz[1] - self.min_xyz[1],
            self.max_xyz[2] - self.min_xyz[2],
        )

    @property
    def has_obb(self) -> bool:
        return bool(self.obb_corners and len(self.obb_corners) >= 8 and self.obb_axes and len(self.obb_axes) == 3)


@dataclass
class QAIssue:
    check: str
    severity: str  # "error" | "warning"
    part: str
    message: str
    value: Optional[float] = None
    threshold: Optional[float] = None

    def to_dict(self) -> Dict[str, object]:
        return {
            "check": self.check,
            "severity": self.severity,
            "part": self.part,
            "message": self.message,
            "value": self.value,
            "threshold": self.threshold,
        }


@dataclass
class QAReport:
    issues: List[QAIssue] = field(default_factory=list)
    metrics: Dict[str, object] = field(default_factory=dict)

    @property
    def errors(self) -> List[QAIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> List[QAIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0

    def to_dict(self) -> Dict[str, object]:
        return {
            "passed": self.passed,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "metrics": self.metrics,
            "issues": [i.to_dict() for i in self.issues],
        }

    def summary(self) -> str:
        status = "PASS" if self.passed else "FAIL"
        lines = [
            f"[geometry_qa] {status} (errors={len(self.errors)}, warnings={len(self.warnings)})"
        ]
        for issue in self.issues:
            lines.append(f"  - [{issue.severity.upper()}] {issue.check} ({issue.part}): {issue.message}")
        return "\n".join(lines)


def _norm_pair(a: str, b: str) -> Tuple[str, str]:
    return (a, b) if a <= b else (b, a)


def axis_gap_and_overlap(part_a: PartBox, part_b: PartBox, axis: Axis) -> float:
    """Signierter Abstand zweier AABBs auf `axis` (> 0 Luftspalt, < 0 Überlappung, 0 Kontakt)."""
    idx = _AXIS_IDX[axis.lower()]
    if part_a.max_xyz[idx] < part_b.min_xyz[idx]:
        return part_b.min_xyz[idx] - part_a.max_xyz[idx]
    if part_b.max_xyz[idx] < part_a.min_xyz[idx]:
        return part_a.min_xyz[idx] - part_b.max_xyz[idx]
    overlap = min(part_a.max_xyz[idx], part_b.max_xyz[idx]) - max(part_a.min_xyz[idx], part_b.min_xyz[idx])
    return -overlap


def box_penetration_depth(part_a: PartBox, part_b: PartBox) -> float:
    """Minimale Überlappungstiefe zweier AABBs in 3D (0.0 wenn getrennt oder nur berührend)."""
    overlaps = []
    for i in range(3):
        ov = min(part_a.max_xyz[i], part_b.max_xyz[i]) - max(part_a.min_xyz[i], part_b.min_xyz[i])
        if ov <= 0.0:
            return 0.0
        overlaps.append(ov)
    return min(overlaps)


def sat_obb_penetration(part_a: PartBox, part_b: PartBox) -> Optional[float]:
    """Exakte 3D-SAT-Überlappungstiefe zweier orientierter Bounding-Boxes (OBB).

    Liefert `None`, wenn mindestens einem Bauteil OBB-Daten fehlen, `0.0` bei
    nachgewiesener Trennung (mindestens eine Trennachse) oder die minimale
    Eindringtiefe (> 0.0) bei nachgewiesener Durchdringung.
    """
    if not (part_a.has_obb and part_b.has_obb):
        return None
    assert part_a.obb_corners is not None and part_b.obb_corners is not None
    assert part_a.obb_axes is not None and part_b.obb_axes is not None

    axes: List[Vec3] = []
    for ax in list(part_a.obb_axes) + list(part_b.obb_axes):
        n = _normalize_vec(ax)
        if n is not None:
            axes.append(n)
    for aa in part_a.obb_axes:
        for ba in part_b.obb_axes:
            c = _normalize_vec(_cross(aa, ba))
            if c is not None:
                axes.append(c)

    min_overlap: Optional[float] = None
    for axis in axes:
        proj_a = [_dot(p, axis) for p in part_a.obb_corners]
        proj_b = [_dot(p, axis) for p in part_b.obb_corners]
        ov = min(max(proj_a), max(proj_b)) - max(min(proj_a), min(proj_b))
        if ov <= 0.0:
            return 0.0
        if min_overlap is None or ov < min_overlap:
            min_overlap = ov
    return float(min_overlap or 0.0)


def check_bbox_outliers(
    parts: Sequence[PartBox],
    max_extent: float = 200.0,
    max_origin_distance: float = 250.0,
    expected_bounds: Optional[Tuple[Vec3, Vec3]] = None,
    ignore_parts: Iterable[str] = (),
) -> List[QAIssue]:
    """Prüft auf unrealistische Größen, Offsets und Ausreißer (z. B. unskalierte Locations)."""
    ignored = set(ignore_parts)
    issues: List[QAIssue] = []
    for p in parts:
        if p.name in ignored:
            continue
        sx, sy, sz = p.size
        max_dim = max(sx, sy, sz)
        if max_dim > max_extent:
            issues.append(
                QAIssue(
                    check="bbox_extent",
                    severity="error",
                    part=p.name,
                    message=f"Ausdehnung {max_dim:.3f} überschreitet Grenze {max_extent:.3f}",
                    value=round(max_dim, 4),
                    threshold=max_extent,
                )
            )
        cx, cy, cz = p.center
        dist = (cx * cx + cy * cy + cz * cz) ** 0.5
        if dist > max_origin_distance:
            issues.append(
                QAIssue(
                    check="origin_outlier",
                    severity="error",
                    part=p.name,
                    message=f"Mittelpunkt-Abstand {dist:.3f} überschreitet Grenze {max_origin_distance:.3f}",
                    value=round(dist, 4),
                    threshold=max_origin_distance,
                )
            )
        if expected_bounds is not None:
            bmin, bmax = expected_bounds
            for idx, ax in enumerate(_AXES):
                if p.min_xyz[idx] < bmin[idx] or p.max_xyz[idx] > bmax[idx]:
                    issues.append(
                        QAIssue(
                            check="expected_bounds",
                            severity="error",
                            part=p.name,
                            message=(
                                f"Achse {ax} [{p.min_xyz[idx]:.3f}, {p.max_xyz[idx]:.3f}] "
                                f"außerhalb [{bmin[idx]:.3f}, {bmax[idx]:.3f}]"
                            ),
                        )
                    )
    return issues


def check_parent_child_scale(
    parts: Sequence[PartBox],
    uniform_tol: float = 1e-3,
    min_scale: float = 0.05,
    max_scale: float = 10.0,
    ignore_parts: Iterable[str] = (),
) -> List[QAIssue]:
    """Prüft auf nicht-uniforme, extreme oder inkonsistente Skalierungen in Hierarchien."""
    ignored = set(ignore_parts)
    by_name = {p.name: p for p in parts}
    issues: List[QAIssue] = []
    for p in parts:
        if p.name in ignored:
            continue
        ax, ay, az = (abs(v) for v in p.scale_xyz)
        if min(ax, ay, az) < min_scale or max(ax, ay, az) > max_scale:
            issues.append(
                QAIssue(
                    check="scale_range",
                    severity="error",
                    part=p.name,
                    message=f"Extreme Skalierung {p.scale_xyz} außerhalb [{min_scale}, {max_scale}]",
                    value=round(max(ax, ay, az), 4),
                    threshold=max_scale,
                )
            )
        if (max(ax, ay, az) - min(ax, ay, az)) > uniform_tol:
            issues.append(
                QAIssue(
                    check="non_uniform_scale",
                    severity="warning",
                    part=p.name,
                    message=f"Nicht-uniforme Skalierung {p.scale_xyz} (kann Normalen/Fasen verzerren)",
                    value=round(max(ax, ay, az) - min(ax, ay, az), 5),
                    threshold=uniform_tol,
                )
            )
        if p.parent and p.parent in by_name:
            parent_scale = by_name[p.parent].scale_xyz
            p_abs = tuple(abs(v) for v in parent_scale)
            if (max(p_abs) - min(p_abs)) > uniform_tol:
                issues.append(
                    QAIssue(
                        check="parent_scale_inheritance",
                        severity="warning",
                        part=p.name,
                        message=(
                            f"Kind erbt nicht-uniforme Eltern-Skalierung von '{p.parent}': {parent_scale}"
                        ),
                    )
                )
    return issues


def check_contact_gap(
    part_a: PartBox,
    part_b: PartBox,
    axis: Axis = "x",
    target_gap: float = 0.0,
    tol: float = 0.15,
    lateral_tol: float = 0.0,
    check_lateral_alignment: bool = True,
) -> Tuple[float, List[QAIssue]]:
    """Prüft einen erwarteten Kontaktabstand auf `axis` **sowie** die Überdeckung der Nebenachsen."""
    ax_low = axis.lower()
    gap = axis_gap_and_overlap(part_a, part_b, ax_low)
    err = abs(gap - target_gap)
    issues: List[QAIssue] = []
    pair_name = f"{part_a.name}<->{part_b.name}"
    if err > tol:
        issues.append(
            QAIssue(
                check="contact_gap",
                severity="error",
                part=pair_name,
                message=(
                    f"Kontaktabstand auf {ax_low.upper()} ist {gap:.4f} "
                    f"(Ziel {target_gap:.4f} ± {tol:.4f})"
                ),
                value=round(gap, 4),
                threshold=tol,
            )
        )
    if check_lateral_alignment:
        for other in _AXES:
            if other == ax_low:
                continue
            lat_gap = axis_gap_and_overlap(part_a, part_b, other)
            if lat_gap > lateral_tol:
                issues.append(
                    QAIssue(
                        check="contact_lateral_miss",
                        severity="error",
                        part=pair_name,
                        message=(
                            f"Kontaktflächen verfehlen sich auf Nebenachse {other.upper()} "
                            f"um {lat_gap:.4f} (Toleranz {lateral_tol:.4f})"
                        ),
                        value=round(lat_gap, 4),
                        threshold=lateral_tol,
                    )
                )
    return gap, issues


def check_no_penetration(
    parts: Sequence[PartBox],
    tol: float = 0.05,
    allow_overlap_pairs: Iterable[Tuple[str, str]] = (),
    ignore_parts: Iterable[str] = (),
    use_obb: bool = True,
    strict_aabb: bool = True,
) -> Tuple[List[QAIssue], int]:
    """Prüft paarweise auf unbeabsichtigte 3D-Durchdringungen.

    Liefert `(issues, aabb_false_positives_cleared)`.
    Mit `use_obb=True` wird bei AABB-Treffern (z. B. gedrehte Klinken) per 3D-SAT
    zwischen möglicher AABB-Überschneidung und nachgewiesener Durchdringung unterschieden.
    """
    ignored = set(ignore_parts)
    allowed = {_norm_pair(a, b) for a, b in allow_overlap_pairs}
    active = [p for p in parts if p.name not in ignored]
    issues: List[QAIssue] = []
    cleared = 0
    for i in range(len(active)):
        for j in range(i + 1, len(active)):
            pa, pb = active[i], active[j]
            if _norm_pair(pa.name, pb.name) in allowed:
                continue
            aabb_depth = box_penetration_depth(pa, pb)
            if aabb_depth <= tol:
                continue
            if use_obb and pa.has_obb and pb.has_obb:
                obb_depth = sat_obb_penetration(pa, pb)
                if obb_depth is not None and obb_depth <= tol:
                    cleared += 1
                    continue
                if obb_depth is not None:
                    issues.append(
                        QAIssue(
                            check="penetration",
                            severity="error",
                            part=f"{pa.name}<->{pb.name}",
                            message=f"Nachgewiesene OBB/SAT-Durchdringung um {obb_depth:.4f} (Toleranz {tol:.4f})",
                            value=round(obb_depth, 4),
                            threshold=tol,
                        )
                    )
                    continue
            sev = "error" if strict_aabb else "warning"
            issues.append(
                QAIssue(
                    check="penetration" if strict_aabb else "penetration_possible",
                    severity=sev,
                    part=f"{pa.name}<->{pb.name}",
                    message=f"Unbeabsichtigte AABB-Durchdringung um {aabb_depth:.4f} (Toleranz {tol:.4f})",
                    value=round(aabb_depth, 4),
                    threshold=tol,
                )
            )
    return issues, cleared


def check_causal_sequence(
    event_frames: Dict[str, int],
    required_order: Sequence[str],
    min_gap_frames: int = 1,
) -> List[QAIssue]:
    """Prüft, ob mechanische/physikalische Auslöse-Events kausal aufeinander folgen."""
    issues: List[QAIssue] = []
    for name in required_order:
        if name not in event_frames:
            issues.append(
                QAIssue(
                    check="causal_sequence",
                    severity="error",
                    part=name,
                    message=f"Pflicht-Event '{name}' fehlt in event_frames",
                )
            )
    if issues:
        return issues
    for prev_name, next_name in zip(required_order, required_order[1:]):
        delta = event_frames[next_name] - event_frames[prev_name]
        if delta < min_gap_frames:
            issues.append(
                QAIssue(
                    check="causal_sequence",
                    severity="error",
                    part=f"{prev_name}->{next_name}",
                    message=(
                        f"'{next_name}' (F{event_frames[next_name]}) startet nicht mind. {min_gap_frames} "
                        f"Frame(s) nach '{prev_name}' (F{event_frames[prev_name]})"
                    ),
                    value=float(delta),
                    threshold=float(min_gap_frames),
                )
            )
    return issues


def check_motion_path_jumps(
    part_name: str,
    positions_by_frame: Dict[int, Vec3],
    max_step: float,
    ignore_frames: Iterable[int] = (),
) -> List[QAIssue]:
    """Prüft einen Bewegungspfad auf unnatürliche Positionssprünge zwischen Frames."""
    ignored = set(ignore_frames)
    frames = sorted(positions_by_frame.keys())
    issues: List[QAIssue] = []
    for f0, f1 in zip(frames, frames[1:]):
        if f1 in ignored:
            continue
        p0, p1 = positions_by_frame[f0], positions_by_frame[f1]
        step = sum((a - b) ** 2 for a, b in zip(p1, p0)) ** 0.5
        if step > max_step:
            issues.append(
                QAIssue(
                    check="motion_jump",
                    severity="error",
                    part=part_name,
                    message=f"Sprung von {step:.4f} zwischen F{f0} und F{f1} (Limit {max_step:.4f})",
                    value=round(step, 4),
                    threshold=max_step,
                )
            )
    return issues


def extract_blender_parts(
    obj_names: Optional[Iterable[str]] = None,
    depsgraph=None,
    scale_factor: float = 1.0,
) -> List[PartBox]:
    """Liest evaluierte Welt-AABBs **und** OBB-Ecken/Achsen direkt aus Blender (`bpy`)."""
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore

    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    name_filter = set(obj_names) if obj_names is not None else None
    parts: List[PartBox] = []
    for obj in bpy.data.objects:
        if obj.type not in {"MESH", "CURVE"}:
            continue
        if name_filter is not None and obj.name not in name_filter:
            continue
        ev = obj.evaluated_get(depsgraph)
        corners_v = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
        xs = [c.x * scale_factor for c in corners_v]
        ys = [c.y * scale_factor for c in corners_v]
        zs = [c.z * scale_factor for c in corners_v]
        obb_corners = tuple(
            (float(c.x * scale_factor), float(c.y * scale_factor), float(c.z * scale_factor))
            for c in corners_v
        )
        m3 = ev.matrix_world.to_3x3()
        raw_axes = []
        for col_idx in range(3):
            col = m3.col[col_idx]
            n = _normalize_vec((float(col.x), float(col.y), float(col.z)))
            if n is not None:
                raw_axes.append(n)
        obb_axes = tuple(raw_axes) if len(raw_axes) == 3 else None
        ws = ev.matrix_world.to_scale()
        parts.append(
            PartBox(
                name=obj.name,
                min_xyz=(min(xs), min(ys), min(zs)),
                max_xyz=(max(xs), max(ys), max(zs)),
                scale_xyz=(float(ws.x), float(ws.y), float(ws.z)),
                parent=obj.parent.name if obj.parent else None,
                obb_corners=obb_corners,
                obb_axes=obb_axes,  # type: ignore[arg-type]
            )
        )
    return parts


def run_geometry_qa(parts: Sequence[PartBox], config: Optional[Dict[str, object]] = None) -> QAReport:
    """Führt konfigurierbare Geometrie- und Kinematik-Prüfungen gebündelt aus."""
    cfg = config or {}
    report = QAReport()
    report.metrics["part_count"] = len(parts)
    if not parts and not bool(cfg.get("allow_empty", False)):
        report.issues.append(
            QAIssue(
                check="empty_scene",
                severity="error",
                part="*",
                message="Keine Bauteile zur Prüfung übergeben – leere Prüfung liefert kein PASS",
            )
        )
        return report

    by_name = {p.name: p for p in parts}

    report.issues.extend(
        check_bbox_outliers(
            parts,
            max_extent=float(cfg.get("max_extent", 200.0)),
            max_origin_distance=float(cfg.get("max_origin_distance", 250.0)),
            expected_bounds=cfg.get("expected_bounds"),  # type: ignore[arg-type]
            ignore_parts=cfg.get("ignore_parts", ()),  # type: ignore[arg-type]
        )
    )
    report.issues.extend(
        check_parent_child_scale(
            parts,
            uniform_tol=float(cfg.get("scale_uniform_tol", 1e-3)),
            min_scale=float(cfg.get("min_scale", 0.05)),
            max_scale=float(cfg.get("max_scale", 10.0)),
            ignore_parts=cfg.get("ignore_parts", ()),  # type: ignore[arg-type]
        )
    )
    pen_issues, cleared_fp = check_no_penetration(
        parts,
        tol=float(cfg.get("penetration_tol", 0.05)),
        allow_overlap_pairs=cfg.get("allow_overlap_pairs", ()),  # type: ignore[arg-type]
        ignore_parts=cfg.get("ignore_parts", ()),  # type: ignore[arg-type]
        use_obb=bool(cfg.get("use_obb", True)),
        strict_aabb=bool(cfg.get("strict_aabb", True)),
    )
    report.issues.extend(pen_issues)
    report.metrics["aabb_false_positives_cleared"] = cleared_fp

    for spec in cfg.get("contacts", ()):  # type: ignore[union-attr]
        a_name, b_name = spec["a"], spec["b"]
        if a_name in by_name and b_name in by_name:
            gap, c_issues = check_contact_gap(
                by_name[a_name],
                by_name[b_name],
                axis=spec.get("axis", "x"),
                target_gap=float(spec.get("target_gap", 0.0)),
                tol=float(spec.get("tol", 0.15)),
                lateral_tol=float(spec.get("lateral_tol", 0.0)),
                check_lateral_alignment=bool(spec.get("check_lateral_alignment", True)),
            )
            report.metrics[f"gap:{a_name}<->{b_name}:{spec.get('axis', 'x')}"] = round(gap, 4)
            report.issues.extend(c_issues)
        else:
            report.issues.append(
                QAIssue(
                    check="contact_gap",
                    severity="error",
                    part=f"{a_name}<->{b_name}",
                    message="Mindestens eines der Kontakt-Bauteile fehlt",
                )
            )
    if "causal_events" in cfg and "causal_order" in cfg:
        report.issues.extend(
            check_causal_sequence(
                cfg["causal_events"],  # type: ignore[arg-type]
                cfg["causal_order"],  # type: ignore[arg-type]
                min_gap_frames=int(cfg.get("min_gap_frames", 1)),
            )
        )
    # Konfigurierbare Bewegungspfadprüfungen direkt im zentralen Runner
    motion_cfg = cfg.get("motion_paths") or {}
    for part_name, spec in motion_cfg.items():  # type: ignore[union-attr]
        positions = spec.get("positions", {})
        if not positions:
            report.issues.append(
                QAIssue(
                    check="motion_jump",
                    severity="error",
                    part=str(part_name),
                    message="Bewegungspfad enthält keine Positionsdaten",
                )
            )
            continue
        report.issues.extend(
            check_motion_path_jumps(
                part_name=str(part_name),
                positions_by_frame={int(k): tuple(v) for k, v in positions.items()},  # type: ignore[misc]
                max_step=float(spec.get("max_step", 1.0)),
                ignore_frames=spec.get("ignore_frames", ()),
            )
        )
    return report


def run_sequence_qa(
    frames_parts: Dict[int, Sequence[PartBox]],
    config: Optional[Dict[str, object]] = None,
    max_step_per_frame: Optional[float] = None,
) -> QAReport:
    """Prüft eine ganze Frame-Sequenz (nicht nur einzelne Standbilder!) inkl. Trajektorien,
    Frame-Lücken und unbemerkt verschwundener Bauteile."""
    cfg = dict(config or {})
    report = QAReport()
    if not frames_parts:
        report.issues.append(
            QAIssue(
                check="empty_sequence",
                severity="error",
                part="*",
                message="Keine Frames zur Sequenzprüfung übergeben",
            )
        )
        return report

    sorted_frames = sorted(frames_parts.keys())
    report.metrics["frame_count"] = len(sorted_frames)
    report.metrics["frame_range"] = [sorted_frames[0], sorted_frames[-1]]

    # 1. Fehlende Frames erkennen (sofern nicht explizit erlaubt)
    if not bool(cfg.get("allow_frame_gaps", False)):
        expected_range = range(
            int(cfg.get("expected_start_frame", sorted_frames[0])),
            int(cfg.get("expected_end_frame", sorted_frames[-1])) + 1,
        )
        present = set(sorted_frames)
        missing = [f for f in expected_range if f not in present]
        if missing:
            report.metrics["missing_frames"] = missing
            for mf in missing:
                report.issues.append(
                    QAIssue(
                        check="missing_frame",
                        severity="error",
                        part=f"F{mf}",
                        message=f"Frame F{mf} fehlt in der Sequenz",
                    )
                )

    allow_dynamic = set(cfg.get("allow_dynamic_parts", ())) | set(cfg.get("allow_disappear_parts", ()))
    trajectories: Dict[str, Dict[int, Vec3]] = {}
    total_cleared = 0
    prev_names: Optional[set[str]] = None

    for f_num in sorted_frames:
        parts = frames_parts[f_num]
        cur_names = {p.name for p in parts}
        # 2. Unbemerkt verschwundene Bauteile zwischen Frames erkennen
        if prev_names is not None:
            disappeared = sorted(n for n in (prev_names - cur_names) if n not in allow_dynamic)
            for name in disappeared:
                report.issues.append(
                    QAIssue(
                        check="part_disappeared",
                        severity="error",
                        part=f"F{f_num}:{name}",
                        message=f"Bauteil '{name}' ist in Frame F{f_num} ohne Freigabe verschwunden",
                    )
                )
        prev_names = cur_names

        for p in parts:
            trajectories.setdefault(p.name, {})[f_num] = p.center
        frame_cfg = dict(cfg)
        frame_cfg.pop("motion_paths", None)
        if f_num != sorted_frames[0]:
            frame_cfg.pop("contacts", None)
        f_rep = run_geometry_qa(parts, frame_cfg)
        total_cleared += int(f_rep.metrics.get("aabb_false_positives_cleared", 0))
        for iss in f_rep.issues:
            report.issues.append(
                QAIssue(
                    check=iss.check,
                    severity=iss.severity,
                    part=f"F{f_num}:{iss.part}",
                    message=iss.message,
                    value=iss.value,
                    threshold=iss.threshold,
                )
            )

    report.metrics["aabb_false_positives_cleared"] = total_cleared
    if max_step_per_frame is not None:
        for p_name, pos_map in trajectories.items():
            report.issues.extend(
                check_motion_path_jumps(p_name, pos_map, max_step=float(max_step_per_frame))
            )
    return report
