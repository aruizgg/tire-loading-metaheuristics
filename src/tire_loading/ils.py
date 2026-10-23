"""Iterated Local Search (ILS) con movimientos de sacar y rellenar.

Esquema:
    s  = carga inicial                         (lista aleatoria construida con el decodificador T2)
    s  = búsqueda_local(s)
    repetir hasta que el marco detenga la ejecución:
        s' = perturbación(s)                   (exploración, ver abajo)
        s' = búsqueda_local(s')                (explotación: sacar una rueda y rellenar, primera mejora)
        si s' es mejor o igual que s: s = s'   (criterio de aceptación)

Perturbación (`perturbation`):
    "zone"     vaciar una zona de `strength` ruedas vecinas y rellenar (versión 2).
    "segment"  sacar un segmento de la lista: `strength` ruedas cargadas consecutivas en
               el orden de la lista, a partir de una elegida al azar, y rellenar. Las ruedas
               de fuera del segmento, antes y después, conservan su posición.

La solución es una carga con posiciones fijadas (docs/02_decodificador.md, apartado 7):
la metaheurística decide qué ruedas sacar y el decodificador rellena el hueco con las
ruedas que están fuera. Requiere Evaluator(..., anchor=True).
"""
from __future__ import annotations

import random

from .decoder import random_sequence
from .framework import Evaluation, Evaluator
from .moves import loaded_indices, remove, remove_one, remove_zone


def initial_solution(ev: Evaluator, rng: random.Random):
    """Las 180 unidades en orden aleatorio, con orientaciones aleatorias."""
    return random_sequence(ev.instance, rng)


def local_search(ev: Evaluator, current: Evaluation, rng: random.Random, max_fails: int) -> Evaluation:
    """Primera mejora: saca una rueda al azar y rellena; acepta el primer vecino que mejora
    estrictamente. Termina tras `max_fails` vecinos seguidos sin mejora."""
    fails = 0
    while fails < max_fails:
        res = ev.evaluate(remove_one(current.sequence, rng))
        if res.empty_volume < current.empty_volume - 1e-12:
            current, fails = res, 0
        else:
            fails += 1
    return current


def remove_segment(seq: list, rng: random.Random, length: int) -> list:
    """Saca del camión `length` ruedas cargadas consecutivas en el orden de la lista."""
    loaded = loaded_indices(seq)
    if not loaded:
        return list(seq)
    length = min(length, len(loaded))
    start = rng.randrange(len(loaded) - length + 1)
    return remove(seq, loaded[start:start + length])


def perturb(ev: Evaluator, current: Evaluation, rng: random.Random, strength: int,
            perturbation: str = "zone") -> Evaluation:
    """Perturbación (se acepta aunque empeore): vaciar una zona o sacar un segmento de la lista."""
    if perturbation == "segment":
        return ev.evaluate(remove_segment(current.sequence, rng, strength))
    return ev.evaluate(remove_zone(current.sequence, rng, strength))


def accept(candidate: Evaluation, current: Evaluation) -> bool:
    """Criterio de aceptación: mejor o igual."""
    return candidate.empty_volume <= current.empty_volume + 1e-12


def ils(ev: Evaluator, rng: random.Random, max_fails: int = 100, strength: int = 5,
        perturbation: str = "zone") -> None:
    """Iterated Local Search. Se detiene cuando el Evaluator aplica el criterio de parada.

    Parámetros:
        max_fails  vecinos seguidos sin mejora para dar por terminada la búsqueda local (K)
        strength   número de ruedas que se sacan en la perturbación (k): tamaño de la zona
                   o longitud del segmento
        perturbation  "zone" (vaciar una zona por cercanía) o "segment" (sacar un segmento de la lista)

    En ev.stats se anotan las perturbaciones realizadas y cuántas se aceptaron.
    """
    if not ev.anchor:
        raise ValueError("el ILS necesita Evaluator(..., anchor=True) (posiciones fijadas)")
    ev.stats.update(perturbations=0, accepted=0)
    current = ev.evaluate(initial_solution(ev, rng))
    current = local_search(ev, current, rng, max_fails)
    while True:
        ev.stats["perturbations"] += 1
        candidate = perturb(ev, current, rng, strength, perturbation)
        candidate = local_search(ev, candidate, rng, max_fails)
        if accept(candidate, current):
            current = candidate
            ev.stats["accepted"] += 1
