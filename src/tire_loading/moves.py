"""Movimientos comunes a las tres metaheurísticas (docs/04_metaheuristicas.md, apartado 1).

Una solución es una lista de ruedas (código del tipo, eje) con todo el inventario. Los
movimientos son los cambios elementales que se le pueden hacer:

* **Intercambio** (`swap`): cambia de sitio las ruedas de las posiciones i y j.
* **Inserción** (`insert`): saca la rueda de la posición i y la deja en la posición j.
* **Cambio de orientación** (`orient`): cambia el eje de la rueda de la posición i por
  uno de los otros dos.

Cada vecino se obtiene eligiendo uno de los tres movimientos con probabilidad 1/3 y
aplicándolo en posiciones al azar de toda la lista (`random_neighbor`).

**Solo se generan cambios que pueden alterar la carga.** Un cambio deja la carga
exactamente igual (y gastaría una evaluación en balde) cuando:

1. no cambia la lista (p. ej., intercambiar dos ruedas del mismo tipo y orientación), o
2. solo afecta a un tramo de ruedas que se han quedado fuera seguidas, sin ninguna
   cargada en medio, y no mete en ese tramo ninguna rueda (tipo y orientación) que no
   estuviera ya en él.

Demostración del caso 2: dentro de un tramo de ruedas que se han quedado fuera, la carga
no cambia, así que todas ellas se intentaron colocar con la misma carga y no cupieron.
Si el cambio solo reordena ruedas de ese tramo, o pone una que ya estaba, todas vuelven a
intentarse con esa misma carga y vuelven a no caber; el resto de la lista no cambia, así
que la carga final es la misma (el decodificador es determinista). `is_neutral` aplica
este criterio y los tests lo comprueban decodificando.

Ejemplo de uso dentro de una metaheurística:

    res = ev.evaluate(sol)
    loaded = placed_flags(res.sequence, res.placements)      # de decoder.py
    vecino, mov = random_neighbor(res.sequence, loaded, rng)
"""
from __future__ import annotations

import random
from typing import NamedTuple, Optional, Sequence

from .decoder import Gene

SWAP, INSERT, ORIENT = "swap", "insert", "orient"
MOVE_KINDS = (SWAP, INSERT, ORIENT)


class Move(NamedTuple):
    """Un movimiento. `j` es la otra posición (swap), la posición final de la rueda
    (insert) o el nuevo eje: 0 = X, 1 = Y, 2 = Z (orient)."""
    kind: str
    i: int
    j: int


def _genes(seq: Sequence) -> list[Gene]:
    """Copia de la lista con cada rueda como tupla (código, eje)."""
    return [(g[0], g[1]) for g in seq]


# ---------------------------------------------------------------------------
# Aplicar movimientos
# ---------------------------------------------------------------------------

def swap(seq: Sequence[Gene], i: int, j: int) -> list[Gene]:
    """Intercambia las ruedas de las posiciones i y j."""
    s = _genes(seq)
    s[i], s[j] = s[j], s[i]
    return s


def insert(seq: Sequence[Gene], i: int, j: int) -> list[Gene]:
    """Saca la rueda de la posición i y la deja en la posición j (de la lista resultante).

    Las ruedas intermedias se desplazan un puesto: hacia el final si j < i, hacia el
    principio si j > i.
    """
    s = _genes(seq)
    s.insert(j, s.pop(i))
    return s


def reorient(seq: Sequence[Gene], i: int, axis: int) -> list[Gene]:
    """Pone la rueda de la posición i con eje `axis`."""
    s = _genes(seq)
    s[i] = (s[i][0], axis)
    return s


def apply_move(seq: Sequence[Gene], move: Move) -> list[Gene]:
    """Nueva lista tras aplicar `move` (la original no se modifica)."""
    if move.kind == SWAP:
        return swap(seq, move.i, move.j)
    if move.kind == INSERT:
        return insert(seq, move.i, move.j)
    if move.kind == ORIENT:
        return reorient(seq, move.i, move.j)
    raise ValueError(f"Movimiento desconocido: {move.kind}")


