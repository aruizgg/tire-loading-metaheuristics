"""Geometry of the model: orientations, containment (R3) and non-overlap (R4).

Each tire is a solid cylinder. Its orientation is identified by the axis of the
cylinder (0 = X, 1 = Y, 2 = Z). Coordinates are the geometric centre.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .instance import TireType, Truck

EPS = 1e-9

# Orientation <-> cylinder axis. To be confirmed with the visualization software.
ORIENTATION_AXIS = {"parallel_to_end": 0, "parallel_to_side": 1, "flat": 2}
AXIS_ORIENTATION = {a: o for o, a in ORIENTATION_AXIS.items()}


@dataclass(frozen=True)
class Placement:
    tire: TireType
    axis: int                         # 0=X, 1=Y, 2=Z
    center: tuple[float, float, float]

    @property
    def orientation(self) -> str:
        return AXIS_ORIENTATION[self.axis]


def half_extents(tire: TireType, axis: int) -> tuple[float, float, float]:
    """e_{k,o}^d: w/2 along the cylinder axis, r along the other two."""
    e = [tire.radius] * 3
    e[axis] = tire.width / 2
    return tuple(e)


def inside_truck(p: Placement, truck: Truck, eps: float = EPS) -> bool:
    """Constraint (R3): the bounding box lies inside [0,L]x[0,W]x[0,H]."""
    dims = (truck.length, truck.width, truck.height)
    e = half_extents(p.tire, p.axis)
    return all(e[d] - eps <= p.center[d] <= dims[d] - e[d] + eps for d in range(3))


def overlap(p: Placement, q: Placement, eps: float = EPS) -> bool:
    """Constraint (R4): True if the interiors of both cylinders intersect.

    Exact test for axis-aligned cylinders (parallel or perpendicular axes).
    Touching surfaces (within eps) do not count as overlap.
    """
    d = [q.center[i] - p.center[i] for i in range(3)]
    a, b = p.axis, q.axis
    ri, rj = p.tire.radius, q.tire.radius
    wi, wj = p.tire.width, q.tire.width

    if a == b:  # parallel axes
        if abs(d[a]) >= (wi + wj) / 2 - eps:
            return False
        u, v = (i for i in range(3) if i != a)
        return math.hypot(d[u], d[v]) < ri + rj - eps

    # perpendicular axes: c is the remaining axis
    c = 3 - a - b
    da = max(0.0, abs(d[a]) - wi / 2)   # gap along p's axis
    db = max(0.0, abs(d[b]) - wj / 2)   # gap along q's axis
    if da >= rj - eps or db >= ri - eps:
        return False
    reach = math.sqrt(ri * ri - db * db) + math.sqrt(rj * rj - da * da)
    return abs(d[c]) < reach - eps


def is_feasible(placements: list[Placement], truck: Truck) -> bool:
    """Checks inventory, containment and pairwise non-overlap (O(n^2))."""
    counts: dict[str, int] = {}
    for p in placements:
        counts[p.tire.code] = counts.get(p.tire.code, 0) + 1
        if counts[p.tire.code] > p.tire.units or not inside_truck(p, truck):
            return False
    return not any(
        overlap(placements[i], placements[j])
        for i in range(len(placements))
        for j in range(i + 1, len(placements))
    )


def loaded_volume(placements: list[Placement]) -> float:
    return sum(p.tire.volume for p in placements)


def empty_volume(placements: list[Placement], truck: Truck) -> float:
    """Objective function: V_empty = L*W*H - sum of loaded tire volumes."""
    return truck.volume - loaded_volume(placements)


def utilization(placements: list[Placement], truck: Truck) -> float:
    """U = loaded volume / truck volume."""
    return loaded_volume(placements) / truck.volume
