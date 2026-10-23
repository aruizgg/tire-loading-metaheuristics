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

# Una rueda de la lista: (código del tipo, eje del cilindro: 0=X, 1=Y, 2=Z) o, con
# posición fijada, (código, eje, (x, y, z)). Ver "Posiciones fijadas" en Decoder.
Gene = tuple


def _unpack(gene) -> tuple[str, int, tuple | None]:
    """(código, eje, posición fijada o None) a partir de una rueda de la lista."""
    if len(gene) >= 3:
        return gene[0], gene[1], (tuple(gene[2]) if gene[2] is not None else None)
    return gene[0], gene[1], None
METHODS = ("A", "B", "C", "T", "TC", "T2", "T2K", "T2L", "T2A", "T2G", "T2H")
TANGENT_METHODS = ("T", "TC", "T2", "T2K", "T2L", "T2A", "T2G", "T2H")
SECOND_PASS_METHODS = ("T2", "T2K", "T2L", "T2A", "T2G", "T2H")
# regla de elección entre las candidatas válidas (ver _choose):
#   "fondo"     más al fondo, después más baja, después más pegada al lateral (x, z, y)
#   "contactos" la que toca más cosas (paredes y ruedas); empates con la regla "fondo"
#   "bajo"      dentro de la zona ya ocupada, la más baja; si hay que avanzar, lo menos posible
#   "capas"     más baja, después más al fondo, después más pegada al lateral (z, x, y)
#   "crecimiento" la que menos alarga la zona ocupada hacia la puerta; empates con "fondo"
#   "hueco"     la que deja menos espacio libre alrededor (6 direcciones); empates con "fondo"
RULES = {"T2K": "contactos", "T2L": "bajo", "T2A": "capas", "T2G": "crecimiento", "T2H": "hueco"}
CONTACT_GAP = 1e-3  # distancia (m) por debajo de la cual se considera que dos objetos se tocan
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
            sub.centers, sub.ext, sub.axes = load.centers[near], load.ext[near], load.axes[near]
            sub.r, sub.w = load.r[near], load.w[near]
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


HOLE_RADIUS = 2.5   # m: con huecos conocidos, solo se usan para las tangencias las ruedas a menos de esta distancia


def tangent_points(load: Load, ext: np.ndarray, axis: int, r: float, w: float,
                   holes: np.ndarray | None = None) -> np.ndarray:
    """Centros candidatos en los que la rueda nueva toca a la vez dos objetos.

    Solo se consideran las ruedas colocadas con el mismo eje que la nueva: en el plano
    perpendicular a ese eje todas son círculos, y la rueda nueva se coloca tangente a dos
    de ellos (intersección de circunferencias) o a uno de ellos y a una pared o al suelo.
    Son las posiciones de "encaje" (empaquetado en panal) que las cajas envolventes no
    ven. A lo largo del eje, la rueda se alinea con la cara de sus vecinas o con la pared.
    Los cruces con ruedas de otra orientación los resuelve la caída por gravedad.

    Si se indican `holes` (centros de las ruedas que acaban de sacarse), solo se usan las
    ruedas cercanas a esos huecos: el resto del camión ya se intentó rellenar antes.
    """
    if len(load) == 0:
        return np.zeros((0, 3))
    same = np.flatnonzero(load.axes == axis)
    if holes is not None and len(same):
        d = np.min(np.linalg.norm(load.centers[same][:, None, :] - holes[None, :, :], axis=2), axis=1)
        same = same[d < HOLE_RADIUS]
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


def count_contacts(load: Load, P: np.ndarray, ext: np.ndarray, axis: int, r: float, w: float,
                   gap: float = CONTACT_GAP) -> np.ndarray:
    """Para cada centro de P, número de objetos que toca la rueda: paredes, suelo, techo y ruedas.

    Una pared se toca si la caja envolvente está a menos de `gap` de ella (un cilindro toca
    las seis caras de su caja). Una rueda se toca si, agrandando la nueva `gap` en radio y
    anchura, choca con ella (misma comprobación exacta que `collides`).
    """
    n = np.sum(P - ext <= gap, axis=1) + np.sum(P + ext >= load.dims - gap, axis=1)
    if len(load) and len(P):
        rg, wg = r + gap, w + 2 * gap
        ci, qi, D = load._near_pairs(P, axis, rg, wg, (0, 1, 2))
        if len(ci):
            g = required_separation(2, axis, rg, wg, D, load.axes[qi], load.r[qi], load.w[qi])
            touch = np.abs(D[:, 2]) < g - TOL
            n = n + np.bincount(ci[touch], minlength=len(P))
    return n


