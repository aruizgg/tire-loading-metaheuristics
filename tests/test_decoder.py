import random
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import (  # noqa: E402
    decode, random_sequence, required_separation, support_gap,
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


@pytest.mark.parametrize("method", ["B", "C"])
def test_decoded_loads_are_feasible_and_supported(method):
    inst = load_instance()
    seq = random_sequence(inst, random.Random(0))
    placements = decode(inst, seq, method)
    assert len(placements) > 50
    assert is_feasible(placements, inst.truck)
    assert support_gap(placements, inst) < 1e-6


def test_grid_decoder_small():
    inst = load_instance()
    seq = random_sequence(inst, random.Random(0))[:25]
    placements = decode(inst, seq, "A")
    assert is_feasible(placements, inst.truck)
    assert support_gap(placements, inst) < 1e-6


def test_first_tire_goes_to_corner():
    inst = load_instance()
    r12 = inst.type_by_code("R12")
    (p,) = decode(inst, [("R12", 2)], "C")
    assert p.center == pytest.approx((r12.radius, r12.radius, r12.width / 2))


def test_inventory_is_respected():
    inst = load_instance()
    placements = decode(inst, [("R1", 2)] * 20, "B")
    assert len(placements) == 15


def test_cached_decoder_gives_identical_results():
    """La caché de prefijos y la memoria de fallos no cambian el resultado."""
    from tire_loading.decoder import Decoder
    inst = load_instance()
    rng = random.Random(4)
    base = random_sequence(inst, rng)[:90]
    plain = Decoder(inst, "B", cache_size=0, skip_failed=False)
    fast = Decoder(inst, "B", cache_size=4)
    key = lambda ps: [(p.tire.code, p.axis, p.center) for p in ps]
    for _ in range(6):
        s = list(base)
        i, j = sorted(rng.sample(range(len(s)), 2))
        s[i], s[j] = s[j], s[i]
        assert key(fast.decode(s)) == key(plain.decode(s))
    assert fast.genes_reused > 0


def test_fixed_positions_reproduce_the_load():
    """Con todas las posiciones fijadas, se obtiene exactamente la misma carga."""
    from tire_loading.decoder import Decoder, anchor_sequence
    inst = load_instance()
    dec = Decoder(inst, "B")
    seq = random_sequence(inst, random.Random(5))
    placements, centers = dec.decode_detailed(seq)
    again, _ = dec.decode_detailed(anchor_sequence(seq, centers))
    key = lambda ps: sorted((p.tire.code, p.axis, tuple(round(v, 9) for v in p.center)) for p in ps)
    assert key(again) == key(placements)


def test_fixed_positions_give_locality():
    """Al reorientar una rueda, el resto de ruedas fijadas no se mueve de sitio."""
    from tire_loading.decoder import Decoder, anchor_sequence
    inst = load_instance()
    dec = Decoder(inst, "B")
    seq = random_sequence(inst, random.Random(6))
    placements, centers = dec.decode_detailed(seq)
    anchored = anchor_sequence(seq, centers)
    i = next(k for k, c in enumerate(centers) if c is not None and c[1][2] > 1.5)  # una rueda alta
    code, axis, _ = anchored[i]
    anchored[i] = (code, (axis + 1) % 3)
    new, _ = dec.decode_detailed(anchored)
    assert is_feasible(new, inst.truck) and support_gap(new, inst) < 1e-6
    key = lambda ps: {(p.tire.code, p.axis, tuple(round(v, 9) for v in p.center)) for p in ps}
    kept = key(placements) & key(new)
    assert len(kept) >= len(placements) - 3


def test_remove_and_refill_moves():
    """Sacar y rellenar: cargas factibles, apoyadas, y solo cambia la zona afectada."""
    from tire_loading.framework import Evaluator
    from tire_loading.moves import loaded_indices, remove_one, remove_zone
    inst = load_instance()
    rng = random.Random(7)
    ev = Evaluator(inst, patience=100, anchor=True)
    cur = ev.evaluate(random_sequence(inst, rng))
    assert len(loaded_indices(cur.sequence)) == len(cur.placements)
    key = lambda ps: {(p.tire.code, p.axis, tuple(round(v, 9) for v in p.center)) for p in ps}
    for move in (lambda s: remove_one(s, rng), lambda s: remove_zone(s, rng, 6)):
        nb = ev.evaluate(move(cur.sequence))
        assert is_feasible(nb.placements, inst.truck) and support_gap(nb.placements, inst) < 1e-6
        assert sorted(g[0] for g in nb.sequence) == sorted(g[0] for g in cur.sequence)
        assert len(key(nb.placements) & key(cur.placements)) >= len(cur.placements) - 12
