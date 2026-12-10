"""Recocido simulado (RS) sobre la lista de ruedas (docs/04_metaheuristicas.md).

Usa el mismo marco que ILS y VND: la solución es la lista ordenada de ruedas, cada
lista se evalúa con el `Evaluator` común (mismo decodificador, misma función objetivo),
los vecinos se generan con los movimientos comunes (intercambio, inserción, cambio de
orientación) y el criterio de parada lo impone el marco (estancamiento o tope).

Lo propio del recocido es la regla de aceptación: un vecino peor se acepta con
probabilidad exp(Δ / T), donde Δ es la variación del volumen cargado normalizada por el
volumen medio de una rueda, y T baja geométricamente.
"""
from __future__ import annotations

import math
import random

from .decoder import initial_sequence, placed_flags
from .framework import Evaluator
from .moves import random_neighbor

SCHEDULES = ("geometrico",)


def mean_tire_volume(instance) -> float:
    """Volumen medio de una unidad del inventario (m³), para normalizar Δ."""
    units = sum(t.units for t in instance.types)
    return instance.inventory_volume / units


def recocido(ev: Evaluator, rng: random.Random, T0: float = 0.2, alpha: float = 0.97,
             L: int = 200, init: str = "mayor_a_menor", T_min: float = 1e-4) -> None:
    """Recocido simulado con enfriamiento geométrico.

    Parámetros:
        T0: temperatura inicial (adimensional, con Δ normalizado por el volumen medio de rueda).
        alpha: factor de enfriamiento; T <- alpha * T cada L evaluaciones.
        L: evaluaciones por nivel de temperatura (longitud de la cadena de Markov).
        init: solución inicial común ("mayor_a_menor" o "aleatoria", ver decoder.py).
        T_min: temperatura mínima; por debajo, T se fija aquí (solo acepta mejoras).

    Termina cuando el marco lanza StopSearch (estancamiento o tope de evaluaciones).
    """
    if not 0 < alpha < 1:
        raise ValueError("alpha debe estar entre 0 y 1")
    if T0 <= 0 or L < 1:
        raise ValueError("T0 debe ser > 0 y L >= 1")
    inst = ev.instance
    v_medio = mean_tire_volume(inst)
    v_camion = inst.truck.volume

    cur = ev.evaluate(initial_sequence(inst, rng, init))
    cur_vol = cur.utilization * v_camion
    T = T0
    k = 0                         # evaluaciones en el nivel actual de temperatura
    stats = ev.stats
    stats.update({"aceptadas": 0, "aceptadas_peor": 0, "rechazadas": 0, "niveles": 0,
                  "T_inicial": T0, "alpha": alpha, "L": L})

    while True:
        loaded = placed_flags(cur.sequence, cur.placements)
        vecino_seq, _move = random_neighbor(cur.sequence, loaded, rng)
        nuevo = ev.evaluate(vecino_seq)
        nuevo_vol = nuevo.utilization * v_camion
        delta = (nuevo_vol - cur_vol) / v_medio
        if delta >= 0 or rng.random() < math.exp(delta / T):
            if delta < 0:
                stats["aceptadas_peor"] += 1
            stats["aceptadas"] += 1
            cur, cur_vol = nuevo, nuevo_vol
        else:
            stats["rechazadas"] += 1
        k += 1
        if k >= L:                # enfriar tras L evaluaciones
            k = 0
            T = max(T * alpha, T_min)
            stats["niveles"] += 1
            stats["T_final"] = T
