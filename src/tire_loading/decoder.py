"""Decodificador: convierte una lista de ruedas (tipo, orientación) en una carga.

Una solución de las metaheurísticas es una lista de pares (código de tipo, eje del
cilindro: 0 = X, 1 = Y, 2 = Z) con las 180 ruedas del inventario. El decodificador la
recorre una sola vez, en orden, y para cada rueda:

1. genera posiciones candidatas: puntos extremos (junto a las paredes y a las cajas
   envolventes de las ruedas ya colocadas) y puntos tangentes (la rueda toca a dos
   ruedas con su mismo eje, o a una rueda y una pared o el suelo);
2. descarta las que chocan con otra rueda o se salen del camión;
3. deja caer cada candidata hasta que se apoya (gravedad);
4. elige la más al fondo (menor x), después la más baja (menor z) y después la más
   pegada al lateral (menor y);
5. si no hay ninguna válida, la rueda se queda fuera.

La orientación es siempre la de la lista, y las ruedas que no caben no se reintentan.
Toda carga generada es factible y ninguna rueda flota. Diseño en docs/02_decodificador.md.
"""
from __future__ import annotations

import random
from typing import Sequence

import numpy as np

from .geometry import EPS, Placement, half_extents, inside_truck, overlap
from .instance import Instance

# Una rueda de la lista: (código del tipo, eje del cilindro: 0 = X, 1 = Y, 2 = Z)
Gene = tuple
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
    si y solo si |Δd| < separación (es la condición R4 de docs/modelo.md).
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

    def _near_pairs(self, P: np.ndarray, axis: int, r: float, w: float, dims: tuple[int, ...]):
        """Pares (candidato, rueda colocada) cuyas cajas envolventes se cruzan en los ejes `dims`.

        Solo esos pares pueden chocar, así que la geometría exacta (más cara) se calcula
        únicamente para ellos. Devuelve los índices y los desplazamientos de cada par.
        """
        ext = np.full(3, r)
        ext[axis] = w / 2
        D = P[:, None, :] - self.centers[None, :, :]
        near = np.ones(D.shape[:2], dtype=bool)
        for k in dims:
            near &= np.abs(D[..., k]) <= ext[k] + self.ext[None, :, k] + 1e-9
        ci, qi = np.nonzero(near)
        return ci, qi, D[ci, qi]

    def collides(self, P: np.ndarray, axis: int, r: float, w: float) -> np.ndarray:
        """Para cada centro candidato de P (m, 3), True si choca con alguna rueda colocada."""
        hit = np.zeros(len(P), dtype=bool)
        if len(self) == 0 or len(P) == 0:
            return hit
        ci, qi, D = self._near_pairs(P, axis, r, w, (0, 1, 2))
        if len(ci):
            g = required_separation(2, axis, r, w, D, self.axes[qi], self.r[qi], self.w[qi])
            hit[ci[np.abs(D[:, 2]) < g - TOL]] = True
        return hit

    def push(self, P: np.ndarray, d: int, ext: np.ndarray, axis: int, r: float, w: float) -> np.ndarray:
        """Desplaza cada candidato en sentido -d hasta tocar una pared o una rueda.

        La distancia se calcula de forma exacta con `required_separation`.
        Devuelve el desplazamiento aplicado a cada candidato (P se modifica).
        """
        t = P[:, d] - ext[d]                                  # distancia hasta la pared
        if len(self) and len(P):
            ci, qi, D = self._near_pairs(P, axis, r, w, tuple(k for k in range(3) if k != d))
            ahead = D[:, d] > 0                               # ruedas que hay "delante" en sentido -d
            ci, qi, D = ci[ahead], qi[ahead], D[ahead]
            if len(ci):
                g = required_separation(d, axis, r, w, D, self.axes[qi], self.r[qi], self.w[qi])
                blocking = g > NO_LIMIT
                gap = np.maximum(D[blocking, d] - g[blocking], 0.0)
                np.minimum.at(t, ci[blocking], gap)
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
    P = P[_inside(P, ext, load.dims)]
    if len(P) > 1:                                    # quita duplicados (sin redondear las coordenadas)
        Q = np.round(P, 9)
        order = np.lexsort(Q.T[::-1])
        Qs = Q[order]
        keep = np.ones(len(P), dtype=bool)
        keep[1:] = np.any(Qs[1:] != Qs[:-1], axis=1)
        P = P[np.sort(order[keep])]
    return P


def _circle_pairs(P2: np.ndarray, R: np.ndarray) -> np.ndarray:
    """Puntos del plano a distancia R[i] de P2[i] y R[j] de P2[j] (intersección de circunferencias)."""
    if len(P2) < 2:
        return np.zeros((0, 2))
    i, j = np.triu_indices(len(P2), 1)
    d_vec = P2[j] - P2[i]
    d = np.hypot(d_vec[:, 0], d_vec[:, 1])
    ok = (d > 1e-12) & (d <= R[i] + R[j]) & (d >= np.abs(R[i] - R[j]))
    i, j, d_vec, d = i[ok], j[ok], d_vec[ok], d[ok]
    a = (R[i] ** 2 - R[j] ** 2 + d ** 2) / (2 * d)
    h = np.sqrt(np.maximum(R[i] ** 2 - a ** 2, 0.0))
    e = d_vec / d[:, None]
    base = P2[i] + a[:, None] * e
    perp = np.column_stack([-e[:, 1], e[:, 0]])
    return np.vstack([base + h[:, None] * perp, base - h[:, None] * perp])


