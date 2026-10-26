"""ILS por zonas de tamaño (variante en estudio; docs/04_metaheuristicas.md).

Motivación: el resultado del ILS depende mucho de la solución inicial, y la misma lista
ordenada con las ruedas grandes primero ya es mejor que el final del ILS desde una lista
aleatoria. Esta variante aprovecha esa estructura:

* **Grupos de tamaño.** Los tipos se ordenan por volumen y se separan donde el volumen se
  multiplica por más de `jump` (2 por defecto). Con los datos del enunciado salen tres
  grupos: R10-R12, R6-R9 y R1-R5. Los grupos se calculan a partir de las dimensiones; el
  programa no lee la categoría de las ruedas.
* **Zonas.** La lista se divide en zonas seguidas, una por grupo, de mayor a menor. Cada
  rueda está en una zona; los límites de las zonas forman parte de la solución.
* **Solución inicial.** La lista aleatoria ordenada por volumen de mayor a menor (orden
  estable: las orientaciones siguen siendo aleatorias). Cada zona empieza con su grupo.
* **Búsqueda local** (primera mejora, termina tras `max_fails` vecinos seguidos sin mejora),
  sobre toda la lista, con cuatro movimientos:
    - giro: cambiar la orientación de cualquier rueda;
    - intercambio dentro de la zona;
    - inserción dentro de la zona;
    - excepción (probabilidad `p_exception`): pasar una rueda a una posición al azar de
      otra zona, p. ej. una rueda grande al final (solo entra si queda hueco) o una
      pequeña entre las grandes. Sacarla de su zona no la excluye de la carga: el
      decodificador la sigue intentando colocar en su nueva posición.
  Los otros tres movimientos se reparten el resto de la probabilidad a partes iguales, y
  se descartan los cambios que seguro no alteran la carga (`moves.is_neutral`).
* **Perturbación.** Barajar un tramo de `segment` ruedas dentro de una zona, empezando en
  una rueda cargada elegida al azar, y sortear de nuevo sus orientaciones.
* **Aceptación.** Mejor o igual.
"""
from __future__ import annotations

import bisect
import random
from typing import Sequence

from .decoder import Gene, initial_sequence, placed_flags
from .framework import Evaluation, Evaluator
from .ils import is_better, is_not_worse
from .moves import INSERT, ORIENT, SWAP, insert, is_neutral, reorient, swap

EXCEPTION = "exception"


def _count(stats: dict, key: str, n: int = 1) -> None:
    stats[key] = stats.get(key, 0) + n


def size_groups(instance, jump: float = 2.0) -> list[list[str]]:
    """Tipos agrupados por volumen, de mayor a menor: se corta donde el volumen
    se multiplica por más de `jump` entre un tipo y el siguiente."""
    types = sorted(instance.types, key=lambda t: t.volume, reverse=True)
    groups = [[types[0].code]]
    for prev, t in zip(types, types[1:]):
        if prev.volume / t.volume > jump:
            groups.append([])
        groups[-1].append(t.code)
    return groups


def initial_bounds(instance, groups: list[list[str]]) -> tuple[int, ...]:
    """Límites de las zonas para una lista ordenada por grupos: (0, n1, n1+n2, ..., n)."""
    units = {t.code: t.units for t in instance.types}
    bounds = [0]
    for g in groups:
        bounds.append(bounds[-1] + sum(units[c] for c in g))
    return tuple(bounds)


def zone_of(pos: int, bounds: Sequence[int]) -> int:
    """Zona de la posición `pos` (las zonas vacías se saltan)."""
    return bisect.bisect_right(bounds, pos) - 1


def move_to_zone(seq: Sequence[Gene], bounds: Sequence[int], i: int, zone: int,
                 slot: int) -> tuple[list[Gene], tuple[int, ...]]:
    """Saca la rueda de la posición i y la deja en el hueco `slot` (0 = antes de la
    primera rueda) de la zona `zone`. Devuelve la lista y los límites nuevos."""
    s = [(g[0], g[1]) for g in seq]
    b = list(bounds)
    z = zone_of(i, b)
    gene = s.pop(i)
    if zone > z:
        for k in range(z + 1, zone + 1):            # las zonas intermedias empiezan una antes
            b[k] -= 1
        pos = b[zone] + slot
    else:
        for k in range(zone + 1, z + 1):            # las zonas intermedias empiezan una después
            b[k] += 1
        pos = b[zone] + slot
    s.insert(pos, gene)
    return s, tuple(b)


def random_zone_move(seq: Sequence[Gene], bounds: Sequence[int], loaded: Sequence[bool],
                     rng: random.Random, p_exception: float, weights: Sequence[float] = (1.0, 1.0, 1.0),
                     max_tries: int = 10_000):
    """Vecino al azar que respeta las zonas: (lista, límites, tipo de movimiento).

    Con probabilidad `p_exception` el movimiento es una excepción; si no, intercambio,
    inserción o giro con pesos relativos `weights` (en ese orden; iguales por defecto).
    """
    s = [(g[0], g[1]) for g in seq]
    n = len(s)
    zones = len(bounds) - 1
    if zones > 1 and rng.random() < p_exception:
        kind = EXCEPTION
    elif weights[0] == weights[1] == weights[2]:
        kind = rng.choice((SWAP, INSERT, ORIENT))          # así se reproducen las ejecuciones anteriores
    else:
        kind = rng.choices((SWAP, INSERT, ORIENT), weights=weights)[0]
    for _ in range(max_tries):
        i = rng.randrange(n)
        b = tuple(bounds)
        if kind == ORIENT:
            new = reorient(s, i, rng.choice([a for a in range(3) if a != s[i][1]]))
        elif kind in (SWAP, INSERT):
            z = zone_of(i, b)
            lo, hi = b[z], b[z + 1]
            if hi - lo < 2:
                continue
            j = rng.randrange(lo, hi - 1)
            j += j >= i
            new = swap(s, i, j) if kind == SWAP else insert(s, i, j)
        else:
            z = zone_of(i, b)
            target = rng.choice([k for k in range(zones) if k != z])
            size = b[target + 1] - b[target]
            new, b = move_to_zone(s, b, i, target, rng.randrange(size + 1))
        if not is_neutral(s, new, loaded):
            return new, b, kind
    raise RuntimeError(f"No se ha encontrado ningún movimiento '{kind}' que pueda alterar la carga")


