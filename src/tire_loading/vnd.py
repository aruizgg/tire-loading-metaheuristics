"""Variable Neighbourhood Descent (VND). Diseño en docs/04_metaheuristicas.md, apartado 3.

    x = solución inicial común (de mayor a menor)
    k = 1
    mientras k <= kmax:
        x' = vecino de x en N_k que mejora (primera mejora, en orden aleatorio)
        si existe:  x = x', k = 1          (volver al primer entorno)
        si no:      k = k + 1              (pasar al siguiente entorno)
    devolver x                             (mínimo local respecto a todos los N_k)

* **Entornos** (`neighborhoods`, en orden, del más pequeño al más grande). Usan las zonas de
  tamaño del ILS (`ils_zonas.size_groups`): la lista se divide en zonas de ruedas grandes,
  medianas y pequeñas, y el intercambio y la inserción no las mezclan.
    - "orient": cambiar la orientación de una rueda (2 por rueda: 360 vecinos).
    - "swap": intercambiar dos ruedas de la misma zona (5 535 vecinos).
    - "insert": sacar una rueda y meterla en otra posición de su zona. Si "swap" también es
      un entorno, se omiten las inserciones a la posición contigua, que son intercambios
      (10 716 vecinos).
    - "exception": pasar una rueda a cualquier hueco de otra zona (21 510 vecinos). Los
      límites de las zonas forman parte de la solución, como en el ILS.
  Con `jump` muy grande hay una sola zona y los entornos son los movimientos comunes sin zonas.
* **Exploración de un entorno** (`search`):
    - "primera" (por defecto): primera mejora. Se recorren todos los vecinos en orden
      aleatorio, sin repetir, y se acepta el primero estrictamente mejor. Si se recorre el
      entorno entero sin mejora, la solución es un mínimo local respecto a él.
    - "mejor": mejor mejora. Se evalúa el entorno entero y se acepta el mejor vecino.
  En los dos casos se saltan los vecinos que seguro dan la misma carga (`moves.is_neutral`),
  que no gastan evaluación.
* **Cambio de entorno** (`variant`), las variantes secuenciales de Duarte et al. (2018) y el
  RVND de Penna et al. (2013):
    - "basico" (B-VND): tras una mejora se vuelve al primer entorno.
    - "pipe" (P-VND): tras una mejora se sigue en el mismo entorno.
    - "ciclico" (C-VND): tras una mejora se pasa al siguiente entorno.
    - "union" (U-VND): un único entorno, la unión de todos, recorrido en orden aleatorio.
    - "aleatorio" (RVND): el siguiente entorno se elige al azar entre los que aún no han
      fallado; tras una mejora vuelven a estar todos.
  Sin mejora se pasa siempre al siguiente entorno (en "pipe" y "ciclico", de forma circular).
  Todas terminan cuando ningún entorno mejora la solución.

Si el VND llega a un mínimo local de todos los entornos antes de que el marco común lo
detenga, termina ahí (motivo de parada "fin del algoritmo"): el VND puro no tiene forma de
salir de él. Con los cuatro entornos no llega a ocurrir, porque recorrer los entornos grandes
cuesta mucho más que la paciencia de 500 evaluaciones.

El criterio de parada, la cuenta de evaluaciones y la mejor solución los gestiona el
Evaluator (framework.py). Los contadores de `ev.stats` describen cómo se repartió el esfuerzo.
"""
from __future__ import annotations

import random
from typing import Callable, Sequence

from .decoder import Gene, initial_sequence, placed_flags
from .framework import Evaluation, Evaluator
from .ils import is_better
from .ils_zonas import EXCEPTION, initial_bounds, move_to_zone, size_groups, zone_of
from .moves import INSERT, ORIENT, SWAP, insert, is_neutral, reorient, swap

NEIGHBORHOODS = (ORIENT, SWAP, INSERT, EXCEPTION)
VARIANTS = ("basico", "pipe", "ciclico", "union", "aleatorio")
SEARCHES = ("primera", "mejor")
UNION = "union"

