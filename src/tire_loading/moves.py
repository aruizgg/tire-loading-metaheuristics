"""Movimientos de "sacar y rellenar" sobre una solución con posiciones fijadas.

Una solución es una lista de ruedas en la que las cargadas llevan su posición fijada
(ver "Posiciones fijadas" en decoder.py). Un movimiento saca del camión algunas ruedas
cargadas: les quita la posición y las pone al final de la lista, detrás de las que ya
estaban fuera. Al evaluar la nueva lista, el decodificador deja las demás ruedas donde
estaban y rellena el hueco recorriendo en orden las ruedas que están fuera, hasta que no
entra ninguna más. Así las ruedas que estaban fuera tienen prioridad para ocupar el
hueco, y las que se han sacado solo vuelven a entrar si sigue quedando sitio.

Estos movimientos son comunes y los pueden usar las tres metaheurísticas.
"""
from __future__ import annotations

import math
import random

from .decoder import Gene, _unpack


def loaded_indices(seq: list[Gene]) -> list[int]:
    """Posiciones de la lista que corresponden a ruedas cargadas (con posición fijada)."""
    return [i for i, g in enumerate(seq) if len(g) >= 3 and g[2] is not None]


def remove(seq: list[Gene], indices) -> list[Gene]:
    """Saca del camión las ruedas de `indices`: pierden su posición y pasan al final."""
    out = set(indices)
    kept = [g for i, g in enumerate(seq) if i not in out]
    # (código, eje, sin posición, posición anterior): la posición anterior no se usa para
    # colocar nada; solo indica al decodificador dónde está el hueco
    removed = [(_unpack(seq[i])[0], _unpack(seq[i])[1], None, _unpack(seq[i])[2]) for i in sorted(out)]
    return kept + removed


def remove_one(seq: list[Gene], rng: random.Random) -> list[Gene]:
    """Búsqueda local: saca una rueda cargada elegida al azar."""
    loaded = loaded_indices(seq)
    return remove(seq, [rng.choice(loaded)]) if loaded else list(seq)


def remove_zone(seq: list[Gene], rng: random.Random, size: int) -> list[Gene]:
    """Perturbación: saca una zona del camión, es decir, una rueda cargada elegida al
    azar y sus `size - 1` vecinas más cercanas (por distancia entre centros)."""
    loaded = loaded_indices(seq)
    if not loaded:
        return list(seq)
    c = seq[rng.choice(loaded)][2]
    nearest = sorted(loaded, key=lambda i: math.dist(seq[i][2], c))[:size]
    return remove(seq, nearest)
