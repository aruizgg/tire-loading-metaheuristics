import random
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import decode, initial_sequence  # noqa: E402
from tire_loading.framework import Evaluator, run_algorithm  # noqa: E402
from tire_loading.geometry import empty_volume  # noqa: E402
from tire_loading.ils_zonas import EXCEPTION, initial_bounds, size_groups, zone_of  # noqa: E402
from tire_loading.instance import Instance, Truck, load_instance  # noqa: E402
from tire_loading.moves import INSERT, ORIENT, SWAP, changed_range  # noqa: E402
from tire_loading.vnd import (  # noqa: E402
    apply_zone_move, change_neighborhoods, explore, neighborhood_moves, vnd,
)


def small_instance() -> Instance:
    inst = load_instance()
    return Instance(Truck(3.0, inst.truck.width, inst.truck.height),
                    tuple(replace(t, units=3) for t in inst.types))


def setup(seed=1):
    inst = load_instance()
    b = initial_bounds(inst, size_groups(inst))
    return inst, b, initial_sequence(inst, random.Random(seed))


def test_neighborhood_sizes():
    _, b, seq = setup()
    assert b == (0, 45, 105, 180)
    assert len(neighborhood_moves(ORIENT, seq, b)) == 2 * 180
    assert len(neighborhood_moves(SWAP, seq, b)) == 45 * 44 // 2 + 60 * 59 // 2 + 75 * 74 // 2
    full = 45 * 44 + 60 * 59 + 75 * 74
    assert len(neighborhood_moves(INSERT, seq, b)) == full
    assert len(neighborhood_moves(INSERT, seq, b, adjacent_inserts=False)) == full - 2 * (44 + 59 + 74)
    assert len(neighborhood_moves(EXCEPTION, seq, b)) == 45 * (61 + 76) + 60 * (46 + 76) + 75 * (46 + 61)


def test_neighborhoods_respect_zones():
    _, b, seq = setup(2)
    for kind in (SWAP, INSERT, EXCEPTION):
        moves = neighborhood_moves(kind, seq, b, adjacent_inserts=False)
        assert len(set(moves)) == len(moves)                        # sin movimientos repetidos
        for m in moves:
            new, nb = apply_zone_move(seq, b, m)
            assert sorted(new) == sorted(seq)                       # mismas ruedas
            if kind == EXCEPTION:
                assert nb != b and sum(nb[z + 1] - nb[z] for z in range(3)) == 180
            else:
                lo, hi = changed_range(seq, new) or (0, 0)
                assert nb == b and zone_of(lo, b) == zone_of(hi, b)


def test_adjacent_inserts_are_swaps():
    _, b, seq = setup(3)
    swaps = {tuple(apply_zone_move(seq, b, m)[0]) for m in neighborhood_moves(SWAP, seq, b)}
    adjacent = [m for m in neighborhood_moves(INSERT, seq, b) if abs(m[1] - m[2]) == 1]
    assert adjacent and all(tuple(apply_zone_move(seq, b, m)[0]) in swaps for m in adjacent)


def scripted(outcomes):
    """explore_k falso: devuelve los resultados de la lista y anota qué entorno se exploró."""
    log, it = [], iter(outcomes)

    def explore_k(k):
        log.append(k)
        return next(it)
    return explore_k, log


@pytest.mark.parametrize("variant, outcomes, expected", [
    ("basico", [False, True, False, False, False], [0, 1, 0, 1, 2]),
    ("pipe", [False, True, True, False, False, False], [0, 1, 1, 1, 2, 0]),
    ("ciclico", [False, True, False, False, False], [0, 1, 2, 0, 1]),
    ("ciclico", [False, False, True, False, False, False], [0, 1, 2, 0, 1, 2]),
])
def test_sequential_variants(variant, outcomes, expected):
    explore_k, log = scripted(outcomes)
    change_neighborhoods(explore_k, 3, variant, random.Random(0))
    assert log == expected


def test_rvnd_tries_every_neighborhood_after_each_improvement():
    explore_k, log = scripted([True, False, True, False, False, False])
    change_neighborhoods(explore_k, 3, "aleatorio", random.Random(0))
    assert len(log) == 6 and set(log[3:]) == {0, 1, 2}


def test_explore_first_and_best_improvement():
    inst = small_instance()
    seq = initial_sequence(inst, random.Random(7))
    b = initial_bounds(inst, size_groups(inst))
    neighbors = [apply_zone_move(seq, b, m)[0] for m in neighborhood_moves(ORIENT, seq, b)]
    best_possible = min(empty_volume(decode(inst, s), inst.truck) for s in neighbors)
    ev = Evaluator(inst, patience=10_000)
    start = ev.evaluate(seq)
    res, nb, kind = explore(ev, random.Random(1), start, b, [ORIENT], search="mejor")
    assert kind == ORIENT and nb == b
    assert res.empty_volume == pytest.approx(best_possible)
    first = explore(Evaluator(inst, patience=10_000), random.Random(1), start, b, [ORIENT], search="primera")
    assert first is None or first[0].empty_volume < start.empty_volume


def test_vnd_is_reproducible_and_counts_add_up():
    inst = small_instance()
    kw = dict(patience=40, max_evaluations=200)
    a = run_algorithm("VND", vnd, inst, seed=4, **kw)
    b = run_algorithm("VND", vnd, inst, seed=4, **kw)
    assert a.best_sequence == b.best_sequence and a.stats == b.stats and a.feasible
    s = a.stats
    assert s["grupos"].count("/") == 2
    assert sum(v for k, v in s.items() if k.startswith("evaluaciones_")) == a.evaluations


def test_same_initial_solution_as_ils():
    from tire_loading.ils_zonas import ils_zonas
    inst = small_instance()
    a = run_algorithm("VND", vnd, inst, seed=3, patience=1, max_evaluations=1)
    b = run_algorithm("ILS", ils_zonas, inst, seed=3, patience=1, max_evaluations=1)
    assert a.best_sequence == b.best_sequence


@pytest.mark.parametrize("variant", ["pipe", "ciclico", "union", "aleatorio"])
def test_variants_run(variant):
    rec = run_algorithm("VND", vnd, small_instance(), seed=2, patience=15, max_evaluations=60, variant=variant)
    assert rec.feasible and rec.evaluations <= 60


def test_vnd_ends_in_a_local_minimum_of_its_neighborhoods():
    inst = small_instance()
    rec = run_algorithm("VND", vnd, inst, seed=5, patience=10_000, max_evaluations=10_000,
                        neighborhoods="orient")
    assert rec.stop_reason == "fin del algoritmo" and rec.stats["minimo_local_de_todos"]
    b = initial_bounds(inst, size_groups(inst))
    best = rec.objective
    for m in neighborhood_moves(ORIENT, rec.best_sequence, b):
        s, _ = apply_zone_move(rec.best_sequence, b, m)
        assert empty_volume(decode(inst, s), inst.truck) >= best - 1e-12


def test_invalid_parameters():
    inst = small_instance()
    for bad in (dict(neighborhoods="orient,flip"), dict(neighborhoods=""), dict(neighborhoods="swap,swap"),
                dict(variant="x"), dict(search="x")):
        with pytest.raises(ValueError):
            run_algorithm("VND", vnd, inst, seed=0, patience=5, **bad)