def free_gap(load: Load, P: np.ndarray, d: int, sign: int, ext, axis: int, r: float, w: float) -> np.ndarray:
    """Distancia libre desde cada candidato, en la dirección `sign`·d, hasta una pared o una rueda."""
    t = (load.dims[d] - ext[d] - P[:, d]) if sign > 0 else (P[:, d] - ext[d])
    t = t.copy()
    if len(load) and len(P):
        ci, qi, D = load._near_pairs(P, axis, r, w, tuple(k for k in range(3) if k != d))
        ahead = sign * D[:, d] < 0                       # ruedas que hay en esa dirección
        ci, qi, D = ci[ahead], qi[ahead], D[ahead]
        if len(ci):
            g = required_separation(d, axis, r, w, D, load.axes[qi], load.r[qi], load.w[qi])
            blocking = g > NO_LIMIT
            gap = np.maximum(np.abs(D[blocking, d]) - g[blocking], 0.0)
            np.minimum.at(t, ci[blocking], gap)
    return np.maximum(t, 0.0)


def surrounding_gap(load: Load, P: np.ndarray, ext, axis: int, r: float, w: float) -> np.ndarray:
    """Espacio libre alrededor de cada candidato: suma de las distancias libres en las seis
    direcciones, cada una limitada al tamaño de la propia rueda en esa dirección (un hueco
    mayor que la rueda ya es espacio abierto, no un hueco que se deja)."""
    total = np.zeros(len(P))
    for d in range(3):
        for sign in (-1, 1):
            total += np.minimum(free_gap(load, P, d, sign, ext, axis, r, w), 2 * ext[d])
    return total


def _choose(load: Load, P: np.ndarray, ext, axis, r, w, rule: str) -> np.ndarray:
    """Índices de las candidatas ordenados de mejor a peor según la regla de elección."""
    Q = np.round(P, 9)
    if rule == "contactos":
        n = count_contacts(load, P, ext, axis, r, w)
        return np.lexsort((Q[:, 1], Q[:, 2], Q[:, 0], -n))
    if rule == "bajo":
        front = float(np.max(load.centers[:, 0] + load.ext[:, 0])) if len(load) else 0.0
        growth = np.round(np.maximum(0.0, P[:, 0] + ext[0] - front), 9)
        return np.lexsort((Q[:, 1], Q[:, 0], Q[:, 2], growth))
    if rule == "capas":
        return np.lexsort((Q[:, 1], Q[:, 0], Q[:, 2]))
    if rule == "crecimiento":
        front = float(np.max(load.centers[:, 0] + load.ext[:, 0])) if len(load) else 0.0
        growth = np.round(np.maximum(0.0, P[:, 0] + ext[0] - front), 9)
        return np.lexsort((Q[:, 1], Q[:, 2], Q[:, 0], growth))
    if rule == "hueco":
        h = np.round(surrounding_gap(load, P, ext, axis, r, w), 6)
        return np.lexsort((Q[:, 1], Q[:, 2], Q[:, 0], h))
    return _preference(P)


def _place_EP(load: Load, tire, ext, axis, r, w, compact: bool, max_rounds: int = 20,
              tangent: bool = False, holes: np.ndarray | None = None, rule: str = "fondo"):
    P = extreme_points(load, ext)
    if tangent:
        P = np.vstack([P, tangent_points(load, ext, axis, r, w, holes)])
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
    for k in _choose(load, P, ext, axis, r, w, rule):
        if _valid(load, Placement(tire, axis, tuple(float(v) for v in P[k]))):
            return P[k]
    return None


# ---------------------------------------------------------------------------
# Interfaz pública
# ---------------------------------------------------------------------------