def _circle_lines(P2: np.ndarray, R: np.ndarray, lines: list[tuple[int, float]]) -> np.ndarray:
    """Puntos del plano a distancia R[i] de P2[i] y sobre una recta u_k = valor (pared o suelo)."""
    out = []
    for k, val in lines:
        o = 1 - k
        dk = val - P2[:, k]
        ok = np.abs(dk) <= R
        h = np.sqrt(np.maximum(R[ok] ** 2 - dk[ok] ** 2, 0.0))
        for sgn in (1, -1):
            pt = np.empty((int(ok.sum()), 2))
            pt[:, k] = val
            pt[:, o] = P2[ok, o] + sgn * h
            out.append(pt)
    return np.vstack(out) if out else np.zeros((0, 2))


def tangent_points(load: Load, ext: np.ndarray, axis: int, r: float, w: float) -> np.ndarray:
    """Centros candidatos en los que la rueda nueva toca a la vez dos objetos.

    Solo se consideran las ruedas colocadas con el mismo eje que la nueva: en el plano
    perpendicular a ese eje todas son círculos, y la rueda nueva se coloca tangente a dos
    de ellos (intersección de circunferencias) o a uno de ellos y a una pared o al suelo.
    Son las posiciones de "encaje" (empaquetado en panal) que las cajas envolventes no
    ven. A lo largo del eje, la rueda se alinea con la cara de sus vecinas o con la pared.
    Los cruces con ruedas de otra orientación los resuelve la caída por gravedad.
    """
    if len(load) == 0:
        return np.zeros((0, 3))
    same = np.flatnonzero(load.axes == axis)
    if len(same) == 0:
        return np.zeros((0, 3))
    a = axis
    u, v = (0, 1) if a == 2 else ((1 if a == 0 else 0), 2)       # plano perpendicular al eje (v = z si la rueda está de pie)
    C, Rq, Wq = load.centers[same], load.r[same] + r + 1e-9, load.w[same]
    A_vals = np.concatenate([[w / 2], C[:, a] - Wq / 2 + w / 2])  # pegada a la pared o alineada con la cara de una vecina
    A_vals = np.unique(np.round(A_vals[(A_vals >= w / 2 - EPS) & (A_vals <= load.dims[a] - w / 2 + EPS)], 9))
    lines = [(0, r), (1, r)]                                     # paredes mínimas (o suelo) del plano
    pts = []
    for A in A_vals:
        m = np.abs(C[:, a] - A) < (Wq + w) / 2 - 1e-9           # vecinas que se solapan a lo largo del eje
        if not np.any(m):
            continue
        P2 = C[m][:, [u, v]]
        Q2 = np.vstack([_circle_pairs(P2, Rq[m]), _circle_lines(P2, Rq[m], lines)])
        if len(Q2) == 0:
            continue
        Q = np.empty((len(Q2), 3))
        Q[:, a] = A
        Q[:, u] = Q2[:, 0]
        Q[:, v] = Q2[:, 1]
        pts.append(Q)
    if not pts:
        return np.zeros((0, 3))
    P = np.vstack(pts)
    return P[_inside(P, ext, load.dims)]


def place(load: Load, tire, axis: int):
    """Centro elegido para la rueda `tire` con eje `axis`, o None si no cabe."""
    ext = np.array(half_extents(tire, axis))
    r, w = tire.radius, tire.width
    P = np.vstack([extreme_points(load, ext), tangent_points(load, ext, axis, r, w)])
    if len(P) == 0:
        return None
    P = P[~load.collides(P, axis, r, w)]
    if len(P) == 0:
        return None
    load.push(P, 2, ext, axis, r, w)                      # gravedad
    for k in _preference(P):
        if _valid(load, Placement(tire, axis, tuple(float(v) for v in P[k]))):
            return P[k]
    return None


# ---------------------------------------------------------------------------
# Interfaz pública
# ---------------------------------------------------------------------------

