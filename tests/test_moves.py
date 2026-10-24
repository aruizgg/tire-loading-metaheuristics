import random
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tire_loading.decoder import Decoder, placed_flags, random_sequence  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.moves import (  # noqa: E402
    INSERT, MOVE_KINDS, ORIENT, SWAP, Move, apply_move, changed_range, insert,
    is_neutral, random_move, random_neighbor, reorient, swap,
)

A, B, C, D, E = ("R1", 0), ("R2", 1), ("R3", 2), ("R4", 0), ("R5", 1)


def test_apply_moves():
    s = [A, B, C, D, E]
    assert swap(s, 1, 3) == [A, D, C, B, E]
    assert insert(s, 1, 3) == [A, C, D, B, E]          # hacia el final
    assert insert(s, 3, 1) == [A, D, B, C, E]          # hacia el principio
    assert reorient(s, 2, 0) == [A, B, ("R3", 0), D, E]
    assert apply_move(s, Move(SWAP, 0, 4)) == [E, B, C, D, A]
    assert s == [A, B, C, D, E]                        # la original no se modifica


def test_changed_range():
    s = [A, B, C, D, E]
    assert changed_range(s, s) is None
    assert changed_range(s, swap(s, 1, 3)) == (1, 3)
    assert changed_range(s, insert(s, 4, 0)) == (0, 4)
    assert changed_range(s, [list(g) for g in s]) is None   # admite ruedas como listas (JSON)


def test_is_neutral_rules():
    s = [A, B, C, D, E, A]
    loaded = [True, False, False, True, False, False]
    assert is_neutral(s, s, loaded)                                 # la lista no cambia
    assert is_neutral(s, swap(s, 1, 2), loaded)                     # reordena un tramo de ruedas fuera
    assert not is_neutral(s, swap(s, 1, 4), loaded)                 # hay una rueda cargada en medio
    assert not is_neutral(s, swap(s, 0, 1), loaded)                 # toca una rueda cargada
    assert not is_neutral(s, reorient(s, 3, 2), loaded)             # cambia la orientación de una cargada
    assert not is_neutral(s, reorient(s, 2, 1), loaded)             # ("R3", 1) no estaba en el tramo: puede caber
    assert is_neutral(s, insert(s, 5, 4), loaded)                   # tramo final de ruedas fuera
    t = [A, B, ("R3", 1), C, D]
    assert is_neutral(t, reorient(t, 3, 1), [True, False, False, False, True])   # ("R3", 1) ya no cupo ahí


def test_random_neighbor_kinds_and_validity():
    inst = load_instance()
    rng = random.Random(1)
    seq = random_sequence(inst, rng)
    loaded = [rng.random() < 0.5 for _ in seq]
    kinds = Counter()
    for _ in range(3000):
        new, mv = random_neighbor(seq, loaded, rng)
        kinds[mv.kind] += 1
        assert new == apply_move(seq, mv)
        assert not is_neutral(seq, new, loaded)
        assert sorted(new) == sorted(seq) if mv.kind != ORIENT else new[mv.i][1] != seq[mv.i][1]
    assert set(kinds) == set(MOVE_KINDS)
    assert all(850 < k < 1150 for k in kinds.values())             # 1/3 cada uno


def test_kind_is_respected_and_reproducible():
    inst = load_instance()
    seq = random_sequence(inst, random.Random(2))
    loaded = [True] * 60 + [False] * 120
    for kind in MOVE_KINDS:
        assert all(random_move(seq, loaded, random.Random(k), kind).kind == kind for k in range(50))
    a = [random_move(seq, loaded, random.Random(7)) for _ in range(5)]
    b = [random_move(seq, loaded, random.Random(7)) for _ in range(5)]
    assert a == b


def test_neutral_moves_do_not_change_the_load():
    """Lo que `is_neutral` considera neutro da exactamente la misma carga al decodificar."""
    inst = load_instance()
    rng = random.Random(3)
    seq = random_sequence(inst, rng)
    dec = Decoder(inst)
    key = lambda ps: [(p.tire.code, p.axis, p.center) for p in ps]
    base = dec.decode(seq)
    loaded = placed_flags(seq, base)
    assert 0 < sum(loaded) < len(seq)
    found = Counter()
    for _ in range(20000):
        if all(found[k] >= 3 for k in MOVE_KINDS):
            break
        kind = rng.choice(MOVE_KINDS)
        i = rng.randrange(len(seq))
        j = rng.choice([a for a in range(3) if a != seq[i][1]]) if kind == ORIENT else rng.randrange(len(seq))
        new = apply_move(seq, Move(kind, i, j))
        if found[kind] < 3 and new != seq and is_neutral(seq, new, loaded):
            found[kind] += 1
            assert key(dec.decode(new)) == key(base)
    assert all(found[k] >= 3 for k in MOVE_KINDS)


def test_errors():
    with pytest.raises(ValueError):
        is_neutral([A, B], [B, A], [True])
    with pytest.raises(ValueError):
        random_move([A], [True], random.Random(0), INSERT)
    with pytest.raises(RuntimeError):
        random_move([A, A], [False, False], random.Random(0), SWAP, max_tries=50)
