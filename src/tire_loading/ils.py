"""Iterated Local Search (ILS). Diseño en docs/04_metaheuristicas.md, apartado 2.

    s = búsqueda_local(solución inicial aleatoria)
    repetir hasta que el marco común detenga la ejecución:
        s' = búsqueda_local(perturbación(s))
        si s' es mejor o igual que s:  s = s'

* Búsqueda local (explotación): primera mejora con los movimientos comunes (moves.py).
  Se prueba un vecino al azar y, si mejora estrictamente, se sigue desde él; termina
  tras `max_fails` vecinos seguidos sin mejora (K en la documentación).
* Perturbación (exploración): baraja un tramo de `segment` ruedas que empieza en una
  rueda cargada. No cambia las orientaciones. Dónde empieza el tramo depende de
  `perturbation`:
    - "aleatoria": en una rueda cargada cualquiera de la lista.
    - "creciente": la lista se divide en `levels` zonas y el tramo empieza en una rueda
      cargada de la zona del nivel actual. El nivel 1 es la zona más cercana a la puerta
      (final de la lista: perturbación suave) y el último, el fondo del camión (principio
      de la lista: perturbación fuerte). Si la perturbación seguida de la búsqueda local
      mejora la solución actual, se vuelve al nivel 1; si no, se sube un nivel (tras el
      último se vuelve al 1).
    - "decreciente": igual, pero en sentido contrario: se empieza en el último nivel
      (fondo), se baja un nivel cada vez que no mejora y se vuelve al último al mejorar.
  La búsqueda local sigue actuando sobre toda la lista.
* Aceptación (`acceptance`):
    - "mejor_o_igual": el nuevo óptimo local sustituye al actual si es mejor o igual.
      Con `temperature` > 0, si es peor también puede sustituirlo, con probabilidad
      exp(-Δ / temperature), donde Δ son los puntos de aprovechamiento que se pierden
      (criterio de Metropolis con temperatura constante): cuanto peor, más improbable.
    - "siempre": el nuevo óptimo local siempre sustituye al actual (random walk).
  La mejor solución encontrada la guarda siempre el Evaluator, aunque la actual empeore.

El criterio de parada, la cuenta de evaluaciones y la mejor solución los gestiona el
Evaluator (framework.py): cuando se cumple la parada, `evaluate` lanza StopSearch y la
ejecución termina. Los contadores de `ev.stats` describen cómo se repartió el esfuerzo.
"""
from __future__ import annotations

import math
import random
from typing import Sequence

from .decoder import Gene, initial_sequence, placed_flags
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


def level_window(n: int, levels: int, level: int) -> tuple[int, int]:
    """Posiciones [inicio, fin) de la zona del nivel `level` (1 = final de la lista)."""
    if not 1 <= level <= levels:
        raise ValueError("Nivel fuera de rango")
    edges = [round(i * n / levels) for i in range(levels + 1)]
    z = levels - level                     # zona contando desde el principio de la lista
    return edges[z], edges[z + 1]


