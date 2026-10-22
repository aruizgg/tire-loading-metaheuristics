"""Ajuste de parámetros: ejecuta una configuración de un algoritmo con las semillas de ajuste.

Las semillas de ajuste (100-109 por defecto) son distintas de las de la comparación final
(0-29), para no adaptar los algoritmos a las ejecuciones con las que se van a comparar.

Uso:
  # ejecutar una configuración (se guarda en results/tuning/<algoritmo>/<nombre>.csv)
  python scripts/tune.py run ils base
  python scripts/tune.py run ils k10 --set strength=10
  python scripts/tune.py run random base

  # la mejor carga de cada configuración queda en results/tuning/<algoritmo>/<nombre>_best.json

  # tabla con todas las configuraciones probadas de un algoritmo
  python scripts/tune.py summary ils
  python scripts/tune.py summary ils --ref base     # compara cada una con 'base' (Wilcoxon)

Para añadir un algoritmo, regístralo en ALGORITHMS.
"""
import argparse
import csv
import inspect
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402

from tire_loading.framework import run_algorithm  # noqa: E402
from tire_loading.ils import ils  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.io_json import to_dict  # noqa: E402
from tire_loading.random_search import random_search  # noqa: E402

ALGORITHMS = {
    "ils": ils,
    "random": random_search,
}
TUNING_SEEDS = list(range(100, 110))
BUDGET = 500
OUT = ROOT / "results" / "tuning"


def parse_value(v: str):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def full_params(algo, params):
    """Parámetros explícitos más los valores por defecto del algoritmo."""
    sig = inspect.signature(ALGORITHMS[algo])
    defaults = {k: v.default for k, v in sig.parameters.items() if v.default is not inspect.Parameter.empty}
    return {**defaults, **params}


def run_one(job):
    algo, seed, budget, params = job
    rec = run_algorithm(algo, ALGORITHMS[algo], load_instance(), seed, budget, **params)
    row = rec.to_row()
    row["params"] = json.dumps(full_params(algo, params), sort_keys=True)
    row["history"] = json.dumps(rec.history)
    row["best_sequence"] = json.dumps(rec.best_sequence)
    return row, to_dict(f"{algo}-seed{seed}", rec.best_placements)


def cmd_run(args):
    params = dict(kv.split("=", 1) for kv in args.set)
    params = {k: parse_value(v) for k, v in params.items()}
    jobs = [(args.algorithm, s, args.budget, params) for s in args.seeds]
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(run_one, jobs))
    rows = [r for r, _ in results]
    out = OUT / args.algorithm
    out.mkdir(parents=True, exist_ok=True)
    k = max(range(len(rows)), key=lambda i: rows[i]["utilization"])   # mejor carga, para el visor
    (out / f"{args.name}_best.json").write_text(json.dumps(results[k][1], indent=2), encoding="utf-8")
    path = out / f"{args.name}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    u = np.array([100 * r["utilization"] for r in rows])
    print(f"{args.algorithm}/{args.name} {params}: media {u.mean():.2f} %, desv. {u.std(ddof=1):.2f}, "
          f"mín {u.min():.2f}, máx {u.max():.2f}, tiempo medio {np.mean([r['time_s'] for r in rows]):.0f} s "
          f"-> {path.relative_to(ROOT)}")


def load_config(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return {int(r["seed"]): r for r in rows}


def cmd_summary(args):
    from scipy import stats
    folder = OUT / args.algorithm
    configs = {p.stem: load_config(p) for p in sorted(folder.glob("*.csv"))}
    if not configs:
        sys.exit(f"No hay configuraciones en {folder}")
    ref = configs.get(args.ref) if args.ref else None
    lines = [f"| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Tiempo medio (s) |"
             + (f" Δ mediana vs {args.ref} (p.p.) | p (Wilcoxon) |" if ref else ""),
             "|---|---|---|---|---|---|---|---|---|---|" + ("---|---|" if ref else "")]
    for name, rows in configs.items():
        seeds = sorted(rows)
        u = np.array([100 * float(rows[s]["utilization"]) for s in seeds])
        last_impr = [json.loads(rows[s]["history"])[-2][0] if len(json.loads(rows[s]["history"])) > 1 else 0 for s in seeds]
        line = (f"| {name} | `{rows[seeds[0]]['params']}` | {len(seeds)} | {u.mean():.2f} | {u.std(ddof=1):.2f} | {np.median(u):.2f} "
                f"| {u.min():.2f} | {u.max():.2f} | {np.mean(last_impr):.0f} | {np.mean([float(rows[s]['time_s']) for s in seeds]):.0f} |")
        if ref:
            common = [s for s in seeds if s in ref]
            a = np.array([100 * float(rows[s]["utilization"]) for s in common])
            b = np.array([100 * float(ref[s]["utilization"]) for s in common])
            if name == args.ref or np.allclose(a, b):
                line += " — | — |"
            else:
                p = stats.wilcoxon(a, b, zero_method="zsplit").pvalue
                line += f" {np.median(a - b):+.2f} | {p:.2g} |"
        lines.append(line)
    text = "\n".join(lines)
    (folder / "summary.md").write_text(f"# Ajuste: {args.algorithm}\n\nPresupuesto: {BUDGET} evaluaciones.\n\n{text}\n", encoding="utf-8")
    print(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("algorithm", choices=ALGORITHMS)
    r.add_argument("name")
    r.add_argument("--set", nargs="*", default=[], metavar="PARAM=VALOR")
    r.add_argument("--seeds", type=int, nargs="*", default=TUNING_SEEDS)
    r.add_argument("--budget", type=int, default=BUDGET)
    r.add_argument("--workers", type=int, default=2)
    s = sub.add_parser("summary")
    s.add_argument("algorithm", choices=ALGORITHMS)
    s.add_argument("--ref", default=None)
    args = ap.parse_args()
    cmd_run(args) if args.cmd == "run" else cmd_summary(args)


if __name__ == "__main__":
    main()
