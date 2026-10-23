"""Compara los decodificadores A (rejilla), B (puntos extremos + gravedad) y
C (puntos extremos + compactación) con las mismas listas de ruedas.

Escenarios (30 semillas cada uno por defecto):
  aleatoria  todas las unidades en orden aleatorio y orientaciones aleatorias.
  volumen    todas las unidades ordenadas de mayor a menor volumen, con
             orientaciones aleatorias (simula una lista "buena", como las que
             producirán las metaheurísticas).

Salidas en results/decoders/:
  runs.csv          una fila por decodificación (datos brutos)
  summary.md        tablas resumen y contrastes estadísticos
  utilization.png   diagrama de cajas del aprovechamiento
  time.png          tiempo por decodificación
  best_<m>.json     mejor carga de cada decodificador (para el visor)

Uso:
  python scripts/compare_decoders.py              # 30 semillas, 2 procesos
  python scripts/compare_decoders.py --seeds 5    # prueba rápida
"""
import argparse
import csv
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402

from itertools import combinations  # noqa: E402

from tire_loading.decoder import METHODS as ALL_METHODS, decode, random_sequence, support_gap  # noqa: E402

METHODS = ("A", "B", "C")   # variantes a comparar (se puede cambiar con --methods)
from tire_loading.geometry import empty_volume, is_feasible, utilization  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.io_json import save_solution  # noqa: E402

OUT = ROOT / "results" / "decoders"
SCENARIOS = ("aleatoria", "volumen")
NAMES = {"A": "A · Rejilla", "B": "B · Puntos extremos + gravedad", "C": "C · Puntos extremos + compactación",
         "T": "T · Puntos extremos + tangentes + gravedad",
         "TC": "TC · Puntos extremos + tangentes + compactación",
         "T2": "T2 · T + segunda pasada (relleno)",
         "T2K": "T2K · T2 eligiendo por número de contactos",
         "T2L": "T2L · T2 eligiendo lo más bajo dentro de la zona ocupada",
         "T2A": "T2A · T2 por capas (abajo, fondo, lateral)",
         "T2G": "T2G · T2 eligiendo el menor crecimiento de la carga",
         "T2H": "T2H · T2 eligiendo el menor hueco alrededor"}
SHORT = {"A": "A\nRejilla", "B": "B\nPE + gravedad", "C": "C\nPE + compactación", "T": "T\nPE + tangentes", "TC": "TC\nPE + tang. + compact.", "T2": "T2\nT + 2.ª pasada", "T2K": "T2K\ncontactos", "T2L": "T2L\nlo más bajo", "T2A": "T2A\ncapas", "T2G": "T2G\ncrecimiento", "T2H": "T2H\nhueco"}
COLORS = {"A": "#2a78d6", "B": "#eb6834", "C": "#1baf7a", "T": "#eda100", "TC": "#e87ba4", "T2": "#008300", "T2K": "#7a5af5", "T2L": "#0aa5b5", "T2A": "#c2410c", "T2G": "#4d7c0f", "T2H": "#be185d"}


def make_sequence(inst, scenario, seed):
    rng = random.Random(seed)
    if scenario == "aleatoria":
        return random_sequence(inst, rng)
    types = sorted(inst.types, key=lambda t: -t.volume)
    return [(t.code, rng.randrange(3)) for t in types for _ in range(t.units)]


def run_one(job):
    scenario, seed, method = job
    inst = load_instance()
    seq = make_sequence(inst, scenario, seed)
    t0 = time.perf_counter()
    placements = decode(inst, seq, method)
    elapsed = time.perf_counter() - t0
    counts = {t.code: 0 for t in inst.types}
    for p in placements:
        counts[p.tire.code] += 1
    row = {
        "scenario": scenario, "seed": seed, "decoder": method,
        "utilization": utilization(placements, inst.truck),
        "empty_volume": empty_volume(placements, inst.truck),
        "n_loaded": len(placements),
        "time_s": elapsed,
        "feasible": is_feasible(placements, inst.truck),
        "max_support_gap": support_gap(placements, inst),
        **counts,
    }
    return row, [(p.tire.code, p.axis, p.center) for p in placements]


def holm(pvals):
    order = np.argsort(pvals)
    m = len(pvals)
    adj = np.empty(m)
    running = 0.0
    for k, i in enumerate(order):
        running = max(running, (m - k) * pvals[i])
        adj[i] = min(1.0, running)
    return adj


