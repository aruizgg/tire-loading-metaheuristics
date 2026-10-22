"""Problem instance: truck dimensions and tire inventory (sets and parameters of the model)."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DATA = Path(__file__).resolve().parents[2] / "data" / "tires.json"


@dataclass(frozen=True)
class TireType:
    code: str        # R1..R12
    width: float     # w_k (m), height of the cylinder
    diameter: float  # D_k (m)
    units: int       # n_k

    @property
    def radius(self) -> float:
        return self.diameter / 2

    @property
    def volume(self) -> float:
        """V_k = pi * r_k^2 * w_k"""
        return math.pi * self.radius ** 2 * self.width


@dataclass(frozen=True)
class Truck:
    length: float  # L, axis X
    width: float   # W, axis Y
    height: float  # H, axis Z

    @property
    def volume(self) -> float:
        return self.length * self.width * self.height


@dataclass(frozen=True)
class Instance:
    truck: Truck
    types: tuple[TireType, ...]

    def type_by_code(self, code: str) -> TireType:
        for t in self.types:
            if t.code == code:
                return t
        raise KeyError(code)

    @property
    def inventory_volume(self) -> float:
        return sum(t.units * t.volume for t in self.types)


def load_instance(path: str | Path = DEFAULT_DATA) -> Instance:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    truck = Truck(**raw["truck"])
    types = tuple(
        TireType(code=t["type"], width=t["width"], diameter=t["diameter"], units=t["units"])
        for t in raw["tires"]
    )
    return Instance(truck=truck, types=types)
