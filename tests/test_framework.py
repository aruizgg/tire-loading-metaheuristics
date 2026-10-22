import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.framework import BudgetExhausted, Evaluator, run_algorithm  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.random_search import random_search  # noqa: E402


def test_budget_is_enforced():
    inst = load_instance()
    ev = Evaluator(inst, max_evaluations=2)
    ev.evaluate([("R12", 2)])
    ev.evaluate([("R11", 2)])
    with pytest.raises(BudgetExhausted):
        ev.evaluate([("R10", 2)])
    assert ev.evaluations == 2


def test_best_is_tracked():
    inst = load_instance()
    ev = Evaluator(inst, max_evaluations=3)
    ev.evaluate([("R1", 2)])
    ev.evaluate([("R12", 2)])
    ev.evaluate([("R2", 2)])
    assert ev.best.sequence == [("R12", 2)]
    assert [e for e, _ in ev.history] == [1, 2]


def test_run_is_reproducible_and_complete(tmp_path):
    inst = load_instance()
    a = run_algorithm("random", random_search, inst, seed=5, max_evaluations=3)
    b = run_algorithm("random", random_search, inst, seed=5, max_evaluations=3)
    assert a.evaluations == 3
    assert a.feasible
    assert a.utilization == b.utilization and a.best_sequence == b.best_sequence
    assert sum(a.counts.values()) == a.n_loaded
    a.save(tmp_path / "run.json")
    assert (tmp_path / "run.json").stat().st_size > 0