class Decoder:
    """Decodificador con caché de prefijos. Da exactamente el mismo resultado que `decode`.

    El decodificador procesa la lista en orden y la carga tras las k primeras ruedas
    solo depende de esas k ruedas. Por eso, si una lista nueva comparte el principio
    con otra ya decodificada (lo habitual en una búsqueda local, que cambia la lista a
    partir de una posición), se reutiliza esa parte de la carga y solo se decodifica
    el resto. Se guardan las `cache_size` últimas listas decodificadas.

    Además, si una rueda (tipo, eje) no cabe y después no se coloca ninguna otra rueda,
    tampoco cabrá más adelante (la carga es la misma), así que no se vuelve a intentar.
    Esto evita repetir trabajo al final de la lista, cuando el camión ya está lleno.
    """

    def __init__(self, instance: Instance, method: str = "B", grid_step: float = 0.10,
                 cache_size: int = 8, skip_failed: bool = True, try_orientations: bool = True,
                 local_tangent: bool = True):
        if method not in METHODS:
            raise ValueError(f"método desconocido: {method}")
        self.instance = instance
        self.method = method
        self.grid_step = grid_step
        self.cache_size = cache_size
        self.skip_failed = skip_failed
        # con posiciones fijadas: al rellenar, si una rueda no cabe en su orientación, probar las otras dos
        self.try_orientations = try_orientations
        # T con huecos conocidos: tangencias solo cerca del hueco (ver tangent_points)
        self.local_tangent = local_tangent
        self._holes = None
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
        return self.decode_detailed(sequence)[0]

    def decode_detailed(self, sequence: Sequence[Gene]) -> tuple[list[Placement], list]:
        """Devuelve la carga y, para cada rueda de la lista, (eje usado, centro) o None si no cabe."""
        holes = [tuple(g[3]) for g in sequence if len(g) >= 4 and g[3] is not None]
        seq = tuple((c, a, p) if p is not None else (c, a) for c, a, p in map(_unpack, sequence))
        if any(len(g) == 3 for g in seq):
            return self._decode_anchored(seq, holes)
        placements = self._decode_free(seq)
        centers = _centers_by_gene(seq, placements)
        if self.method in SECOND_PASS_METHODS and any(c is None for c in centers):
            # segunda pasada: con lo colocado ya fijo, se aplica el mismo relleno que en los
            # movimientos de sacar y rellenar (tres orientaciones, pasadas hasta que no entra nada)
            fixed = tuple((c, a, ctr[1]) if ctr is not None else (c, a)
                          for (c, a), ctr in zip(seq, centers))
            return self._decode_anchored(fixed, None)
        return placements, centers

    def _decode_anchored(self, seq: tuple, holes: list | None = None) -> tuple[list[Placement], list]:
        """Posiciones fijadas: las ruedas que las tienen se quedan en ellas.

        1. Las ruedas con posición fijada se colocan en ella, de abajo arriba; solo pueden
           bajar (por gravedad) si ya no tienen nada debajo. Si su sitio está ocupado o se
           sale del camión, pasan a la fase 2.
        2. Las ruedas sin posición fijada se colocan en el orden de la lista con la regla
           normal del decodificador, en los huecos que quedan libres.
        Así, cambiar una rueda solo afecta a esa rueda y, como mucho, a las que tenía encima.
        """
        self.genes_total += len(seq)
        load = Load(self.instance)
        remaining = {t.code: t.units for t in self.instance.types}
        centers: list = [None] * len(seq)
        pending = []
        dropped: list = []
        hinted = sorted((i for i, g in enumerate(seq) if len(g) == 3), key=lambda i: (seq[i][2][2], i))
        hinted_set = set(hinted)
        for i in hinted:
            code, axis, pos = seq[i]
            if remaining.get(code, 0) <= 0:
                continue
            tire = self.instance.type_by_code(code)
            ext = np.array(half_extents(tire, axis))
            P = np.array([pos], dtype=float)
            ok = _inside(P, ext, load.dims)[0] and not load.collides(P, axis, tire.radius, tire.width)[0]
            if ok:
                load.push(P, 2, ext, axis, tire.radius, tire.width)      # gravedad
                p = Placement(tire, axis, tuple(float(v) for v in P[0]))
                if _valid(load, p):
                    load.add(p)
                    remaining[code] -= 1
                    centers[i] = (axis, p.center)
                    if p.center[2] < pos[2] - 1e-9:          # ha caído: su sitio anterior también es hueco
                        dropped.append(pos)
                    continue
            pending.append(i)
        self.genes_reused += len(hinted) - len(pending)
        # Relleno: se recorren en el orden de la lista las ruedas sin posición fijada y se
        # intenta meter cada una. Si en una pasada entra alguna, se repite con las que siguen
        # fuera, hasta que en una pasada completa no entre ninguna más.
        todo = sorted(pending + [i for i in range(len(seq)) if i not in hinted_set])
        # huecos conocidos (ruedas recién sacadas o caídas): las tangencias se buscan solo cerca
        known = list(holes or []) + dropped + [seq[i][2] for i in pending]
        self._holes = np.array(known, dtype=float) if (holes and self.local_tangent) else None
        while todo:
            failed: set = set()
            still_out = []
            for i in todo:
                code, axis = seq[i][0], seq[i][1]
                if remaining.get(code, 0) <= 0:
                    continue
                axes = [axis] + ([a for a in range(3) if a != axis] if self.try_orientations else [])
                placed = False
                for a in axes:
                    if (code, a) in failed:
                        continue
                    c = self._place_rule(load, code, a)
                    if c is None:
                        if self.skip_failed:
                            failed.add((code, a))
                        continue
                    tire = self.instance.type_by_code(code)
                    p = Placement(tire, a, tuple(float(v) for v in c))
                    load.add(p)
                    remaining[code] -= 1
                    centers[i] = (a, p.center)
                    failed.clear()
                    placed = True
                    break
                if not placed:
                    still_out.append(i)
            if len(still_out) == len(todo):
                break
            todo = still_out
        self._holes = None
        return list(load.placements), centers

    def _place_rule(self, load: Load, code: str, axis: int):
        tire = self.instance.type_by_code(code)
        ext = np.array(half_extents(tire, axis))
        r, w = tire.radius, tire.width
        if self.method == "A":
            return _place_A(load, tire, ext, axis, r, w, self.grid_step)
        return _place_EP(load, tire, ext, axis, r, w, compact=(self.method in ("C", "TC")),
                         tangent=(self.method in TANGENT_METHODS), holes=self._holes,
                         rule=RULES.get(self.method, "fondo"))

    def _decode_free(self, seq: tuple) -> list[Placement]:
        """Decodificación normal (sin posiciones fijadas), con caché de prefijos."""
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
                ext = np.array(half_extents(tire, axis))
                r, w = tire.radius, tire.width
                if self.method == "A":
                    c = _place_A(load, tire, ext, axis, r, w, self.grid_step)
                else:
                    c = _place_EP(load, tire, ext, axis, r, w, compact=(self.method in ("C", "TC")),
                                  tangent=(self.method in TANGENT_METHODS),
                                  rule=RULES.get(self.method, "fondo"))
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