# Un movimiento de un entorno: (ORIENT, i, eje), (SWAP, i, j), (INSERT, i, j) o
# (EXCEPTION, i, zona de destino, hueco dentro de esa zona).
ZoneMove = tuple


def _count(stats: dict, key: str, n: int = 1) -> None:
    stats[key] = stats.get(key, 0) + n


# ---------------------------------------------------------------------------
# Entornos
# ---------------------------------------------------------------------------

def neighborhood_moves(kind: str, seq: Sequence[Gene], bounds: Sequence[int],
                       adjacent_inserts: bool = True) -> list[ZoneMove]:
    """Todos los movimientos del entorno `kind` para la lista `seq` con zonas `bounds`.

    Con `adjacent_inserts=False` se omiten las inserciones a la posición contigua, que dan
    la misma lista que un intercambio de dos ruedas seguidas.
    """
    n = len(seq)
    zones = range(len(bounds) - 1)
    if kind == ORIENT:
        return [(ORIENT, i, a) for i in range(n) for a in range(3) if a != seq[i][1]]
    if kind == SWAP:
        return [(SWAP, i, j) for z in zones for i in range(bounds[z], bounds[z + 1])
                for j in range(i + 1, bounds[z + 1])]
    if kind == INSERT:
        return [(INSERT, i, j) for z in zones for i in range(bounds[z], bounds[z + 1])
                for j in range(bounds[z], bounds[z + 1])
                if j != i and (adjacent_inserts or abs(i - j) > 1)]
    if kind == EXCEPTION:
        return [(EXCEPTION, i, t, slot) for i in range(n) for t in zones if t != zone_of(i, bounds)
                for slot in range(bounds[t + 1] - bounds[t] + 1)]
    raise ValueError(f"Entorno desconocido: {kind}")


def apply_zone_move(seq: Sequence[Gene], bounds: Sequence[int],
                    move: ZoneMove) -> tuple[list[Gene], tuple[int, ...]]:
    """Lista y límites de las zonas tras aplicar `move` (la lista original no se modifica)."""
    kind = move[0]
    if kind == ORIENT:
        return reorient(seq, move[1], move[2]), tuple(bounds)
    if kind == SWAP:
        return swap(seq, move[1], move[2]), tuple(bounds)
    if kind == INSERT:
        return insert(seq, move[1], move[2]), tuple(bounds)
    if kind == EXCEPTION:
        return move_to_zone(seq, bounds, move[1], move[2], move[3])
    raise ValueError(f"Movimiento desconocido: {kind}")


def explore(ev: Evaluator, rng: random.Random, current: Evaluation, bounds: tuple[int, ...],
            kinds: Sequence[str], search: str = "primera", adjacent_inserts: bool = True):
    """Explora el entorno formado por los movimientos de `kinds` alrededor de `current`.

    Los vecinos se recorren en orden aleatorio y sin repetir. Con `search="primera"` se
    devuelve el primero estrictamente mejor; con "mejor", el mejor de todo el entorno.
    Devuelve (evaluación, límites, tipo de movimiento), o None si ningún vecino mejora
    `current`: entonces es un mínimo local respecto a este entorno.
    """
    moves = [m for k in kinds for m in neighborhood_moves(k, current.sequence, bounds, adjacent_inserts)]
    rng.shuffle(moves)
    loaded = placed_flags(current.sequence, current.placements)
    found = None
    for move in moves:
        seq, b = apply_zone_move(current.sequence, bounds, move)
        if is_neutral(current.sequence, seq, loaded):
            continue                                     # misma carga: no gasta evaluación
        res = ev.evaluate(seq)
        _count(ev.stats, f"evaluaciones_{move[0]}")
        if is_better(res, found[0] if found else current):
            found = (res, b, move[0])
            if search == "primera":
                break
    return found


# ---------------------------------------------------------------------------
# Cambio de entorno
# ---------------------------------------------------------------------------

