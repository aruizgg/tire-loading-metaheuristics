import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import decode, placed_flags, random_sequence  # noqa: E402
from tire_loading.framework import Evaluator, full_inventory, run_algorithm  # noqa: E402
from tire_loading.ils import MOVE_FUNCS, ils, initial_solution, perturb  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402


def test_placed_flags_match_decoder():
    """placed_flags coincide con una decodificación rueda a rueda."""
    inst = load_instance()
    seq = random_sequence(inst, random.Random(2))[:120]
    flags = placed_flags(seq, decode(inst, seq))
    loaded = [g for g, f in zip(seq, flags) if f]
    assert [(p.tire.code, p.axis) for p in decode(inst, loaded)] == loaded


def test_moves_keep_inventory():
    inst = load_instance()
    rng = random.Random(0)
    seq = initial_solution(Evaluator(inst), rng)
    flags = [i % 2 == 0 for i in range(len(seq))]
    inventory = sorted(full_inventory(inst))
    assert sorted(c for c, _ in seq) == inventory
    for f in list(MOVE_FUNCS.values()) * 10:
        assert sorted(c for c, _ in f(seq, flags, rng)) == inventory
    assert sorted(c for c, _ in perturb(seq, rng, 10)) == inventory


def test_ils_runs_and_is_reproducible():
    inst = load_instance()
    kw = dict(seed=1, patience=8, max_evaluations=30, max_fails=3, strength=2)
    a = run_algorithm("ILS", ils, inst, **kw)
    b = run_algorithm("ILS", ils, inst, **kw)
    assert a.feasible and a.evaluations <= 30
    assert a.utilization == b.utilization and a.best_sequence == b.best_sequence
    assert a.stats["perturbations"] >= 1
