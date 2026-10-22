"""Decodificadores: convierten una lista de ruedas (tipo, orientación) en una carga.

Una solución de las metaheurísticas es una secuencia de pares (código de tipo, eje).
El decodificador recorre la secuencia en orden y coloca cada rueda en el mejor hueco
libre; si no cabe en ninguno, la descarta. Así toda carga generada es factible.

Se implementan tres variantes, que se comparan en `scripts/compare_decoders.py`:

  A  Rejilla: prueba posiciones en una rejilla regular (paso 10 cm por defecto) y se
     queda con la primera libre en orden (x, z, y). Después deja caer la rueda.
  B  Puntos extremos + gravedad: candidatos generados a partir de las paredes y de
     las cajas envolventes de las ruedas colocadas; cada candidato libre cae en
     vertical y se elige la mejor posición final en orden (x, z, y).
  C  Puntos extremos + compactación: como B, pero cada candidato se empuja
     repetidamente hacia abajo, hacia el fondo y hacia el lateral hasta que no
     puede moverse, de modo que la rueda encaja en los huecos curvos.

En las tres, la rueda colocada queda apoyada (en el suelo o sobre otra rueda).
"""
from __future__ import annotations

import random
from typing import Sequence

import numpy as np

from .geometry import EPS, Placement, half_extents, inside_truck, overlap
from .instance import Instance

Gene = tuple[str, int]  # (código del tipo, eje del cilindro: 0=X, 1=Y, 2=Z)
METHODS = ("A", "B", "C")
NO_LIMIT = -np.inf
TOL = 1e-12  # tolerancia interna, mucho más estricta que EPS: el decodificador no admite holguras


# ---------------------------------------------------------------------------
# Geometría vectorizada
# ---------------------------------------------------------------------------

def required_separation(d: int, a: int, ri: float, wi: float,
                        D: np.ndarray, b: np.ndarray, rj: np.ndarray, wj: np.ndarray) -> np.ndarray:
    """Distancia mínima |Δd| entre centros para que dos ruedas no se solapen.

    La rueda móvil tiene eje `a`, radio `ri` y anchura `wi`; las ruedas fijas tienen
    ejes `b`, radios `rj` y anchuras `wj`. `D` son los desplazamientos (móvil − fija),
    con forma (..., 3). Las coordenadas distintas de `d` se consideran fijas.

    Devuelve un array con la separación necesaria en el eje `d`, o -inf si con las
    otras dos coordenadas las ruedas ya no pueden solaparse. Las ruedas se solapan
    si y solo si |Δd| < separación (es la condición R4 de docs/01_modelo.md).
    """
    A = np.abs(D)
    out = np.full(A.shape[:-1], NO_LIMIT)

    # Caso 1: ejes paralelos
    par = b == a
    if np.any(par):
        R = ri + rj
        if d == a:
            u, v = (k for k in range(3) if k != a)
            radial = np.hypot(A[..., u], A[..., v])
            g = np.where(radial < R - EPS, (wi + wj) / 2, NO_LIMIT)
        else:
            rr = 3 - a - d
            ok = (A[..., a] < (wi + wj) / 2 - EPS) & (A[..., rr] < R - EPS)
            g = np.where(ok, np.sqrt(np.maximum(R * R - A[..., rr] ** 2, 0.0)), NO_LIMIT)
        out = np.where(par, g, out)

    # Caso 2: ejes perpendiculares (se trata cada eje posible de la rueda fija)
    for bb in (k for k in range(3) if k != a):
        mask = b == bb
        if not np.any(mask):
            continue
        c = 3 - a - bb
        c1 = A[..., a] >= wi / 2 + rj - EPS          # separadas en el eje de la rueda móvil
        c2 = A[..., bb] >= ri + wj / 2 - EPS         # separadas en el eje de la rueda fija
        ha = np.maximum(0.0, A[..., a] - wi / 2)
        hb = np.maximum(0.0, A[..., bb] - wj / 2)
        if d == c:
            ai = np.sqrt(np.maximum(ri * ri - hb * hb, 0.0))
            aj = np.sqrt(np.maximum(rj * rj - ha * ha, 0.0))
            g = np.where(~c1 & ~c2, ai + aj, NO_LIMIT)
        elif d == a:
            ai = np.sqrt(np.maximum(ri * ri - hb * hb, 0.0))
            s = np.maximum(0.0, A[..., c] - ai)
            ok = ~c2 & (A[..., c] < ai + rj - EPS)
            g = np.where(ok, wi / 2 + np.sqrt(np.maximum(rj * rj - s * s, 0.0)), NO_LIMIT)
        else:  # d == bb
            aj = np.sqrt(np.maximum(rj * rj - ha * ha, 0.0))
            s = np.maximum(0.0, A[..., c] - aj)
            ok = ~c1 & (A[..., c] < aj + ri - EPS)
            g = np.where(ok, wj / 2 + np.sqrt(np.maximum(ri * ri - s * s, 0.0)), NO_LIMIT)
        out = np.where(mask, g, out)
    return out


