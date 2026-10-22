"""Marco común de ejecución para las tres metaheurísticas.

Garantiza que todas se comparan en las mismas condiciones (apartado 8 del enunciado):

* La única forma de evaluar una solución es `Evaluator.evaluate`, que usa el mismo
  decodificador y la misma función objetivo para todas.
* Criterio de parada común (por estancamiento): la ejecución termina cuando pasan
  `patience` evaluaciones seguidas (llamadas al decodificador) sin mejorar la mejor
  solución encontrada, o al alcanzar un tope de seguridad de `max_evaluations`.
  Entonces `evaluate` lanza `StopSearch` y la ejecución termina.
* `run_algorithm` crea el generador aleatorio a partir de la semilla, mide el tiempo y
  devuelve un `RunRecord` con todo lo que pide el apartado 10.

Una metaheurística es una función con esta forma:

    def mi_algoritmo(ev: Evaluator, rng: random.Random, **parametros) -> None:
        while True:                        # se detiene sola al cumplirse el criterio de parada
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

from .decoder import Decoder, Gene, anchor_sequence
from .geometry import Placement, empty_volume, is_feasible, utilization
from .instance import Instance
from .io_json import to_dict


DEFAULT_PATIENCE = 500           # X: evaluaciones seguidas sin mejora para parar (común a todas)
DEFAULT_MAX_EVALUATIONS = 5000   # tope de seguridad: evita ejecuciones interminables


class StopSearch(Exception):
    """Se cumple el criterio de parada (estancamiento o tope de seguridad)."""


@dataclass
class Evaluation:
    sequence: list[Gene]
    placements: list[Placement]
    utilization: float      # fracción del volumen del camión ocupada (0-1)
    empty_volume: float     # función objetivo (m³), a minimizar


class Evaluator:
    """Evalúa soluciones, cuenta las evaluaciones, recuerda la mejor y aplica el criterio de parada."""

    def __init__(self, instance: Instance, patience: int = DEFAULT_PATIENCE,
                 max_evaluations: int = DEFAULT_MAX_EVALUATIONS, decoder: str = "B",
                 anchor: bool = False):
        self.instance = instance
        self.patience = patience                     # evaluaciones seguidas sin mejora para parar
        self.max_evaluations = max_evaluations       # tope de seguridad
        self.decoder = decoder
        # anchor=True: la solución devuelta lleva fijada la posición de cada rueda cargada,
        # de modo que al modificarla las demás ruedas se quedan donde estaban (localidad)
        self.anchor = anchor
        self._decoder = Decoder(instance, decoder)   # con caché de prefijos: mismos resultados, más rápido
        self.evaluations = 0
        self.last_improvement = 0                    # evaluación en que se encontró la mejor solución
        self.best: Evaluation | None = None
        # curva de convergencia: (evaluación, mejor aprovechamiento hasta ese momento, segundos desde el inicio)
        self.history: list[tuple[int, float, float]] = []
        self.time_to_best = 0.0                      # segundos hasta encontrar la mejor solución
        self._t0 = time.perf_counter()               # el reloj empieza al crear el evaluador
        self.stats: dict = {}                        # contadores propios de cada algoritmo (p. ej. iteraciones)

    @property
    def stop_reason(self) -> str | None:
        """'tope' o 'estancamiento' si se cumple el criterio de parada; None si no."""
        if self.evaluations >= self.max_evaluations:
            return "tope"
        if self.evaluations - self.last_improvement >= self.patience:
            return "estancamiento"
        return None

    @property
    def elapsed(self) -> float:
        """Segundos transcurridos desde que se creó el evaluador."""
        return time.perf_counter() - self._t0

    def evaluate(self, sequence: Sequence[Gene]) -> Evaluation:
        if self.stop_reason:
            raise StopSearch
        seq = list(sequence)
        placements, centers = self._decoder.decode_detailed(seq)
        if self.anchor:
            seq = anchor_sequence(seq, centers)
        self.evaluations += 1
        res = Evaluation(seq, placements,
                         utilization(placements, self.instance.truck),
                         empty_volume(placements, self.instance.truck))
        if self.best is None or res.empty_volume < self.best.empty_volume - 1e-12:
            self.best = res
            self.last_improvement = self.evaluations
            self.time_to_best = self.elapsed
            self.history.append((self.evaluations, res.utilization, self.time_to_best))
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
    last_improvement: int       # evaluación en que se encontró la mejor solución
    time_to_best_s: float       # segundos hasta encontrar la mejor solución
    stop_reason: str            # 'estancamiento' o 'tope'
    time_s: float
    feasible: bool
    decoder: str
    patience: int
    max_evaluations: int
    params: dict = field(default_factory=dict)
    stats: dict = field(default_factory=dict)
    history: list[tuple[int, float, float]] = field(default_factory=list)
    best_sequence: list[Gene] = field(default_factory=list)
    best_placements: list[Placement] = field(default_factory=list)

    def to_row(self) -> dict:
        """Fila para el CSV de resultados."""
        return {
            "metaheuristic": self.metaheuristic, "seed": self.seed,
            "objective": self.objective, "utilization": self.utilization,
            "n_loaded": self.n_loaded, **self.counts,
            "evaluations": self.evaluations, "last_improvement": self.last_improvement,
            "time_to_best_s": self.time_to_best_s,
            "stop_reason": self.stop_reason, "time_s": self.time_s,
            "feasible": self.feasible, "decoder": self.decoder,
            "patience": self.patience, "max_evaluations": self.max_evaluations,
            "stats": json.dumps(self.stats, sort_keys=True),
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
                  patience: int = DEFAULT_PATIENCE, max_evaluations: int = DEFAULT_MAX_EVALUATIONS,
                  decoder: str = "B", anchor: bool = False, **params) -> RunRecord:
    """Ejecuta una metaheurística con una semilla hasta que se cumple el criterio de parada."""
    rng = random.Random(seed)
    ev = Evaluator(instance, patience, max_evaluations, decoder, anchor)   # el reloj empieza aquí
    try:
        algorithm(ev, rng, **params)
    except StopSearch:
        pass
    elapsed = ev.elapsed
    best = ev.best
    if best is None:
        raise RuntimeError(f"{name} no ha evaluado ninguna solución")
    counts = {t.code: 0 for t in instance.types}
    for p in best.placements:
        counts[p.tire.code] += 1
    history = ev.history + [(ev.evaluations, best.utilization, elapsed)]
    return RunRecord(
        metaheuristic=name, seed=seed, objective=best.empty_volume,
        utilization=best.utilization, n_loaded=len(best.placements), counts=counts,
        evaluations=ev.evaluations, last_improvement=ev.last_improvement,
        time_to_best_s=ev.time_to_best,
        stop_reason=ev.stop_reason or "fin del algoritmo", time_s=elapsed,
        feasible=is_feasible(best.placements, instance.truck),
        decoder=decoder, patience=patience, max_evaluations=max_evaluations, params=params,
        stats=dict(ev.stats),
        history=history, best_sequence=best.sequence, best_placements=best.placements,
    )