def local_search_zones(ev: Evaluator, rng: random.Random, current: Evaluation, bounds: tuple[int, ...],
                       max_fails: int, p_exception: float,
                       weights: Sequence[float] = (1.0, 1.0, 1.0)) -> tuple[Evaluation, tuple[int, ...]]:
    """Primera mejora con los movimientos por zonas; termina tras `max_fails` fallos seguidos."""
    _count(ev.stats, "busquedas_locales")
    loaded = placed_flags(current.sequence, current.placements)
    fails = 0
    while fails < max_fails:
        seq, b, kind = random_zone_move(current.sequence, bounds, loaded, rng, p_exception, weights)
        res = ev.evaluate(seq)
        _count(ev.stats, "evaluaciones_bl")
        if is_better(res, current):
            current, bounds = res, b
            loaded = placed_flags(current.sequence, current.placements)
            fails = 0
            _count(ev.stats, f"mejoras_bl_{kind}")
        else:
            fails += 1
    return current, bounds


def perturb_zones(seq: Sequence[Gene], bounds: Sequence[int], loaded: Sequence[bool], rng: random.Random,
                  segment: int, max_tries: int = 100) -> list[Gene]:
    """Baraja un tramo de `segment` ruedas dentro de una zona (empieza en una rueda cargada
    al azar) y sortea de nuevo sus orientaciones. Si la zona es más corta, el tramo es la zona."""
    s = [(g[0], g[1]) for g in seq]
    starts = [k for k, f in enumerate(loaded) if f]
    if not starts:
        raise ValueError("No hay ruedas cargadas")
    for _ in range(max_tries):
        start = rng.choice(starts)
        z = zone_of(start, bounds)
        lo, hi = bounds[z], bounds[z + 1]
        if hi - lo < 2:
            continue
        a = max(lo, min(start, hi - segment))
        e = min(hi, a + segment)
        block = s[a:e]
        rng.shuffle(block)
        block = [(code, rng.randrange(3)) for code, _ in block]
        new = s[:a] + block + s[e:]
        if not is_neutral(s, new, loaded):
            return new
    raise RuntimeError("No se ha encontrado ninguna perturbación que pueda alterar la carga")


def ils_zonas(ev: Evaluator, rng: random.Random, max_fails: int = 25, segment: int = 10,
              p_exception: float = 0.1, jump: float = 2.0,
              w_swap: float = 1.0, w_insert: float = 1.0, w_orient: float = 2.5) -> None:
    """ILS por zonas de tamaño. Se ejecuta hasta que el marco común lanza StopSearch.

    Parámetros:
        max_fails: K, vecinos seguidos sin mejora con los que termina la búsqueda local.
        segment: ruedas del tramo que baraja la perturbación (dentro de una zona).
        p_exception: probabilidad del movimiento de excepción (pasar una rueda a otra zona).
        jump: cociente de volumen entre tipos consecutivos a partir del cual empieza otro grupo.
        w_swap, w_insert, w_orient: pesos relativos del intercambio, la inserción y el giro,
            que se reparten la probabilidad que no es de la excepción. Por defecto (ajuste,
            ronda 2): giro 50 %, intercambio e inserción 20 % cada uno.
    """
    if max_fails < 1:
        raise ValueError("max_fails debe ser al menos 1")
    if not 0 <= p_exception < 1:
        raise ValueError("p_exception debe estar entre 0 y 1")
    weights = (w_swap, w_insert, w_orient)
    if min(weights) < 0 or sum(weights) <= 0:
        raise ValueError("Los pesos de los movimientos deben ser no negativos y no todos nulos")
    stats = ev.stats
    groups = size_groups(ev.instance, jump)
    stats["grupos"] = "/".join(",".join(g) for g in groups)
    bounds = initial_bounds(ev.instance, groups)
    current = ev.evaluate(initial_sequence(ev.instance, rng, "mayor_a_menor"))
    _count(stats, "evaluaciones_inicial")
    current, bounds = local_search_zones(ev, rng, current, bounds, max_fails, p_exception, weights)
    while True:
        loaded = placed_flags(current.sequence, current.placements)
        candidate = ev.evaluate(perturb_zones(current.sequence, bounds, loaded, rng, segment))
        _count(stats, "perturbaciones")
        _count(stats, "evaluaciones_perturbacion")
        candidate, cand_bounds = local_search_zones(ev, rng, candidate, bounds, max_fails, p_exception, weights)
        if is_better(candidate, current):
            _count(stats, "aceptadas_mejor")
        elif is_not_worse(candidate, current):
            _count(stats, "aceptadas_igual")
        else:
            _count(stats, "rechazadas")
            continue
        current, bounds = candidate, cand_bounds
        stats["limites_zonas"] = list(bounds)                      # los de la solución actual