class Load:
    """Ruedas ya colocadas, guardadas en arrays para los cálculos vectorizados."""

    def __init__(self, instance: Instance):
        self.instance = instance
        self.dims = np.array([instance.truck.length, instance.truck.width, instance.truck.height])
        self.placements: list[Placement] = []
        self.centers = np.zeros((0, 3))
        self.ext = np.zeros((0, 3))
        self.axes = np.zeros(0, dtype=int)
        self.r = np.zeros(0)
        self.w = np.zeros(0)

    def __len__(self) -> int:
        return len(self.placements)

    def add(self, p: Placement) -> None:
        self.placements.append(p)
        self.centers = np.vstack([self.centers, p.center])
        self.ext = np.vstack([self.ext, half_extents(p.tire, p.axis)])
        self.axes = np.append(self.axes, p.axis)
        self.r = np.append(self.r, p.tire.radius)
        self.w = np.append(self.w, p.tire.width)

    def collides(self, P: np.ndarray, axis: int, r: float, w: float) -> np.ndarray:
        """Para cada centro candidato de P (m, 3), True si choca con alguna rueda colocada."""
        if len(self) == 0:
            return np.zeros(len(P), dtype=bool)
        D = P[:, None, :] - self.centers[None, :, :]
        g = required_separation(2, axis, r, w, D, self.axes, self.r, self.w)
        return np.any(np.abs(D[..., 2]) < g - TOL, axis=1)

    def push(self, P: np.ndarray, d: int, ext: np.ndarray, axis: int, r: float, w: float) -> np.ndarray:
        """Desplaza cada candidato en sentido -d hasta tocar una pared o una rueda.

        La distancia se calcula de forma exacta con `required_separation`.
        Devuelve el desplazamiento aplicado a cada candidato (P se modifica).
        """
        t = P[:, d] - ext[d]                                  # distancia hasta la pared
        if len(self):
            D = P[:, None, :] - self.centers[None, :, :]
            g = required_separation(d, axis, r, w, D, self.axes, self.r, self.w)
            ahead = (g > NO_LIMIT) & (D[..., d] > 0)          # ruedas que hay "delante" en sentido -d
            gap = np.where(ahead, np.maximum(D[..., d] - g, 0.0), np.inf)
            t = np.minimum(t, gap.min(axis=1))
        t = np.maximum(t, 0.0)
        P[:, d] -= t
        return t


# ---------------------------------------------------------------------------
# Generación de candidatos y elección
# ---------------------------------------------------------------------------

def _inside(P: np.ndarray, ext: np.ndarray, dims: np.ndarray) -> np.ndarray:
    return np.all((P >= ext - EPS) & (P <= dims - ext + EPS), axis=1)


def _preference(P: np.ndarray) -> np.ndarray:
    """Índices ordenados por preferencia: menor x, después menor z, después menor y."""
    Q = np.round(P, 9)
    return np.lexsort((Q[:, 1], Q[:, 2], Q[:, 0]))


def _valid(load: Load, p: Placement) -> bool:
    """Comprobación final con las funciones de referencia de geometry.py."""
    return inside_truck(p, load.instance.truck) and not any(overlap(p, q) for q in load.placements)


def extreme_points(load: Load, ext: np.ndarray) -> np.ndarray:
    """Centros candidatos para una rueda con semiextensiones `ext`.

    Se colocan las esquinas mínimas de la rueda nueva en la esquina del camión y,
    para cada rueda colocada, justo delante (x), al lado (y) y encima (z) de su caja
    envolvente. Cada punto se repite también pegado al suelo y a la pared y = 0.
    """
    corners = [np.zeros((1, 3))]
    if len(load):
        lo = load.centers - load.ext
        hi = load.centers + load.ext
        for d in range(3):
            c = lo.copy()
            c[:, d] = hi[:, d]
            corners.append(c)
    C = np.vstack(corners)
    on_floor = C.copy(); on_floor[:, 2] = 0.0
    on_wall = C.copy(); on_wall[:, 1] = 0.0
    P = np.vstack([C, on_floor, on_wall]) + ext
    _, idx = np.unique(np.round(P, 9), axis=0, return_index=True)  # quita duplicados sin redondear
    P = P[np.sort(idx)]
    return P[_inside(P, ext, load.dims)]


