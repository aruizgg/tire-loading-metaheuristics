import random
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import random_sequence  # noqa: E402
from tire_loading.framework import Evaluator, run_algorithm  # noqa: E402
from tire_loading.ils import ils, is_not_worse, local_search, perturb  # noqa: E402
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


def test_local_search_never_gets_worse():
    inst = small_instance()
    ev = Evaluator(inst, patience=10**6, max_evaluations=10**6)
    rng = random.Random(3)
    start = ev.evaluate(random_sequence(inst, rng))
    res = local_search(ev, rng, start, max_fails=5)
    assert is_not_worse(res, start)
    assert ev.evaluations >= 1 + 5                          # al menos K vecinos sin mejora al final
    assert ev.stats["evaluaciones_bl"] == ev.evaluations - 1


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
    decided = s.get("aceptadas_mejor", 0) + s.get("aceptadas_igual", 0) + s.get("rechazadas", 0)
    assert s["perturbaciones"] - 1 <= decided <= s["perturbaciones"]   # la última puede quedar a medias
