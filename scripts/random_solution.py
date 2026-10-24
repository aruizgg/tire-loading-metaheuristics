"""Genera una solución aleatoria factible para comprobar la modelización en el visor.

No es un algoritmo de optimización: coloca ruedas al azar (muestreo con rechazo)
y solo acepta las que caben en el camión sin chocar con las ya colocadas.
Las ruedas pueden quedar flotando; aquí solo se comprueba la geometría.

Modos:
  random    posición aleatoria dentro del camión.
  touching  la rueda nueva se desliza desde una rueda ya colocada (o desde una
            pared) hasta quedar justo en contacto. Pone a prueba los casos límite
            de la condición de no solapamiento.

Ejemplos:
  python scripts/random_solution.py --seed 42
  python scripts/random_solution.py --seed 7 --mode touching --n 80
"""
import argparse
import math
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tire_loading.geometry import (  # noqa: E402
    Placement, half_extents, inside_truck, is_feasible, overlap, utilization,
)
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.io_json import save_solution  # noqa: E402


def random_center(rng, tire, axis, dims):
    e = half_extents(tire, axis)
    return tuple(rng.uniform(e[d], dims[d] - e[d]) for d in range(3))


def random_direction(rng):
    while True:
        v = [rng.gauss(0, 1) for _ in range(3)]
        n = math.sqrt(sum(c * c for c in v))
        if n > 1e-9:
            return [c / n for c in v]


def slide_to_contact(rng, tire, axis, other):
    """Coloca la rueda nueva en contacto exacto con `other`, en una dirección aleatoria.

    Parte del centro de `other` (donde seguro se solapan) y se aleja en línea recta;
    la búsqueda binaria encuentra la primera distancia sin solapamiento.
    """
    u = random_direction(rng)
    at = lambda t: Placement(tire, axis, tuple(other.center[d] + t * u[d] for d in range(3)))
    lo, hi = 0.0, 5.0  # en t=0 se solapan; a 5 m seguro que no
    for _ in range(60):
        mid = (lo + hi) / 2
        if overlap(other, at(mid)):
            lo = mid
        else:
            hi = mid
    return at(hi)


def touching_wall(rng, tire, axis, dims):
    """Posición aleatoria con la rueda pegada a una pared (o al suelo/techo)."""
    c = list(random_center(rng, tire, axis, dims))
    e = half_extents(tire, axis)
    d = rng.randrange(3)
    c[d] = e[d] if rng.random() < 0.5 else dims[d] - e[d]
    return Placement(tire, axis, tuple(c))


def generate(instance, n, seed, mode, max_attempts):
    rng = random.Random(seed)
    truck = instance.truck
    dims = (truck.length, truck.width, truck.height)
    remaining = {t.code: t.units for t in instance.types}
    placed = []
    attempts = 0
    while len(placed) < n and attempts < max_attempts:
        attempts += 1
        available = [t for t in instance.types if remaining[t.code] > 0]
        if not available:
            break
        tire = rng.choice(available)
        axis = rng.randrange(3)
        if mode == "random":
            p = Placement(tire, axis, random_center(rng, tire, axis, dims))
        elif placed and rng.random() < 0.7:
            p = slide_to_contact(rng, tire, axis, rng.choice(placed))
        else:
            p = touching_wall(rng, tire, axis, dims)
        if inside_truck(p, truck) and not any(overlap(p, q) for q in placed):
            placed.append(p)
            remaining[tire.code] -= 1
    return placed, attempts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=60, help="número máximo de ruedas a colocar")
    ap.add_argument("--mode", choices=["random", "touching"], default="random")
    ap.add_argument("--max-attempts", type=int, default=20000)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    inst = load_instance()
    placed, attempts = generate(inst, args.n, args.seed, args.mode, args.max_attempts)

    if not is_feasible(placed, inst.truck):
        sys.exit("ERROR: la solución generada no es factible (revisar geometry.py)")

    out = args.out or ROOT / "results" / "visor" / f"{args.mode}_seed{args.seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    save_solution(out, f"{args.mode}-seed{args.seed}", placed)

    counts = Counter(p.tire.code for p in placed)
    orients = Counter(p.orientation for p in placed)
    print(f"Ruedas colocadas: {len(placed)} (intentos: {attempts})")
    print("Por tipo:        " + ", ".join(f"{t.code}={counts[t.code]}" for t in inst.types if counts[t.code]))
    print("Orientaciones:   " + ", ".join(f"{k}={v}" for k, v in sorted(orients.items())))
    print(f"Aprovechamiento: {100 * utilization(placed, inst.truck):.2f} %")
    print(f"Guardado en {out}")


if __name__ == "__main__":
    main()