def change_neighborhoods(explore_k: Callable[[int], bool], kmax: int, variant: str,
                         rng: random.Random) -> None:
    """Recorre los entornos 0 … kmax-1 según `variant` hasta que ninguno mejora.

    `explore_k(k)` explora el entorno k y devuelve True si se ha movido a un vecino mejor.
    Para "union", el que llama pasa un único entorno (kmax = 1) y se trata como "basico".
    """
    if variant == "aleatorio":                           # RVND
        pending = list(range(kmax))
        while pending:
            k = rng.choice(pending)
            if explore_k(k):
                pending = list(range(kmax))
            else:
                pending.remove(k)
        return
    k = 0
    fails = 0                                            # entornos seguidos sin mejora
    while fails < kmax:
        if explore_k(k):
            fails = 0
            if variant in ("basico", "union"):
                k = 0
            elif variant == "ciclico":
                k = (k + 1) % kmax
            # "pipe": se sigue en el mismo entorno
        else:
            fails += 1
            k = (k + 1) % kmax


# ---------------------------------------------------------------------------
# Algoritmo
# ---------------------------------------------------------------------------

def vnd(ev: Evaluator, rng: random.Random, neighborhoods: str = "orient,swap,insert,exception",
        variant: str = "basico", search: str = "primera", jump: float = 2.0) -> None:
    """Variable Neighbourhood Descent. Termina en un mínimo local de todos los entornos o
    cuando el marco común lanza StopSearch.

    Parámetros:
        neighborhoods: entornos en orden, separados por comas, de entre
            "orient", "swap", "insert" y "exception" (ver el docstring del módulo).
        variant: cambio de entorno: "basico" (B-VND), "pipe" (P-VND), "ciclico" (C-VND),
            "union" (U-VND) o "aleatorio" (RVND).
        search: exploración de cada entorno: "primera" (primera mejora, en orden
            aleatorio) o "mejor" (mejor mejora).
        jump: cociente de volumen entre tipos consecutivos a partir del cual empieza otro
            grupo de tamaño (como en el ILS). Con un valor muy grande hay una sola zona.
    """
    kinds = [k.strip() for k in neighborhoods.split(",") if k.strip()]
    if not kinds:
        raise ValueError("Hace falta al menos un entorno")
    unknown = [k for k in kinds if k not in NEIGHBORHOODS]
    if unknown:
        raise ValueError(f"Entornos desconocidos {unknown}; deben ser de {NEIGHBORHOODS}")
    if len(set(kinds)) != len(kinds):
        raise ValueError("Hay entornos repetidos")
    if variant not in VARIANTS:
        raise ValueError(f"variant debe ser una de {VARIANTS}")
    if search not in SEARCHES:
        raise ValueError(f"search debe ser una de {SEARCHES}")
    stats = ev.stats
    groups = size_groups(ev.instance, jump)
    stats["grupos"] = "/".join(",".join(g) for g in groups)
    stats["entornos"] = ",".join(kinds)
    adjacent_inserts = SWAP not in kinds
    lists = [kinds] if variant == UNION else [[k] for k in kinds]
    names = [UNION] if variant == UNION else kinds
    state = {"current": ev.evaluate(initial_sequence(ev.instance, rng, "mayor_a_menor")),
             "bounds": initial_bounds(ev.instance, groups)}
    _count(stats, "evaluaciones_inicial")

    def explore_k(k: int) -> bool:
        _count(stats, f"exploraciones_{names[k]}")
        found = explore(ev, rng, state["current"], state["bounds"], lists[k], search, adjacent_inserts)
        if found is None:
            _count(stats, f"agotados_{names[k]}")       # mínimo local respecto a este entorno
            return False
        state["current"], state["bounds"], kind = found
        _count(stats, f"mejoras_{kind}")
        stats["limites_zonas"] = list(state["bounds"])
        return True

    change_neighborhoods(explore_k, len(lists), variant, rng)
    stats["minimo_local_de_todos"] = True                # solo si el marco no lo ha detenido antes
