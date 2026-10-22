"""Búsqueda aleatoria: algoritmo de referencia (no es una de las tres metaheurísticas).

Sirve como ejemplo mínimo de cómo se escribe un algoritmo para el marco común
(`framework.py`) y como línea base: una metaheurística útil debería superarla
con el mismo presupuesto de evaluaciones.
"""
import random

from .decoder import random_sequence
from .framework import Evaluator


def random_search(ev: Evaluator, rng: random.Random) -> None:
    while True:
        ev.evaluate(random_sequence(ev.instance, rng))
