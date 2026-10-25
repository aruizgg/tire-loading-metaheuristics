import random
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import random_sequence  # noqa: E402
from tire_loading.framework import Evaluator, run_algorithm  # noqa: E402
from tire_loading.ils import ils, is_not_worse, level_window, local_search, perturb  # noqa: E402
from tire_loading.instance import Instance, Truck, load_instance  # noqa: E402
from tire_loading.moves import changed_range, is_neutral  # noqa: E402


def small_instance() -> Instance:
    """Camión de 3 m y 3 unidades de cada tipo: no caben todas y se decodifica rápido."""
    inst = load_instance()
    return Instance(Truck(3.0, inst.truck.width, inst.truck.height),
                    tuple(replace(t, units=3) for t in inst.types))


def test_perturb_shuffles_one_segment_starting_at_a_loaded_tire():
    inst = load_instance()
    rng = random.Random(0)
    seq = random_sequence(inst, rng)
    loaded = [rng.random() < 0.8 for _ in seq]
    n, L = len(seq), 10
    for _ in range(300):
        new = perturb(seq, loaded, rng, L)
        lo, hi = changed_range(seq, new)
        assert hi - lo < L                                  # solo cambia un tramo
        assert sorted(new) == sorted(seq)                   # mismas ruedas, con las mismas orientaciones
        assert not is_neutral(seq, new, loaded)             # puede alterar la carga
        starts = {min(k, n - L) for k in range(n) if loaded[k]}
        assert any(s <= lo and hi < s + L for s in starts)  # el tramo empieza en una rueda cargada


def test_perturb_near_the_end_keeps_the_full_segment():
    seq = random_sequence(load_instance(), random.Random(1))
    loaded = [False] * (len(seq) - 1) + [True]              # solo está cargada la última
    lo, hi = changed_range(seq, perturb(seq, loaded, random.Random(2), 10))
    assert lo >= len(seq) - 10 and hi == len(seq) - 1


def test_level_windows_go_from_the_door_to_the_back():
    assert level_window(180, 6, 1) == (150, 180)          # nivel 1: final de la lista (puerta)
    assert level_window(180, 6, 6) == (0, 30)             # último nivel: fondo del camión
    covered = sorted(i for lv in range(1, 7) for i in range(*level_window(180, 6, lv)))
    assert covered == list(range(180))


def test_perturb_inside_a_window():
    inst = load_instance()
    rng = random.Random(4)
    seq = random_sequence(inst, rng)
    loaded = [rng.random() < 0.8 for _ in seq]
    for _ in range(200):
        lo, hi = changed_range(seq, perturb(seq, loaded, rng, 10, window=(60, 90)))
        assert 60 <= lo and hi < 90 + 10 - 1               # el tramo empieza dentro de la zona
    only = [False] * len(seq)
    only[10] = only[170] = True                             # ninguna cargada en la zona 60-89
    lo, hi = changed_range(seq, perturb(seq, only, random.Random(5), 10, window=(60, 90)))
    assert 10 <= lo and hi < 20                             # empieza en la cargada anterior (10)


def test_local_search_never_gets_worse():
    inst = small_instance()
    ev = Evaluator(inst, patience=10**6, max_evaluations=10**6)
    rng = random.Random(3)
    start = ev.evaluate(random_sequence(inst, rng))
    res = local_search(ev, rng, start, max_fails=5)
    assert is_not_worse(res, start)
    assert ev.evaluations >= 1 + 5                          # al menos K vecinos sin mejora al final
    assert ev.stats["evaluaciones_bl"] == ev.evaluations - 1


def test_temperature_accepts_worse_local_optima():
    inst = small_instance()
    kw = dict(patience=40, max_evaluations=300, max_fails=3, segment=5)
    hot = run_algorithm("ILS", ils, inst, seed=2, temperature=100.0, **kw)    # casi todo se acepta
    cold = run_algorithm("ILS", ils, inst, seed=2, **kw)                       # T = 0: mejor o igual
    assert hot.feasible and hot.stats.get("aceptadas_peor", 0) >= 1
    assert "aceptadas_peor" not in cold.stats
    with pytest.raises(ValueError):
        run_algorithm("ILS", ils, inst, seed=2, temperature=-1.0, **kw)


def test_random_walk_always_accepts():
    inst = small_instance()
    kw = dict(patience=40, max_evaluations=300, max_fails=3, segment=5)
    rw = run_algorithm("ILS", ils, inst, seed=2, acceptance="siempre", **kw)
    assert rw.feasible and rw.stats.get("aceptadas_peor", 0) >= 1 and "rechazadas" not in rw.stats
    assert rw.stats["distancia_max_al_mejor"] > 0           # la solución actual llega a estar por debajo de la mejor
    base = run_algorithm("ILS", ils, inst, seed=2, **kw)
    assert "distancia_max_al_mejor" not in base.stats       # con mejor o igual, la actual es siempre la mejor
    with pytest.raises(ValueError):
        run_algorithm("ILS", ils, inst, seed=2, acceptance="siempre", temperature=1.0, **kw)


def test_increasing_perturbation_goes_through_the_levels():
    inst = small_instance()
    kw = dict(patience=40, max_evaluations=300, max_fails=3, segment=5)
    a = run_algorithm("ILS", ils, inst, seed=3, perturbation="creciente", levels=4, **kw)
    b = run_algorithm("ILS", ils, inst, seed=3, perturbation="creciente", levels=4, **kw)
    assert a.best_sequence == b.best_sequence and a.stats == b.stats and a.feasible
    per_level = sum(v for k, v in a.stats.items() if k.startswith("perturbaciones_nivel"))
    assert per_level == a.stats["perturbaciones"] and a.stats.get("perturbaciones_nivel1", 0) >= 1
    c = run_algorithm("ILS", ils, inst, seed=3, perturbation="decreciente", levels=4, **kw)
    per_level = sum(v for k, v in c.stats.items() if k.startswith("perturbaciones_nivel"))
    assert per_level == c.stats["perturbaciones"] and c.stats.get("perturbaciones_nivel4", 0) >= 1   # empieza en el fondo
    with pytest.raises(ValueError):
        run_algorithm("ILS", ils, inst, seed=3, perturbation="otra", **kw)


def test_ils_is_reproducible_and_counts_add_up():
    inst = small_instance()
    kw = dict(patience=15, max_evaluations=120, max_fails=4, segment=5)
    a = run_algorithm("ILS", ils, inst, seed=1, **kw)
    b = run_algorithm("ILS", ils, inst, seed=1, **kw)
    assert a.best_sequence == b.best_sequence and a.utilization == b.utilization and a.stats == b.stats
    assert a.feasible
    s = a.stats
    assert s["perturbaciones"] >= 1
    assert s["evaluaciones_inicial"] + s["evaluaciones_perturbacion"] + s["evaluaciones_bl"] == a.evaluations
    decided = (s.get("aceptadas_mejor", 0) + s.get("aceptadas_igual", 0)
               + s.get("aceptadas_peor", 0) + s.get("rechazadas", 0))
    assert s["perturbaciones"] - 1 <= decided <= s["perturbaciones"]   # la última puede quedar a medias
