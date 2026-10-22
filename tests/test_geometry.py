import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.geometry import Placement, half_extents, inside_truck, overlap  # noqa: E402
from tire_loading.instance import TireType, load_instance  # noqa: E402


def test_instance_volumes():
    inst = load_instance()
    assert len(inst.types) == 12
    assert math.isclose(inst.truck.volume, 89.51064, rel_tol=1e-6)
    assert math.isclose(inst.inventory_volume, 103.3538, rel_tol=1e-4)
    for t in inst.types:  # every tire fits in every orientation
        assert t.diameter < inst.truck.width and t.diameter < inst.truck.height


def test_parallel_touching_is_not_overlap():
    t = TireType("T", 0.2, 1.0, 1)
    p = Placement(t, 2, (1, 1, 0.1))
    assert not overlap(p, Placement(t, 2, (2.0, 1, 0.1)))   # side by side, touching
    assert not overlap(p, Placement(t, 2, (1, 1, 0.3)))     # stacked, touching
    assert overlap(p, Placement(t, 2, (1.9, 1, 0.1)))


def test_containment():
    inst = load_instance()
    r12 = inst.type_by_code("R12")
    for axis in range(3):
        e = half_extents(r12, axis)
        assert inside_truck(Placement(r12, axis, e), inst.truck)
        assert not inside_truck(Placement(r12, axis, (e[0] - 0.01, e[1], e[2])), inst.truck)


def _inside(pt, p):
    a = p.axis
    u, v = (i for i in range(3) if i != a)
    d = [pt[i] - p.center[i] for i in range(3)]
    return abs(d[a]) <= p.tire.width / 2 and d[u] ** 2 + d[v] ** 2 <= p.tire.radius ** 2


def test_overlap_against_sampling():
    """If random sampling finds a common point, the exact test must report overlap."""
    rng = random.Random(1)
    for _ in range(1500):
        ti = TireType("A", rng.uniform(0.1, 0.8), rng.uniform(0.4, 2.0), 1)
        tj = TireType("B", rng.uniform(0.1, 0.8), rng.uniform(0.4, 2.0), 1)
        p = Placement(ti, rng.randrange(3), (0.0, 0.0, 0.0))
        q = Placement(tj, rng.randrange(3), tuple(rng.uniform(-1.5, 1.5) for _ in range(3)))
        ep, eq = half_extents(ti, p.axis), half_extents(tj, q.axis)
        lo = [max(p.center[d] - ep[d], q.center[d] - eq[d]) for d in range(3)]
        hi = [min(p.center[d] + ep[d], q.center[d] + eq[d]) for d in range(3)]
        if any(l > h for l, h in zip(lo, hi)):
            assert not overlap(p, q)
            continue
        found = any(
            _inside(pt, p) and _inside(pt, q)
            for pt in ([rng.uniform(l, h) for l, h in zip(lo, hi)] for _ in range(3000))
        )
        if found:
            assert overlap(p, q)