# ---------------------------------------------------------------------------
# Cambios que no alteran la carga
# ---------------------------------------------------------------------------

def changed_range(old: Sequence[Gene], new: Sequence[Gene]) -> Optional[tuple[int, int]]:
    """Primera y última posición en que difieren dos listas de la misma longitud (None si son iguales)."""
    a, b = _genes(old), _genes(new)
    if len(a) != len(b):
        raise ValueError("Las listas deben tener la misma longitud")
    lo = 0
    while lo < len(a) and a[lo] == b[lo]:
        lo += 1
    if lo == len(a):
        return None
    hi = len(a) - 1
    while a[hi] == b[hi]:
        hi -= 1
    return lo, hi


def is_neutral(old: Sequence[Gene], new: Sequence[Gene], loaded: Sequence[bool]) -> bool:
    """True si se puede asegurar que `new` da exactamente la misma carga que `old`.

    `loaded[k]` indica si la rueda de la posición k de `old` se cargó (`placed_flags`).
    Criterio en el docstring del módulo. Si devuelve False, la carga puede cambiar o no.
    """
    a, b = _genes(old), _genes(new)
    if len(loaded) != len(a):
        raise ValueError("`loaded` debe tener una entrada por cada rueda de la lista")
    r = changed_range(a, b)
    if r is None:
        return True                                   # la lista no cambia
    lo, hi = r
    if any(loaded[lo:hi + 1]):
        return False                                  # el cambio toca alguna rueda cargada
    start, end = lo, hi                               # tramo de ruedas fuera seguidas que contiene el cambio
    while start > 0 and not loaded[start - 1]:
        start -= 1
    while end < len(a) - 1 and not loaded[end + 1]:
        end += 1
    tried = set(a[start:end + 1])                     # ya se intentaron con esa carga y no cupieron
    return all(g in tried for g in b[lo:hi + 1])


# ---------------------------------------------------------------------------
# Vecinos al azar
# ---------------------------------------------------------------------------

def random_move(seq: Sequence[Gene], loaded: Sequence[bool], rng: random.Random,
                kind: Optional[str] = None, max_tries: int = 10_000) -> Move:
    """Movimiento al azar que puede alterar la carga.

    Si no se indica `kind`, se elige uno de los tres con probabilidad 1/3. Las posiciones
    se eligen al azar en toda la lista; si el cambio resultante no puede alterar la carga
    (`is_neutral`), se vuelven a sortear las posiciones (sin cambiar de tipo de
    movimiento, para que cada uno siga teniendo probabilidad 1/3). Así, el movimiento es
    uniforme entre todos los del tipo elegido que pueden alterar la carga.
    """
    s = _genes(seq)
    n = len(s)
    if len(loaded) != n:
        raise ValueError("`loaded` debe tener una entrada por cada rueda de la lista")
    if kind is None:
        kind = rng.choice(MOVE_KINDS)
    if kind not in MOVE_KINDS:
        raise ValueError(f"Movimiento desconocido: {kind}")
    if kind != ORIENT and n < 2:
        raise ValueError("Hacen falta al menos dos ruedas para intercambiar o insertar")
    for _ in range(max_tries):
        i = rng.randrange(n)
        if kind == ORIENT:
            j = rng.choice([ax for ax in range(3) if ax != s[i][1]])
        else:
            j = rng.randrange(n - 1)
            j += j >= i                               # j distinto de i
        move = Move(kind, i, j)
        if not is_neutral(s, apply_move(s, move), loaded):
            return move
    raise RuntimeError(f"No se ha encontrado ningún movimiento '{kind}' que pueda alterar la carga")


def random_neighbor(seq: Sequence[Gene], loaded: Sequence[bool], rng: random.Random,
                    kind: Optional[str] = None) -> tuple[list[Gene], Move]:
    """Vecino al azar de `seq` y el movimiento que lo genera (ver `random_move`)."""
    move = random_move(seq, loaded, rng, kind)
    return apply_move(seq, move), move