def perturb(seq: Sequence[Gene], loaded: Sequence[bool], rng: random.Random,
            segment: int, window: tuple[int, int] | None = None, max_tries: int = 100) -> list[Gene]:
    """Baraja un tramo de `segment` ruedas que empieza en una rueda cargada elegida al azar.

    Si se indica `window` = (inicio, fin), el tramo empieza en una rueda cargada de esas
    posiciones; si no hay ninguna, en la última rueda cargada anterior a la zona. Si el
    tramo se saliera de la lista, se desplaza para que termine en la última rueda, de
    modo que siempre tiene `segment` ruedas. Las orientaciones no cambian. Si el barajado
    no puede alterar la carga (`is_neutral`: p. ej., solo reordena ruedas iguales), se repite.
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
    if window is not None:
        lo, hi = window
        inside = [k for k in starts if lo <= k < hi]
        before = [k for k in starts if k < hi]
        starts = inside or before[-1:] or starts
    for _ in range(max_tries):
        start = min(rng.choice(starts), n - length)
        block = s[start:start + length]
        rng.shuffle(block)
        new = s[:start] + block + s[start + length:]
        if not is_neutral(s, new, loaded):
            return new
    raise RuntimeError("No se ha encontrado ninguna perturbación que pueda alterar la carga")


PERTURBATIONS = ("aleatoria", "creciente", "decreciente")
ACCEPTANCES = ("mejor_o_igual", "siempre")
INITS = ("aleatoria", "mayor_a_menor")


def ils(ev: Evaluator, rng: random.Random, max_fails: int = 50, segment: int = 10,
        temperature: float = 0.0, perturbation: str = "aleatoria", levels: int = 6,
        acceptance: str = "mejor_o_igual", init: str = "aleatoria") -> None:
    """Iterated Local Search. Se ejecuta hasta que el marco común lanza StopSearch.

    Parámetros:
        max_fails: K, vecinos seguidos sin mejora con los que termina la búsqueda local.
        segment: número de ruedas del tramo que baraja la perturbación.
        temperature: T, en puntos de aprovechamiento. 0 (por defecto): solo se aceptan
            óptimos mejores o iguales. Con T > 0, un óptimo Δ puntos peor se acepta con
            probabilidad exp(-Δ / T).
        perturbation: "aleatoria" (el tramo empieza en cualquier rueda cargada),
            "creciente" (por niveles, de la puerta al fondo) o "decreciente" (del fondo a
            la puerta); ver el docstring del módulo.
        levels: número de zonas de la perturbación por niveles.
        acceptance: "mejor_o_igual" (con `temperature` opcional) o "siempre" (random walk).
        init: solución inicial, "aleatoria" o "mayor_a_menor" (ver `initial_sequence`).
    """
    if max_fails < 1:
        raise ValueError("max_fails debe ser al menos 1")
    if temperature < 0:
        raise ValueError("temperature no puede ser negativa")
    if perturbation not in PERTURBATIONS:
        raise ValueError(f"perturbation debe ser una de {PERTURBATIONS}")
    if levels < 1:
        raise ValueError("levels debe ser al menos 1")
    if acceptance not in ACCEPTANCES:
        raise ValueError(f"acceptance debe ser una de {ACCEPTANCES}")
    if acceptance == "siempre" and temperature > 0:
        raise ValueError("Con acceptance='siempre' no se usa temperature")
    stats = ev.stats
    truck_volume = ev.instance.truck.volume
    by_levels = perturbation != "aleatoria"
    first, last, step = (1, levels, 1) if perturbation == "creciente" else (levels, 1, -1)
    level = first
    if init not in INITS:
        raise ValueError(f"init debe ser una de {INITS}")
    current = ev.evaluate(initial_sequence(ev.instance, rng, init))   # solución inicial
    _count(stats, "evaluaciones_inicial")
    current = local_search(ev, rng, current, max_fails)
    while True:
        loaded = placed_flags(current.sequence, current.placements)
        window = level_window(len(current.sequence), levels, level) if by_levels else None
        candidate = ev.evaluate(perturb(current.sequence, loaded, rng, segment, window))
        _count(stats, "perturbaciones")
        _count(stats, "evaluaciones_perturbacion")
        if by_levels:
            _count(stats, f"perturbaciones_nivel{level}")
        candidate = local_search(ev, rng, candidate, max_fails)
        if by_levels:                                                # siguiente nivel
            if is_better(candidate, current):
                _count(stats, f"mejoras_nivel{level}")
                level = first
            elif level == last:
                _count(stats, "vueltas")
                level = first
            else:
                level += step
        if is_better(candidate, current):
            _count(stats, "aceptadas_mejor")
        elif is_not_worse(candidate, current):
            _count(stats, "aceptadas_igual")
        else:
            delta = 100 * (candidate.empty_volume - current.empty_volume) / truck_volume   # puntos que se pierden
            stats["delta_peores_total"] = stats.get("delta_peores_total", 0.0) + delta
            # Con T = 0 no se consume el generador: los resultados son los mismos que sin este criterio.
            if acceptance == "siempre":
                _count(stats, "aceptadas_peor")
            elif temperature > 0 and rng.random() < math.exp(-delta / temperature):
                _count(stats, "aceptadas_peor")
            else:
                _count(stats, "rechazadas")
                continue
        current = candidate
        gap = 100 * (current.empty_volume - ev.best.empty_volume) / truck_volume   # puntos por debajo de la mejor
        if gap > TOL:
            stats["distancia_al_mejor_total"] = stats.get("distancia_al_mejor_total", 0.0) + gap
            stats["distancia_max_al_mejor"] = max(stats.get("distancia_max_al_mejor", 0.0), gap)