def decode(instance: Instance, sequence: Sequence[Gene], method: str = "B",
           grid_step: float = 0.10) -> list[Placement]:
    """Convierte una secuencia de (tipo, eje) en una carga factible.

    Las ruedas se procesan en orden; las que no caben se descartan. Si un tipo
    aparece más veces que unidades disponibles, las repeticiones sobrantes se ignoran.
    Para decodificar muchas listas parecidas, usar `Decoder`, que es más rápido.
    """
    return Decoder(instance, method, grid_step, cache_size=0).decode(sequence)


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


def _centers_by_gene(sequence: Sequence[Gene], placements: Sequence[Placement]) -> list:
    """Centro de cada rueda de la lista (None si no cabe), en decodificación normal.

    En la decodificación normal las ruedas se colocan en el mismo orden en que aparecen
    en la lista, así que basta con recorrer ambas a la vez. (Si una rueda se descarta,
    otra idéntica que venga justo después sin que se haya colocado nada en medio también
    se descarta, porque la carga es la misma; por eso el emparejamiento es exacto.)
    """
    centers, j = [], 0
    for gene in sequence:
        code, axis, _ = _unpack(gene)
        if j < len(placements) and placements[j].tire.code == code and placements[j].axis == axis:
            centers.append((axis, placements[j].center))
            j += 1
        else:
            centers.append(None)
    return centers


def anchor_sequence(sequence: Sequence[Gene], centers: Sequence) -> list[Gene]:
    """Fija en la lista la posición de cada rueda cargada: (código, eje usado, centro o None)."""
    out = []
    for (code, axis, _), placed in zip(map(_unpack, sequence), centers):
        out.append((code, placed[0], placed[1]) if placed is not None else (code, axis, None))
    return out


def placed_flags(sequence: Sequence[Gene], placements: Sequence[Placement]) -> list[bool]:
    """Para cada posición de la lista, True si esa rueda se cargó y False si se descartó."""
    if sequence and all(len(g) >= 3 for g in sequence):      # lista con posiciones fijadas
        return [g[2] is not None for g in sequence]
    return [c is not None for c in _centers_by_gene(sequence, placements)]
