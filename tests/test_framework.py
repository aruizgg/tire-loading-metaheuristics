import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.framework import Evaluator, StopSearch, run_algorithm  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.random_search import random_search  # noqa: E402


def test_stops_after_patience_without_improvement():
    inst = load_instance()
    ev = Evaluator(inst, patience=2)
    ev.evaluate([("R12", 2)])          # 1: mejor solución
    ev.evaluate([("R1", 2)])           # 2: no mejora
    ev.evaluate([("R1", 2)])           # 3: no mejora -> 2 seguidas sin mejora
    with pytest.raises(StopSearch):
        ev.evaluate([("R2", 2)])
    assert ev.stop_reason == "estancamiento" and ev.last_improvement == 1


def test_improvement_resets_patience():
    inst = load_instance()
    ev = Evaluator(inst, patience=2)
    ev.evaluate([("R1", 2)])
    ev.evaluate([("R2", 2)])           # mejora o no, da igual: la cuenta se reinicia con R12
    ev.evaluate([("R12", 2)])          # mejora: se reinicia la cuenta
    ev.evaluate([("R1", 2)])
    assert ev.stop_reason is None
    assert ev.best.sequence == [("R12", 2)]


def test_safety_cap():
    inst = load_instance()
    ev = Evaluator(inst, patience=100, max_evaluations=2)
    ev.evaluate([("R1", 2)])
    ev.evaluate([("R12", 2)])
    with pytest.raises(StopSearch):
        ev.evaluate([("R2", 2)])
    assert ev.stop_reason == "tope"


def test_run_is_reproducible_and_complete(tmp_path):
    inst = load_instance()
    a = run_algorithm("random", random_search, inst, seed=5, patience=3, max_evaluations=6)
    b = run_algorithm("random", random_search, inst, seed=5, patience=3, max_evaluations=6)
    assert a.feasible and a.evaluations <= 6
    assert a.stop_reason in ("estancamiento", "tope")
    assert a.utilization == b.utilization and a.best_sequence == b.best_sequence
    assert sum(a.counts.values()) == a.n_loaded
    # tiempos: crecientes, el de la mejor solución no supera al total
    times = [t for _, _, t in a.history]
    assert times == sorted(times) and 0 <= a.time_to_best_s <= a.time_s
    a.save(tmp_path / "run.json")
    assert (tmp_path / "run.json").stat().st_size > 0