class Decoder:
    """Decodificador con caché de prefijos. Da exactamente el mismo resultado que `decode`.

    La carga tras las k primeras ruedas solo depende de esas k ruedas. Por eso, si una
    lista nueva comparte el principio con otra ya decodificada (lo habitual en una
    búsqueda local, que cambia la lista a partir de una posición), se reutiliza esa parte
    de la carga y solo se decodifica el resto. Se guardan las `cache_size` últimas listas.

    Además, si una rueda (tipo, eje) no cabe y después no se coloca ninguna otra rueda,
    tampoco cabrá más adelante (la carga es la misma), así que no se vuelve a intentar.
    Esto evita repetir trabajo al final de la lista, cuando el camión ya está lleno.
    """

    def __init__(self, instance: Instance, cache_size: int = 8, skip_failed: bool = True):
        self.instance = instance
        self.cache_size = cache_size
        self.skip_failed = skip_failed
        self._cache: list[tuple[tuple, Load, list[int]]] = []   # (lista, carga, ruedas colocadas tras cada prefijo)
        self.genes_total = 0     # ruedas de las listas recibidas
        self.genes_reused = 0    # ruedas que no hubo que volver a decodificar gracias a la caché

    def _restore(self, seq: tuple) -> tuple[Load, list[int], int]:
        """Carga tras el prefijo común más largo con alguna lista de la caché."""
        best_len, best = 0, None
        for entry in self._cache:
            old = entry[0]
            n = min(len(old), len(seq))
            k = 0
            while k < n and old[k] == seq[k]:
                k += 1
            if k > best_len:
                best_len, best = k, entry
        load = Load(self.instance)
        if best is None:
            return load, [0], 0
        _, old_load, old_prefix = best
        n = old_prefix[best_len]
        load.placements = old_load.placements[:n]
        load.centers, load.ext = old_load.centers[:n], old_load.ext[:n]
        load.axes, load.r, load.w = old_load.axes[:n], old_load.r[:n], old_load.w[:n]
        return load, old_prefix[:best_len + 1], best_len

    def decode(self, sequence: Sequence[Gene]) -> list[Placement]:
        """Carga factible que corresponde a la lista `sequence`."""
        seq = tuple((g[0], g[1]) for g in sequence)
        load, prefix, start = self._restore(seq) if self.cache_size else (Load(self.instance), [0], 0)
        self.genes_total += len(seq)
        self.genes_reused += start
        remaining = {t.code: t.units for t in self.instance.types}
        for p in load.placements:
            remaining[p.tire.code] -= 1
        failed: set[Gene] = set()
        for code, axis in seq[start:]:
            if remaining.get(code, 0) > 0 and (code, axis) not in failed:
                tire = self.instance.type_by_code(code)
                c = place(load, tire, axis)
                if c is None:
                    if self.skip_failed:
                        failed.add((code, axis))
                else:
                    load.add(Placement(tire, axis, tuple(float(v) for v in c)))
                    remaining[code] -= 1
                    failed.clear()
            prefix.append(len(load))
        if self.cache_size:
            self._cache.insert(0, (seq, load, prefix))
            del self._cache[self.cache_size:]
        return list(load.placements)


def decode(instance: Instance, sequence: Sequence[Gene]) -> list[Placement]:
    """Convierte una lista de (tipo, eje) en una carga factible.

    Las ruedas se procesan en orden; las que no caben se descartan. Si un tipo aparece
    más veces que unidades disponibles, las repeticiones sobrantes se ignoran. Para
    decodificar muchas listas parecidas, usar `Decoder`, que es más rápido.
    """
    return Decoder(instance, cache_size=0).decode(sequence)


def random_sequence(instance: Instance, rng: random.Random) -> list[Gene]:
    """Secuencia aleatoria con todas las unidades del inventario y orientaciones al azar."""
    seq = [(t.code, rng.randrange(3)) for t in instance.types for _ in range(t.units)]
    rng.shuffle(seq)
    return seq


def initial_sequence(instance: Instance, rng: random.Random, init: str = "mayor_a_menor") -> list[Gene]:
    """Solución inicial común de las metaheurísticas (docs/04_metaheuristicas.md).

    "mayor_a_menor" (por defecto): la lista aleatoria de `random_sequence` ordenada por
    volumen de mayor a menor. El orden es estable, así que las orientaciones siguen siendo
    las aleatorias de la semilla. "aleatoria": la lista aleatoria tal cual. Solo usa las
    dimensiones de las ruedas, no su categoría.
    """
    seq = random_sequence(instance, rng)
    if init == "mayor_a_menor":
        vol = {t.code: t.volume for t in instance.types}
        return sorted(seq, key=lambda g: -vol[g[0]])
    if init == "aleatoria":
        return seq
    raise ValueError("init debe ser 'mayor_a_menor' o 'aleatoria'")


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


def placed_flags(sequence: Sequence[Gene], placements: Sequence[Placement]) -> list[bool]:
    """Para cada posición de la lista, True si esa rueda se cargó y False si se quedó fuera.

    Las ruedas se colocan en el mismo orden en que aparecen en la lista, así que basta con
    recorrer ambas a la vez. (Si una rueda se queda fuera, otra idéntica que venga justo
    después sin que se haya colocado nada en medio también se queda fuera, porque la carga
    es la misma; por eso el emparejamiento es exacto.)
    """
    flags, j = [], 0
    for code, axis in ((g[0], g[1]) for g in sequence):
        hit = j < len(placements) and placements[j].tire.code == code and placements[j].axis == axis
        flags.append(hit)
        j += hit
    return flags
