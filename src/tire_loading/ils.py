"""Iterated Local Search (ILS) para el problema de carga de ruedas.

Esquema:
    s  = búsqueda_local(solución inicial aleatoria)
    repetir hasta que el marco detenga la ejecución:
        s' = perturbación(s)                   (exploración: k cambios aleatorios a la vez)
        s' = búsqueda_local(s')                (explotación: primera mejora con vecinos aleatorios)
        si s' es mejor o igual que s: s = s'   (criterio de aceptación)

Una solución es una lista con las 180 unidades del inventario, cada una con su
orientación (ver docs/02_decodificador.md). La mejor solución encontrada y el criterio
de parada los gestiona el Evaluator del marco común (docs/03_marco_experimental.md).
"""
from __future__ import annotations

import random

from .decoder import Gene, placed_flags, random_sequence
from .framework import Evaluation, Evaluator

MOVES = ("insert_rejected", "reorient", "swap")


# ---------------------------------------------------------------------------
# Solución inicial
# ---------------------------------------------------------------------------

def initial_solution(ev: Evaluator, rng: random.Random) -> list[Gene]:
    """Las 180 unidades en orden aleatorio, con orientaciones aleatorias."""
    return random_sequence(ev.instance, rng)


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


def accept(candidate: Evaluation, current: Evaluation) -> bool:
    """Criterio de aceptación: mejor o igual."""
    return candidate.empty_volume <= current.empty_volume + 1e-12


# ---------------------------------------------------------------------------
# Algoritmo
# ---------------------------------------------------------------------------

def ils(ev: Evaluator, rng: random.Random, max_fails: int = 100, strength: int = 5,
        w_insert: float = 0.2, w_reorient: float = 0.4, w_swap: float = 0.4) -> None:
    """Iterated Local Search. Se detiene cuando el Evaluator aplica el criterio de parada.

    Parámetros:
        max_fails  vecinos seguidos sin mejora para dar por terminada la búsqueda local (K)
        strength   número de cambios aleatorios de la perturbación (k)
        w_*        probabilidad relativa de cada movimiento en la búsqueda local

    En ev.stats se anotan las perturbaciones realizadas y cuántas se aceptaron.
    """
    weights = {"insert_rejected": w_insert, "reorient": w_reorient, "swap": w_swap}
    ev.stats.update(perturbations=0, accepted=0)
    current = ev.evaluate(initial_solution(ev, rng))
    current = local_search(ev, current, rng, max_fails, weights)
    while True:
        ev.stats["perturbations"] += 1
        candidate = ev.evaluate(perturb(current.sequence, rng, strength))
        candidate = local_search(ev, candidate, rng, max_fails, weights)
        if accept(candidate, current):
            current = candidate
            ev.stats["accepted"] += 1
