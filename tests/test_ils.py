import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import decode, placed_flags, random_sequence  # noqa: E402
from tire_loading.framework import Evaluator, run_algorithm  # noqa: E402
from tire_loading.ils import ils  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402


def test_placed_flags_match_decoder():
    """placed_flags coincide con una decodificación rueda a rueda."""
    inst = load_instance()
    seq = random_sequence(inst, random.Random(2))[:120]
    flags = placed_flags(seq, decode(inst, seq))
    loaded = [g for g, f in zip(seq, flags) if f]
    assert [(p.tire.code, p.axis) for p in decode(inst, loaded)] == loaded


def test_ils_requires_fixed_positions():
    inst = load_instance()
    with pytest.raises(ValueError):
        ils(Evaluator(inst, patience=5), random.Random(0))


def test_ils_runs_and_is_reproducible():
    inst = load_instance()
    kw = dict(seed=1, patience=8, max_evaluations=25, decoder="T2", anchor=True, max_fails=3, strength=3)
    a = run_algorithm("ILS", ils, inst, **kw)
    b = run_algorithm("ILS", ils, inst, **kw)
    assert a.feasible and a.evaluations <= 25
    assert a.utilization == b.utilization and a.best_sequence == b.best_sequence
    assert a.stats["perturbations"] >= 1


def test_segment_perturbation_keeps_the_rest():
    """Sacar un segmento: salen k ruedas cargadas consecutivas y el resto no se mueve."""
    from tire_loading.ils import remove_segment
    from tire_loading.moves import loaded_indices
    from tire_loading.geometry import is_feasible
    inst = load_instance()
    ev = Evaluator(inst, patience=50, decoder="T2", anchor=True)
    cur = ev.evaluate(random_sequence(inst, random.Random(3)))
    new_seq = remove_segment(cur.sequence, random.Random(9), 20)
    assert len(loaded_indices(new_seq)) == len(loaded_indices(cur.sequence)) - 20
    nb = ev.evaluate(new_seq)
    assert is_feasible(nb.placements, inst.truck)
    key = lambda ps: {(p.tire.code, p.axis, tuple(round(v, 9) for v in p.center)) for p in ps}
    assert len(key(nb.placements) & key(cur.placements)) >= len(cur.placements) - 30
    assert sorted(g[0] for g in nb.sequence) == sorted(g[0] for g in cur.sequence)
