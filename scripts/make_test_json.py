"""Generates results/visor/test_orientation.json to check, with the visualization software,
where the origin is and how each orientation value is drawn.

Expected picture (if origin = floor corner and our orientation mapping is right):
  * one R12 'flat' lying on the floor at the corner x=0, y=0
  * one R12 'parallel_to_end' standing, its face looking at the back wall (towards -X)
  * one R12 'parallel_to_side' standing, its face looking at the side wall (towards -Y)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tire_loading.geometry import Placement, half_extents, is_feasible  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.io_json import save_solution  # noqa: E402


def corner_placement(tire, axis, x_start):
    e = half_extents(tire, axis)
    return Placement(tire=tire, axis=axis, center=(x_start + e[0], e[1], e[2]))


def main():
    inst = load_instance()
    r12 = inst.type_by_code("R12")
    p_flat = corner_placement(r12, 2, 0.0)
    p_end = corner_placement(r12, 0, 3.0)
    p_side = corner_placement(r12, 1, 5.0)
    placements = [p_flat, p_end, p_side]
    assert is_feasible(placements, inst.truck)
    out = ROOT / "results" / "visor" / "test_orientation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    save_solution(out, "orientation-test", placements)
    print(f"Written {out}")


if __name__ == "__main__":
    main()