def analyse(rows):
    from scipy import stats

    lines = ["# Comparación de decodificadores", ""]
    n_seeds = len({r["seed"] for r in rows})
    lines += [f"{n_seeds} listas por escenario; las mismas listas para todos los decodificadores.", ""]
    for sc in SCENARIOS:
        sub = [r for r in rows if r["scenario"] == sc]
        if not sub:
            continue
        lines += [f"## Escenario: {sc}", "",
                  "| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        util = {}
        for m in METHODS:
            rm = sorted((r for r in sub if r["decoder"] == m), key=lambda r: r["seed"])
            u = np.array([100 * r["utilization"] for r in rm])
            util[m] = u
            lines.append(
                f"| {NAMES[m]} | {u.mean():.2f} | {u.std(ddof=1):.2f} | {np.median(u):.2f} | {u.min():.2f} | {u.max():.2f} "
                f"| {np.mean([r['n_loaded'] for r in rm]):.1f} | {np.mean([r['time_s'] for r in rm]):.2f} "
                f"| {sum(r['feasible'] for r in rm)}/{len(rm)} | {sum(r['max_support_gap'] < 1e-6 for r in rm)}/{len(rm)} |")
        if len(METHODS) >= 3:
            chi, p = stats.friedmanchisquare(*(util[m] for m in METHODS))
            lines += ["", f"**Test de Friedman** (aprovechamiento, datos pareados por lista): χ² = {chi:.2f}, p = {p:.2g}."]
        lines += ["",
                  "**Wilcoxon por pares** (corrección de Holm):", "",
                  "| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |", "|---|---|---|---|"]
        pairs = list(combinations(METHODS, 2))
        raw, info = [], []
        for a, b in pairs:
            diff = util[a] - util[b]
            res = stats.wilcoxon(util[a], util[b], zero_method="zsplit")
            raw.append(res.pvalue)
            info.append((a, b, np.median(diff), int((diff > 0).sum()), len(diff)))
        for (a, b, med, wins, n), padj in zip(info, holm(np.array(raw))):
            lines.append(f"| {a} vs {b} | {med:+.2f} | {wins}/{n} | {padj:.2g} |")
        lines.append("")
    return "\n".join(lines)


def plots(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#8a8a85", "axes.labelcolor": "#3d3d3a", "xtick.color": "#3d3d3a",
                         "ytick.color": "#3d3d3a", "grid.color": "#e6e5e0"})
    fig, axes = plt.subplots(1, 2, figsize=(3.4 * len(METHODS), 4.2), sharey=True)
    for ax, sc in zip(axes, SCENARIOS):
        data = [[100 * r["utilization"] for r in rows if r["scenario"] == sc and r["decoder"] == m] for m in METHODS]
        bp = ax.boxplot(data, widths=0.5, patch_artist=True, medianprops={"color": "#1f1f1e", "linewidth": 2},
                        whiskerprops={"color": "#8a8a85"}, capprops={"color": "#8a8a85"},
                        flierprops={"marker": "o", "markersize": 4, "markerfacecolor": "#8a8a85", "markeredgecolor": "none"})
        for patch, m in zip(bp["boxes"], METHODS):
            patch.set(facecolor=COLORS[m], alpha=0.35, edgecolor=COLORS[m], linewidth=1.5)
        for k, (m, d) in enumerate(zip(METHODS, data), start=1):
            jitter = np.random.default_rng(k).uniform(-0.12, 0.12, len(d))
            ax.scatter(k + jitter, d, s=12, color=COLORS[m], edgecolor="white", linewidth=0.6, zorder=3)
        ax.set_xticks(range(1, len(METHODS) + 1), [SHORT[m] for m in METHODS])
        ax.set_title(f"Listas: {sc}", loc="left", fontsize=11, color="#1f1f1e")
        ax.yaxis.grid(True)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Aprovechamiento del camión (%)")
    fig.tight_layout()
    fig.savefig(OUT / "utilization.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4.2))
    x = np.arange(len(SCENARIOS))
    for k, m in enumerate(METHODS):
        means = [np.mean([r["time_s"] for r in rows if r["scenario"] == sc and r["decoder"] == m]) for sc in SCENARIOS]
        width = 0.8 / len(METHODS)
        bars = ax.bar(x + (k - (len(METHODS) - 1) / 2) * width, means, width=width * 0.92, color=COLORS[m], label=NAMES[m])
        for b, v in zip(bars, means):
            ax.annotate(f"{v:.2f}", (b.get_x() + b.get_width() / 2, v), ha="center", va="bottom", fontsize=8, color="#3d3d3a")
    ax.set_xticks(x, [f"Listas: {sc}" for sc in SCENARIOS])
    ax.set_ylabel("Tiempo medio por decodificación (s)")
    ax.legend(frameon=False, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=1)
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(OUT / "time.png", dpi=160)
    plt.close(fig)


def main():
    global METHODS, OUT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--methods", nargs="+", default=list(METHODS), choices=ALL_METHODS)
    ap.add_argument("--out", default="decoders", help="subcarpeta de results/ donde guardar")
    args = ap.parse_args()
    METHODS = tuple(args.methods)
    OUT = ROOT / "results" / args.out
    OUT.mkdir(parents=True, exist_ok=True)

    jobs = [(sc, s, m) for sc in SCENARIOS for s in range(args.seeds) for m in METHODS]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(run_one, jobs))
    print(f"{len(jobs)} decodificaciones en {time.perf_counter() - t0:.0f} s")

    rows = [r for r, _ in results]
    with open(OUT / "runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    inst = load_instance()
    from tire_loading.geometry import Placement
    for m in METHODS:
        k = max((i for i, r in enumerate(rows) if r["decoder"] == m), key=lambda i: rows[i]["utilization"])
        placements = [Placement(inst.type_by_code(c), a, ctr) for c, a, ctr in results[k][1]]
        save_solution(OUT / f"best_{m}.json", f"decoder-{m}-{rows[k]['scenario']}-seed{rows[k]['seed']}", placements)

    summary = analyse(rows)
    (OUT / "summary.md").write_text(summary, encoding="utf-8")
    plots(rows)
    print(summary)


if __name__ == "__main__":
    main()
