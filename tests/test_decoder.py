import random
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import (  # noqa: E402
    Decoder, decode, placed_flags, random_sequence, required_separation, support_gap,
)
from tire_loading.geometry import Placement, is_feasible, overlap  # noqa: E402
from tire_loading.instance import TireType, load_instance  # noqa: E402


def test_vectorized_separation_matches_overlap():
    """La versión vectorizada da el mismo resultado que geometry.overlap en cualquier eje."""
    rng = random.Random(3)
    for _ in range(3000):
        ti = TireType("A", rng.uniform(0.1, 0.8), rng.uniform(0.4, 2.0), 1)
        tj = TireType("B", rng.uniform(0.1, 0.8), rng.uniform(0.4, 2.0), 1)
        p = Placement(ti, rng.randrange(3), (0.0, 0.0, 0.0))
        q = Placement(tj, rng.randrange(3), tuple(rng.uniform(-1.5, 1.5) for _ in range(3)))
        D = np.array([[p.center[k] - q.center[k] for k in range(3)]])
        for d in range(3):
            g = required_separation(d, p.axis, ti.radius, ti.width, D,
                                    np.array([q.axis]), np.array([tj.radius]), np.array([tj.width]))[0]
            assert (abs(D[0, d]) < g - 1e-9) == overlap(p, q)


def test_decoded_loads_are_feasible_and_supported():
    inst = load_instance()
    seq = random_sequence(inst, random.Random(0))
    placements = decode(inst, seq)
    assert len(placements) > 50
    assert is_feasible(placements, inst.truck)
    assert support_gap(placements, inst) < 1e-6


def test_first_tire_goes_to_corner():
    inst = load_instance()
    r12 = inst.type_by_code("R12")
    (p,) = decode(inst, [("R12", 2)])
    assert p.center == pytest.approx((r12.radius, r12.radius, r12.width / 2))


def test_tangents_nest_tires():
    """Las tangentes permiten encajar ruedas en el hueco entre otras (empaquetado en panal):
    hay parejas de ruedas de pie, alineadas, más cerca que un diámetro en las dos direcciones."""
    inst = load_instance()
    r1 = inst.type_by_code("R1")
    ps = decode(inst, [("R1", 0)] * 15)               # de pie, mirando a la puerta
    nested = [(p, q) for i, p in enumerate(ps) for q in ps[:i]
              if abs(p.center[0] - q.center[0]) < 1e-9
              and abs(p.center[1] - q.center[1]) < 2 * r1.radius - 1e-6
              and abs(p.center[2] - q.center[2]) < 2 * r1.radius - 1e-6]
    assert nested
    assert is_feasible(ps, inst.truck)


def test_orientation_is_never_changed():
    inst = load_instance()
    seq = random_sequence(inst, random.Random(2))
    placements = decode(inst, seq)
    flags = placed_flags(seq, placements)
    loaded = [g for g, f in zip(seq, flags) if f]
    assert [(p.tire.code, p.axis) for p in placements] == [(g[0], g[1]) for g in loaded]


def test_inventory_is_respected():
    inst = load_instance()
    placements = decode(inst, [("R1", 2)] * 20)
    assert len(placements) == 15


def test_cached_decoder_gives_identical_results():
    """La caché de prefijos y la memoria de fallos no cambian el resultado."""
    inst = load_instance()
    rng = random.Random(4)
    base = random_sequence(inst, rng)[:90]
    plain = Decoder(inst, cache_size=0, skip_failed=False)
    fast = Decoder(inst, cache_size=4)
    key = lambda ps: [(p.tire.code, p.axis, p.center) for p in ps]
    for _ in range(6):
        s = list(base)
        i, j = sorted(rng.sample(range(len(s)), 2))
        s[i], s[j] = s[j], s[i]
        assert key(fast.decode(s)) == key(plain.decode(s))
    assert fast.genes_reused > 0