def _place_A(load: Load, tire, ext, axis, r, w, step):
    dims = load.dims
    axes_vals = [np.arange(ext[k], dims[k] - ext[k] + EPS, step) for k in range(3)]
    Z, Y = np.meshgrid(axes_vals[2], axes_vals[1], indexing="ij")
    zy = np.column_stack([Z.ravel(), Y.ravel()])          # ya ordenado por z y después y
    for x in axes_vals[0]:
        P = np.column_stack([np.full(len(zy), x), zy[:, 1], zy[:, 0]])
        # solo pueden chocar las ruedas cuyo rango en x se cruza con esta franja
        near = np.abs(load.centers[:, 0] - x) < ext[0] + load.ext[:, 0]
        if np.any(near):
            sub = Load.__new__(Load)
            sub.centers, sub.axes, sub.r, sub.w = load.centers[near], load.axes[near], load.r[near], load.w[near]
            sub.placements = [None] * int(near.sum())
            free = ~sub.collides(P, axis, r, w)
        else:
            free = np.ones(len(P), dtype=bool)
        for k in np.flatnonzero(free):
            c = P[k][None, :].copy()
            load.push(c, 2, ext, axis, r, w)              # gravedad
            if _valid(load, Placement(tire, axis, tuple(float(v) for v in c[0]))):
                return c[0]
    return None


def _place_EP(load: Load, tire, ext, axis, r, w, compact: bool, max_rounds: int = 20):
    P = extreme_points(load, ext)
    if len(P) == 0:
        return None
    P = P[~load.collides(P, axis, r, w)]
    if len(P) == 0:
        return None
    load.push(P, 2, ext, axis, r, w)                      # gravedad
    if compact:
        active = np.ones(len(P), dtype=bool)
        for _ in range(max_rounds):
            idx = np.flatnonzero(active)
            if len(idx) == 0:
                break
            Q = P[idx]
            moved = np.zeros(len(idx))
            for d in (0, 1, 2):                           # fondo, lateral y otra vez abajo
                moved += load.push(Q, d, ext, axis, r, w)
            P[idx] = Q
            active[idx] = moved > 1e-7
    for k in _preference(P):
        if _valid(load, Placement(tire, axis, tuple(float(v) for v in P[k]))):
            return P[k]
    return None


# ---------------------------------------------------------------------------
# Interfaz pública
# ---------------------------------------------------------------------------

def decode(instance: Instance, sequence: Sequence[Gene], method: str = "C",
           grid_step: float = 0.10) -> list[Placement]:
    """Convierte una secuencia de (tipo, eje) en una carga factible.

    Las ruedas se procesan en orden; las que no caben se descartan. Si un tipo
    aparece más veces que unidades disponibles, las repeticiones sobrantes se ignoran.
    """
    if method not in METHODS:
        raise ValueError(f"método desconocido: {method}")
    load = Load(instance)
    remaining = {t.code: t.units for t in instance.types}
    for code, axis in sequence:
        if remaining.get(code, 0) <= 0:
            continue
        tire = instance.type_by_code(code)
        ext = np.array(half_extents(tire, axis))
        r, w = tire.radius, tire.width
        if method == "A":
            c = _place_A(load, tire, ext, axis, r, w, grid_step)
        else:
            c = _place_EP(load, tire, ext, axis, r, w, compact=(method == "C"))
        if c is not None:
            load.add(Placement(tire, axis, tuple(float(v) for v in c)))
            remaining[code] -= 1
    return load.placements


def random_sequence(instance: Instance, rng: random.Random) -> list[Gene]:
    """Secuencia aleatoria con todas las unidades del inventario y orientaciones al azar."""
    seq = [(t.code, rng.randrange(3)) for t in instance.types for _ in range(t.units)]
    rng.shuffle(seq)
    return seq


def support_gap(placements: list[Placement], instance: Instance) -> float:
    """Mayor distancia que podría caer alguna rueda (0 si todas están apoyadas)."""
    full = Load(instance)
    for q in placements:
        full.add(q)
    worst = 0.0
    for i, p in enumerate(placements):
        load = Load(instance)
        load.placements = [q for j, q in enumerate(placements) if j != i]
        for name in ("centers", "ext", "axes", "r", "w"):
            setattr(load, name, np.delete(getattr(full, name), i, axis=0))
        P = np.array([p.center])
        worst = max(worst, float(load.push(P, 2, np.array(half_extents(p.tire, p.axis)),
                                           p.axis, p.tire.radius, p.tire.width)[0]))
    return worst
