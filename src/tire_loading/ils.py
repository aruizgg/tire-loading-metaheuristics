"""Iterated Local Search (ILS). Diseño en docs/04_metaheuristicas.md, apartado 2.

    s = búsqueda_local(solución inicial aleatoria)
    repetir hasta que el marco común detenga la ejecución:
        s' = búsqueda_local(perturbación(s))
        si s' es mejor o igual que s:  s = s'

* Búsqueda local (explotación): primera mejora con los movimientos comunes (moves.py).
  Se prueba un vecino al azar y, si mejora estrictamente, se sigue desde él; termina
  tras `max_fails` vecinos seguidos sin mejora (K en la documentación).
* Perturbación (exploración): baraja un tramo de `segment` ruedas que empieza en una
  rueda cargada elegida al azar. No cambia las orientaciones.
* Aceptación: el nuevo óptimo local sustituye al actual si es mejor o igual.

El criterio de parada, la cuenta de evaluaciones y la mejor solución los gestiona el
Evaluator (framework.py): cuando se cumple la parada, `evaluate` lanza StopSearch y la
ejecución termina. Los contadores de `ev.stats` describen cómo se repartió el esfuerzo.
"""
from __future__ import annotations

import random
from typing import Sequence

from .decoder import Gene, placed_flags, random_sequence
from .framework import Evaluation, Evaluator
from .moves import is_neutral, random_neighbor

TOL = 1e-12   # la misma tolerancia que usa el Evaluator para decidir si una solución mejora


def is_better(a: Evaluation, b: Evaluation) -> bool:
    """True si `a` deja estrictamente menos espacio vacío que `b`."""
    return a.empty_volume < b.empty_volume - TOL


def is_not_worse(a: Evaluation, b: Evaluation) -> bool:
    """True si `a` es mejor o igual que `b`."""
    return a.empty_volume <= b.empty_volume + TOL


def _count(stats: dict, key: str, n: int = 1) -> None:
    stats[key] = stats.get(key, 0) + n


def local_search(ev: Evaluator, rng: random.Random, current: Evaluation, max_fails: int) -> Evaluation:
    """Búsqueda local de primera mejora a partir de `current` (ya evaluada).

    Prueba vecinos al azar (`random_neighbor`: intercambio, inserción o cambio de
    orientación con probabilidad 1/3) y se queda con el primero que mejora
    estrictamente. Los empates no se aceptan y cuentan como fallo. Termina tras
    `max_fails` vecinos seguidos sin mejora y devuelve el óptimo local.
    """
    _count(ev.stats, "busquedas_locales")
    loaded = placed_flags(current.sequence, current.placements)
    fails = 0
    while fails < max_fails:
        seq, move = random_neighbor(current.sequence, loaded, rng)
        res = ev.evaluate(seq)
        _count(ev.stats, "evaluaciones_bl")
        if is_better(res, current):
            current = res
            loaded = placed_flags(current.sequence, current.placements)
            fails = 0
            _count(ev.stats, f"mejoras_bl_{move.kind}")
        else:
            fails += 1
    return current


def perturb(seq: Sequence[Gene], loaded: Sequence[bool], rng: random.Random,
            segment: int, max_tries: int = 100) -> list[Gene]:
    """Baraja un tramo de `segment` ruedas que empieza en una rueda cargada elegida al azar.

    Si el tramo se saliera de la lista, se desplaza para que termine en la última rueda,
    de modo que siempre tiene `segment` ruedas. Las orientaciones no cambian. Si el
    barajado no puede alterar la carga (`is_neutral`: p. ej., solo reordena ruedas
    iguales), se repite.
    """
    s = [(g[0], g[1]) for g in seq]
    n = len(s)
    if len(loaded) != n:
        raise ValueError("`loaded` debe tener una entrada por cada rueda de la lista")
    if segment < 2:
        raise ValueError("El tramo debe tener al menos 2 ruedas")
    length = min(segment, n)
    starts = [k for k, f in enumerate(loaded) if f]
    if not starts:
        raise ValueError("No hay ruedas cargadas")
    for _ in range(max_tries):
        start = min(rng.choice(starts), n - length)
        block = s[start:start + length]
        rng.shuffle(block)
        new = s[:start] + block + s[start + length:]
        if not is_neutral(s, new, loaded):
            return new
    raise RuntimeError("No se ha encontrado ninguna perturbación que pueda alterar la carga")


def ils(ev: Evaluator, rng: random.Random, max_fails: int = 50, segment: int = 10) -> None:
    """Iterated Local Search. Se ejecuta hasta que el marco común lanza StopSearch.

    Parámetros:
        max_fails: K, vecinos seguidos sin mejora con los que termina la búsqueda local.
        segment: número de ruedas del tramo que baraja la perturbación.
    """
    if max_fails < 1:
        raise ValueError("max_fails debe ser al menos 1")
    stats = ev.stats
    current = ev.evaluate(random_sequence(ev.instance, rng))       # solución inicial aleatoria
    _count(stats, "evaluaciones_inicial")
    current = local_search(ev, rng, current, max_fails)
    while True:
        loaded = placed_flags(current.sequence, current.placements)
        candidate = ev.evaluate(perturb(current.sequence, loaded, rng, segment))
        _count(stats, "perturbaciones")
        _count(stats, "evaluaciones_perturbacion")
        candidate = local_search(ev, rng, candidate, max_fails)
        if is_better(candidate, current):
            _count(stats, "aceptadas_mejor")
        elif is_not_worse(candidate, current):
            _count(stats, "aceptadas_igual")
        else:
            _count(stats, "rechazadas")
            continue
        current = candidate
