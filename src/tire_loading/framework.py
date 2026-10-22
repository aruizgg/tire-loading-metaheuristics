"""Marco común de ejecución para las tres metaheurísticas.

Garantiza que todas se comparan en las mismas condiciones (apartado 8 del enunciado):

* La única forma de evaluar una solución es `Evaluator.evaluate`, que usa el mismo
  decodificador y la misma función objetivo para todas.
* El presupuesto se mide en **número de evaluaciones** (llamadas al decodificador).
  Al agotarse, `evaluate` lanza `BudgetExhausted` y la ejecución termina.
* `run_algorithm` crea el generador aleatorio a partir de la semilla, mide el tiempo y
  devuelve un `RunRecord` con todo lo que pide el apartado 10.

Una metaheurística es una función con esta forma:

    def mi_algoritmo(ev: Evaluator, rng: random.Random, **parametros) -> None:
        while True:                        # se detiene sola al agotar el presupuesto
            sol = ...
            res = ev.evaluate(sol)         # res.utilization, res.empty_volume, ...

No tiene que devolver nada: el Evaluator guarda la mejor solución encontrada.
"""
from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Sequence

from .decoder import Decoder, Gene
from .geometry import Placement, empty_volume, is_feasible, utilization
from .instance import Instance
from .io_json import to_dict


class BudgetExhausted(Exception):
    """Se ha alcanzado el número máximo de evaluaciones."""


@dataclass
class Evaluation:
    sequence: list[Gene]
    placements: list[Placement]
    utilization: float      # fracción del volumen del camión ocupada (0-1)
    empty_volume: float     # función objetivo (m³), a minimizar


class Evaluator:
    """Evalúa soluciones, cuenta las evaluaciones y recuerda la mejor."""

    def __init__(self, instance: Instance, max_evaluations: int, decoder: str = "B"):
        self.instance = instance
        self.max_evaluations = max_evaluations
        self.decoder = decoder
        self._decoder = Decoder(instance, decoder)   # con caché de prefijos: mismos resultados, más rápido
        self.evaluations = 0
        self.best: Evaluation | None = None
        self.history: list[tuple[int, float]] = []   # (evaluación, mejor aprovechamiento hasta ese momento)

    @property
    def remaining(self) -> int:
        return self.max_evaluations - self.evaluations

    @property
    def exhausted(self) -> bool:
        return self.evaluations >= self.max_evaluations

    def evaluate(self, sequence: Sequence[Gene]) -> Evaluation:
        if self.exhausted:
            raise BudgetExhausted
        seq = list(sequence)
        placements = self._decoder.decode(seq)
        self.evaluations += 1
        res = Evaluation(seq, placements,
                         utilization(placements, self.instance.truck),
                         empty_volume(placements, self.instance.truck))
        if self.best is None or res.empty_volume < self.best.empty_volume:
            self.best = res
            self.history.append((self.evaluations, res.utilization))
        return res


def full_inventory(instance: Instance) -> list[str]:
    """Códigos de las 180 unidades del inventario (R1 x15, R2 x15, ...)."""
    return [t.code for t in instance.types for _ in range(t.units)]


@dataclass
class RunRecord:
    """Resultado de una ejecución, con la información del apartado 10 del enunciado."""
    metaheuristic: str
    seed: int
    objective: float            # espacio vacío (m³)
    utilization: float          # aprovechamiento (0-1)
    n_loaded: int
    counts: dict[str, int]
    evaluations: int
    time_s: float
    feasible: bool
    decoder: str
    max_evaluations: int
    params: dict = field(default_factory=dict)
    history: list[tuple[int, float]] = field(default_factory=list)
    best_sequence: list[Gene] = field(default_factory=list)
    best_placements: list[Placement] = field(default_factory=list)

    def to_row(self) -> dict:
        """Fila para el CSV de resultados."""
        return {
            "metaheuristic": self.metaheuristic, "seed": self.seed,
            "objective": self.objective, "utilization": self.utilization,
            "n_loaded": self.n_loaded, **self.counts,
            "evaluations": self.evaluations, "time_s": self.time_s,
            "feasible": self.feasible, "decoder": self.decoder,
            "max_evaluations": self.max_evaluations,
        }

    def save(self, path: str | Path) -> None:
        """Guarda todo lo necesario para reconstruir la mejor carga."""
        data = {
            **self.to_row(), "params": self.params, "history": self.history,
            "best_sequence": self.best_sequence,
            "solution": to_dict(self.metaheuristic, self.best_placements),
        }
        Path(path).write_text(json.dumps(data, indent=1), encoding="utf-8")


Algorithm = Callable[..., None]


def run_algorithm(name: str, algorithm: Algorithm, instance: Instance, seed: int,
                  max_evaluations: int, decoder: str = "B", **params) -> RunRecord:
    """Ejecuta una metaheurística con una semilla y un presupuesto de evaluaciones."""
    rng = random.Random(seed)
    ev = Evaluator(instance, max_evaluations, decoder)
    t0 = time.perf_counter()
    try:
        algorithm(ev, rng, **params)
    except BudgetExhausted:
        pass
    elapsed = time.perf_counter() - t0
    best = ev.best
    if best is None:
        raise RuntimeError(f"{name} no ha evaluado ninguna solución")
    counts = {t.code: 0 for t in instance.types}
    for p in best.placements:
        counts[p.tire.code] += 1
    history = ev.history + [(ev.evaluations, best.utilization)]
    return RunRecord(
        metaheuristic=name, seed=seed, objective=best.empty_volume,
        utilization=best.utilization, n_loaded=len(best.placements), counts=counts,
        evaluations=ev.evaluations, time_s=elapsed,
        feasible=is_feasible(best.placements, instance.truck),
        decoder=decoder, max_evaluations=max_evaluations, params=params,
        history=history, best_sequence=best.sequence, best_placements=best.placements,
    )
