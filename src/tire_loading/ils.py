"""Iterated Local Search (ILS) para el problema de carga de ruedas.

Esquema:
    s  = solución inicial                      (ruedas por volumen decreciente, orientaciones al azar)
    s  = búsqueda_local(s)
    repetir hasta agotar el presupuesto:
        s' = perturbación(s)                   (exploración: k cambios aleatorios a la vez)
        s' = búsqueda_local(s')                (explotación: primera mejora con vecinos aleatorios)
        si s' es mejor o igual que s: s = s'   (criterio de aceptación)

Una solución es una lista con las 180 unidades del inventario, cada una con su
orientación (ver docs/02_decodificador.md). La mejor solución encontrada la guarda
el Evaluator del marco común (docs/03_marco_experimental.md).
"""
from __future__ import annotations

import random

from .decoder import Gene, placed_flags
from .framework import Evaluation, Evaluator, full_inventory

MOVES = ("insert_rejected", "reorient", "swap")


# ---------------------------------------------------------------------------
# Solución inicial
# ---------------------------------------------------------------------------

def initial_solution(ev: Evaluator, rng: random.Random) -> list[Gene]:
    """Todas las unidades ordenadas de mayor a menor volumen, con orientaciones aleatorias."""
    volume = {t.code: t.volume for t in ev.instance.types}
    codes = sorted(full_inventory(ev.instance), key=lambda c: -volume[c])
    return [(c, rng.randrange(3)) for c in codes]


# ---------------------------------------------------------------------------
# Movimientos (vecindarios)
# ---------------------------------------------------------------------------

def move_insert_rejected(seq: list[Gene], flags: list[bool], rng: random.Random) -> list[Gene]:
    """Coge una rueda que no cupo y la adelanta a una posición anterior de la lista."""
    rejected = [i for i, f in enumerate(flags) if not f and i > 0]
    if not rejected:
        return move_swap(seq, flags, rng)
    i = rng.choice(rejected)
    j = rng.randrange(i)
    s = list(seq)
    s.insert(j, s.pop(i))
    return s


def move_reorient(seq: list[Gene], flags: list[bool], rng: random.Random) -> list[Gene]:
    """Cambia la orientación de una rueda."""
    i = rng.randrange(len(seq))
    code, axis = seq[i]
    s = list(seq)
    s[i] = (code, (axis + rng.randrange(1, 3)) % 3)
    return s


def move_swap(seq: list[Gene], flags: list[bool], rng: random.Random) -> list[Gene]:
    """Intercambia dos ruedas de distinto tipo u orientación."""
    s = list(seq)
    for _ in range(20):
        i, j = rng.sample(range(len(s)), 2)
        if s[i] != s[j]:
            s[i], s[j] = s[j], s[i]
            return s
    return s


MOVE_FUNCS = {"insert_rejected": move_insert_rejected, "reorient": move_reorient, "swap": move_swap}


def random_neighbour(seq, flags, rng, weights) -> list[Gene]:
    name = rng.choices(MOVES, weights=[weights[m] for m in MOVES])[0]
    return MOVE_FUNCS[name](seq, flags, rng)


# ---------------------------------------------------------------------------
# Componentes del ILS
# ---------------------------------------------------------------------------

def local_search(ev: Evaluator, current: Evaluation, rng: random.Random,
                 max_fails: int, weights: dict[str, float]) -> Evaluation:
    """Primera mejora con vecinos aleatorios.

    Se prueban vecinos al azar y se acepta el primero que mejora estrictamente.
    La búsqueda termina tras `max_fails` vecinos seguidos sin mejora (óptimo local aproximado).
    """
    flags = placed_flags(current.sequence, current.placements)
    fails = 0
    while fails < max_fails:
        res = ev.evaluate(random_neighbour(current.sequence, flags, rng, weights))
        if res.empty_volume < current.empty_volume - 1e-12:
            current, fails = res, 0
            flags = placed_flags(current.sequence, current.placements)
        else:
            fails += 1
    return current


def perturb(seq: list[Gene], rng: random.Random, strength: int) -> list[Gene]:
    """Aplica `strength` intercambios o cambios de orientación aleatorios a la vez."""
    s = list(seq)
    for _ in range(strength):
        s = (move_swap if rng.random() < 0.5 else move_reorient)(s, [], rng)
    return s


def accept(candidate: Evaluation, current: Evaluation, ties: bool = True) -> bool:
    """Criterio de aceptación: mejor o igual (o solo mejor si `ties` es False)."""
    if ties:
        return candidate.empty_volume <= current.empty_volume + 1e-12
    return candidate.empty_volume < current.empty_volume - 1e-12


# ---------------------------------------------------------------------------
# Algoritmo
# ---------------------------------------------------------------------------

def ils(ev: Evaluator, rng: random.Random, max_fails: int = 20, strength: int = 5,
        w_insert: float = 0.5, w_reorient: float = 0.25, w_swap: float = 0.25,
        accept_ties: bool = True) -> None:
    """Iterated Local Search. Se detiene cuando el Evaluator agota el presupuesto.

    Parámetros:
        max_fails  vecinos seguidos sin mejora para dar por terminada la búsqueda local (K)
        strength   número de cambios aleatorios de la perturbación (k)
        w_*        probabilidad relativa de cada movimiento en la búsqueda local
        accept_ties  True: acepta el nuevo óptimo si es mejor o igual; False: solo si es mejor
    """
    weights = {"insert_rejected": w_insert, "reorient": w_reorient, "swap": w_swap}
    current = ev.evaluate(initial_solution(ev, rng))
    current = local_search(ev, current, rng, max_fails, weights)
    while True:
        candidate = ev.evaluate(perturb(current.sequence, rng, strength))
        candidate = local_search(ev, candidate, rng, max_fails, weights)
        if accept(candidate, current, accept_ties):
            current = candidate
