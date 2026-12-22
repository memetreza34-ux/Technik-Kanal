"""Wiederverwendbarer Geometrie- und Kinematik-Prüfer für Wisonaut (Blender + Pure-Python).

Fängt typische CAD-/Animationsfehler zuverlässig ab:
  - Falsche Skalierung und Offsets (z. B. Build123d `.scale()` Top-Level-Location-Bug)
  - Bounding-Box-Ausreißer und Weltkoordinaten-Drift
  - Unangewendete/ungleichmäßige Eltern-Kind-Skalierungen
  - Falsche Kontaktabstände / ungewollte Luftspalte
  - Unbeabsichtigte Bauteil-Durchdringungen (mit konfigurierbaren Ausnahmen)
  - Kausale Bewegungsreihenfolgen (z. B. Antrieb < Klinke < Kontaktarm)
  - Sprunghafte Bewegungspfade zwischen Frames

Funktioniert sowohl direkt in Blender (`extract_blender_parts`) als auch mit
reinen Python-Testfixtures (`PartBox`) ohne `bpy`-Abhängigkeit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


Vec3 = Tuple[float, float, float]
Axis = str  # "x", "y", "z"
_AXIS_IDX = {"x": 0, "y": 1, "z": 2}


@dataclass
class PartBox:
    """Repräsentation einer evaluierten Bauteil-Bounding-Box in Weltkoordinaten."""

    name: str
    min_xyz: Vec3
    max_xyz: Vec3
    scale_xyz: Vec3 = (1.0, 1.0, 1.0)
    parent: Optional[str] = None
    metadata: Dict[str, object] = field(default_factory=dict)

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
    """Minimale Überlappungstiefe in 3D (0.0 wenn getrennt oder nur berührend)."""
    overlaps = []
    for i in range(3):
        ov = min(part_a.max_xyz[i], part_b.max_xyz[i]) - max(part_a.min_xyz[i], part_b.min_xyz[i])
        if ov <= 0.0:
            return 0.0
        overlaps.append(ov)
    return min(overlaps)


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
            for idx, ax in enumerate(("x", "y", "z")):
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
) -> Tuple[float, List[QAIssue]]:
    """Prüft einen erwarteten Kontaktabstand (z. B. geschlossener Schalterkontakt = 0.0 mm)."""
    gap = axis_gap_and_overlap(part_a, part_b, axis)
    err = abs(gap - target_gap)
    issues: List[QAIssue] = []
    if err > tol:
        issues.append(
            QAIssue(
                check="contact_gap",
                severity="error",
                part=f"{part_a.name}<->{part_b.name}",
                message=(
                    f"Kontaktabstand auf {axis.upper()} ist {gap:.4f} "
                    f"(Ziel {target_gap:.4f} ± {tol:.4f})"
                ),
                value=round(gap, 4),
                threshold=tol,
            )
        )
    return gap, issues


def check_no_penetration(
    parts: Sequence[PartBox],
    tol: float = 0.05,
    allow_overlap_pairs: Iterable[Tuple[str, str]] = (),
    ignore_parts: Iterable[str] = (),
) -> List[QAIssue]:
    """Prüft paarweise auf unbeabsichtigte 3D-Durchdringungen."""
    ignored = set(ignore_parts)
    allowed = {_norm_pair(a, b) for a, b in allow_overlap_pairs}
    active = [p for p in parts if p.name not in ignored]
    issues: List[QAIssue] = []
    for i in range(len(active)):
        for j in range(i + 1, len(active)):
            pa, pb = active[i], active[j]
            if _norm_pair(pa.name, pb.name) in allowed:
                continue
            depth = box_penetration_depth(pa, pb)
            if depth > tol:
                issues.append(
                    QAIssue(
                        check="penetration",
                        severity="error",
                        part=f"{pa.name}<->{pb.name}",
                        message=f"Unbeabsichtigte Durchdringung um {depth:.4f} (Toleranz {tol:.4f})",
                        value=round(depth, 4),
                        threshold=tol,
                    )
                )
    return issues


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
    """Liest evaluierte Welt-Bounding-Boxes und Skalierungen direkt aus Blender (`bpy`)."""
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
        corners = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
        xs = [c.x * scale_factor for c in corners]
        ys = [c.y * scale_factor for c in corners]
        zs = [c.z * scale_factor for c in corners]
        ws = ev.matrix_world.to_scale()
        parts.append(
            PartBox(
                name=obj.name,
                min_xyz=(min(xs), min(ys), min(zs)),
                max_xyz=(max(xs), max(ys), max(zs)),
                scale_xyz=(float(ws.x), float(ws.y), float(ws.z)),
                parent=obj.parent.name if obj.parent else None,
            )
        )
    return parts


def run_geometry_qa(parts: Sequence[PartBox], config: Optional[Dict[str, object]] = None) -> QAReport:
    """Führt konfigurierbare Geometrie- und Kinematik-Prüfungen gebündelt aus."""
    cfg = config or {}
    report = QAReport()
    report.metrics["part_count"] = len(parts)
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
    report.issues.extend(
        check_no_penetration(
            parts,
            tol=float(cfg.get("penetration_tol", 0.05)),
            allow_overlap_pairs=cfg.get("allow_overlap_pairs", ()),  # type: ignore[arg-type]
            ignore_parts=cfg.get("ignore_parts", ()),  # type: ignore[arg-type]
        )
    )
    for spec in cfg.get("contacts", ()):  # type: ignore[union-attr]
        a_name, b_name = spec["a"], spec["b"]
        if a_name in by_name and b_name in by_name:
            gap, c_issues = check_contact_gap(
                by_name[a_name],
                by_name[b_name],
                axis=spec.get("axis", "x"),
                target_gap=float(spec.get("target_gap", 0.0)),
                tol=float(spec.get("tol", 0.15)),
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
    return report
