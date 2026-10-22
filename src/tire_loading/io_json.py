"""Export / import of solutions in the JSON format required by the assignment."""
from __future__ import annotations

import json
from pathlib import Path

from .geometry import ORIENTATION_AXIS, Placement
from .instance import Instance

# Shift applied on export if the software's origin is not the floor corner.
ORIGIN_OFFSET = (0.0, 0.0, 0.0)


def to_dict(metaheuristic: str, placements: list[Placement]) -> dict:
    return {
        "metaheuristic": metaheuristic,
        "placements": [
            {
                "coord_x": round(p.center[0] - ORIGIN_OFFSET[0], 12),
                "coord_y": round(p.center[1] - ORIGIN_OFFSET[1], 12),
                "coord_z": round(p.center[2] - ORIGIN_OFFSET[2], 12),
                "type": p.tire.code,
                "orientation": p.orientation,
            }
            for p in placements
        ],
    }


def save_solution(path: str | Path, metaheuristic: str, placements: list[Placement]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_dict(metaheuristic, placements), f, indent=2)


def load_solution(path: str | Path, instance: Instance) -> tuple[str, list[Placement]]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    placements = [
        Placement(
            tire=instance.type_by_code(r["type"]),
            axis=ORIENTATION_AXIS[r["orientation"]],
            center=(
                r["coord_x"] + ORIGIN_OFFSET[0],
                r["coord_y"] + ORIGIN_OFFSET[1],
                r["coord_z"] + ORIGIN_OFFSET[2],
            ),
        )
        for r in raw["placements"]
    ]
    return raw["metaheuristic"], placements
