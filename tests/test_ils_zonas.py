import random
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import initial_sequence, random_sequence  # noqa: E402
from tire_loading.framework import run_algorithm  # noqa: E402
from tire_loading.ils_zonas import (  # noqa: E402
    EXCEPTION, ils_zonas, initial_bounds, move_to_zone, perturb_zones, random_zone_move, size_groups, zone_of,
)
from tire_loading.instance import Instance, Truck, load_instance  # noqa: E402
from tire_loading.moves import INSERT, ORIENT, SWAP, changed_range, is_neutral  # noqa: E402


def small_instance() -> Instance:
    inst = load_instance()
    return Instance(Truck(3.0, inst.truck.width, inst.truck.height),
                    tuple(replace(t, units=3) for t in inst.types))


def setup(seed=1):
    inst = load_instance()
    rng = random.Random(seed)
    b = initial_bounds(inst, size_groups(inst))
    seq = initial_sequence(inst, rng, "mayor_a_menor")
    return inst, rng, b, seq


def test_initial_sequence_largest_first():
    inst = load_instance()
    seq = initial_sequence(inst, random.Random(5), "mayor_a_menor")
    vols = [inst.type_by_code(c).volume for c, _ in seq]
    assert vols == sorted(vols, reverse=True)
    assert sorted(seq) == sorted(random_sequence(inst, random.Random(5)))   # mismas ruedas y orientaciones
    assert initial_sequence(inst, random.Random(5)) == seq                    # es la opción por defecto


def test_size_groups_come_from_volumes():
    inst = load_instance()
    groups = size_groups(inst)
    assert [set(g) for g in groups] == [{"R10", "R11", "R12"}, {"R6", "R7", "R8", "R9"},
                                        {"R1", "R2", "R3", "R4", "R5"}]
    assert initial_bounds(inst, groups) == (0, 45, 105, 180)
    assert zone_of(44, (0, 45, 105, 180)) == 0 and zone_of(45, (0, 45, 105, 180)) == 1
    assert zone_of(45, (0, 45, 45, 180)) == 2                                 # zona vacía


def test_move_to_zone_keeps_zones_consistent():
    _, _, b, seq = setup()
    s2, b2 = move_to_zone(seq, b, 3, 2, 75)            # una grande al final de la última zona
    assert b2 == (0, 44, 104, 180) and s2[-1] == tuple(seq[3]) and sorted(s2) == sorted(seq)
    s3, b3 = move_to_zone(seq, b, 170, 0, 0)           # una pequeña al principio de la primera
    assert b3 == (0, 46, 106, 180) and s3[0] == tuple(seq[170]) and sorted(s3) == sorted(seq)


def test_zone_moves_respect_the_zones():
    _, rng, b, seq = setup(2)
    loaded = [rng.random() < 0.8 for _ in seq]
    kinds = Counter()
    for _ in range(2000):
        new, nb, kind = random_zone_move(seq, b, loaded, rng, p_exception=0.1)
        kinds[kind] += 1
        assert not is_neutral(seq, new, loaded)
        if kind in (SWAP, INSERT):
            lo, hi = changed_range(seq, new)
            assert zone_of(lo, b) == zone_of(hi, b) and nb == b and sorted(new) == sorted(seq)
        elif kind == ORIENT:
            assert nb == b
        else:
            assert nb != b and sorted(new) == sorted(seq)
    assert 150 < kinds[EXCEPTION] < 260                 # ~10 %
    assert all(500 < kinds[k] < 700 for k in (SWAP, INSERT, ORIENT))


def test_perturbation_stays_inside_one_zone():
    _, rng, b, seq = setup(3)
    loaded = [rng.random() < 0.8 for _ in seq]
    for _ in range(300):
        new = perturb_zones(seq, b, loaded, rng, 10)
        lo, hi = changed_range(seq, new)
        assert zone_of(lo, b) == zone_of(hi, b) and hi - lo < 10
        assert sorted(c for c, _ in new) == sorted(c for c, _ in seq)


def test_ils_zonas_is_reproducible_and_counts_add_up():
    inst = small_instance()
    kw = dict(patience=40, max_evaluations=300, max_fails=3, segment=5)
    a = run_algorithm("ILS zonas", ils_zonas, inst, seed=4, **kw)
    b = run_algorithm("ILS zonas", ils_zonas, inst, seed=4, **kw)
    assert a.best_sequence == b.best_sequence and a.stats == b.stats and a.feasible
    s = a.stats
    assert s["grupos"].count("/") == 2
    assert s["evaluaciones_inicial"] + s["evaluaciones_perturbacion"] + s["evaluaciones_bl"] == a.evaluations


def test_move_weights():
    _, rng, b, seq = setup(6)
    loaded = [rng.random() < 0.8 for _ in seq]
    only_orient = Counter(random_zone_move(seq, b, loaded, rng, 0.1, (0, 0, 1))[2] for _ in range(300))
    assert set(only_orient) <= {ORIENT, EXCEPTION}
    no_insert = Counter(random_zone_move(seq, b, loaded, rng, 0.0, (1, 0, 1))[2] for _ in range(300))
    assert set(no_insert) == {SWAP, ORIENT}
    heavy = Counter(random_zone_move(seq, b, loaded, rng, 0.0, (1, 1, 2))[2] for _ in range(2000))
    assert 900 < heavy[ORIENT] < 1100                       # la mitad
    inst = small_instance()
    import pytest
    with pytest.raises(ValueError):
        run_algorithm("ILS zonas", ils_zonas, inst, seed=4, patience=5, w_swap=0, w_insert=0, w_orient=0)
