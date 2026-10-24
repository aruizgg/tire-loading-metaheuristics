"""Ajuste de parámetros: ejecuta una configuración de un algoritmo con las semillas de ajuste.

Las semillas de ajuste (100-119 por defecto) son distintas de las de la comparación final
(0-29), para no adaptar los algoritmos a las ejecuciones con las que se van a comparar.

Uso:
  # ejecutar una configuración (se guarda en results/<algoritmo>/ajuste/<algoritmo>_<nombre>.csv)
  python scripts/tune.py run sa base
  python scripts/tune.py run sa t50 --set t0=50
  python scripts/tune.py run random base
  python scripts/tune.py run ils base
  python scripts/tune.py run ils k25 --set max_fails=25

  # la mejor carga de cada configuración, para el visor, queda en
  # results/<algoritmo>/ajuste/<algoritmo>_<nombre>_mejor_semilla<s>_visor.json

  # tabla con todas las configuraciones probadas de un algoritmo
  python scripts/tune.py summary sa
  python scripts/tune.py summary sa --ref base      # compara cada una con 'base' (Wilcoxon)

Para añadir un algoritmo, regístralo en ALGORITHMS.
"""
import argparse
import csv
import inspect
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402

from tire_loading.framework import DEFAULT_PATIENCE, run_algorithm  # noqa: E402
from tire_loading.ils import ils  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.io_json import to_dict  # noqa: E402
from tire_loading.random_search import random_search  # noqa: E402

ALGORITHMS = {
    "random": random_search,
    "ils": ils,
}
TUNING_SEEDS = list(range(100, 120))   # 20 semillas de ajuste
MAX_EVALUATIONS = 5000   # tope de seguridad común
RESULTS = ROOT / "results"


def tuning_dir(algorithm: str) -> Path:
    """Carpeta de los resultados del ajuste de un algoritmo: results/<algoritmo>/ajuste/."""
    return RESULTS / algorithm / "ajuste"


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
    algo, seed, patience, params = job
    rec = run_algorithm(algo, ALGORITHMS[algo], load_instance(), seed, patience, MAX_EVALUATIONS, **params)
    row = rec.to_row()
    row["params"] = json.dumps(full_params(algo, params), sort_keys=True)
    row["history"] = json.dumps(rec.history)
    row["best_sequence"] = json.dumps(rec.best_sequence)
    return row, to_dict(f"{algo} semilla {seed}", rec.best_placements)


def cmd_run(args):
    params = dict(kv.split("=", 1) for kv in args.set)
    params = {k: parse_value(v) for k, v in params.items()}
    out = tuning_dir(args.algorithm)
    out.mkdir(parents=True, exist_ok=True)
    prefix = f"{args.algorithm}_{args.name}"          # p. ej. ils_base

    # Cada semilla terminada se guarda al momento en <algoritmo>_<nombre>.partial.jsonl. Si el proceso
    # se corta, al relanzar el mismo comando se reutilizan las semillas ya hechas.
    partial = out / f"{prefix}.partial.jsonl"
    signature = json.dumps({"params": full_params(args.algorithm, params), "patience": args.patience}, sort_keys=True)
    done_by_seed = {}
    if partial.exists():
        for line in partial.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec["signature"] == signature:
                done_by_seed[rec["row"]["seed"]] = (rec["row"], rec["solution"])
        if done_by_seed:
            print(f"  Se reutilizan {len(done_by_seed)} semillas ya terminadas de {partial.name}", flush=True)

    jobs = [(args.algorithm, s, args.patience, params) for s in args.seeds if s not in done_by_seed]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=args.workers) as ex, open(partial, "a", encoding="utf-8") as fp:
        futures = [ex.submit(run_one, job) for job in jobs]
        for done, fut in enumerate(as_completed(futures), start=len(done_by_seed) + 1):
            row, solution = fut.result()
            done_by_seed[row["seed"]] = (row, solution)
            fp.write(json.dumps({"signature": signature, "row": row, "solution": solution}) + "\n")
            fp.flush()
            print(f"  [{done}/{len(args.seeds)}] semilla {row['seed']}: {100 * row['utilization']:.2f} %, "
                  f"{row['evaluations']} evaluaciones, {row['time_s']:.0f} s "
                  f"(transcurrido {time.perf_counter() - t0:.0f} s)", flush=True)
    results = [done_by_seed[s] for s in args.seeds]
    rows = [r for r, _ in results]
    k = max(range(len(rows)), key=lambda i: rows[i]["utilization"])   # mejor carga, para el visor
    for old in out.glob(f"{prefix}_mejor_semilla*_visor.json"):   # de una ejecución anterior de esta configuración
        old.unlink()
    best_path = out / f"{prefix}_mejor_semilla{rows[k]['seed']}_visor.json"
    best_path.write_text(json.dumps(results[k][1], indent=2), encoding="utf-8")
    path = out / f"{prefix}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    partial.unlink()                                  # ya está todo en el CSV
    u = np.array([100 * r["utilization"] for r in rows])
    print(f"{args.algorithm}/{args.name} {params}: media {u.mean():.2f} %, desv. {u.std(ddof=1):.2f}, "
          f"mín {u.min():.2f}, máx {u.max():.2f}, evaluaciones {np.mean([r['evaluations'] for r in rows]):.0f}, "
          f"hasta la mejor {np.mean([r['time_to_best_s'] for r in rows]):.0f} s, tiempo medio {np.mean([r['time_s'] for r in rows]):.0f} s "
          f"-> {path.relative_to(ROOT)}")


def load_config(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return {int(r["seed"]): r for r in rows}


def cmd_summary(args):
    from scipy import stats
    folder = tuning_dir(args.algorithm)
    n = len(args.algorithm) + 1                        # quita el prefijo <algoritmo>_ del nombre
    configs = {p.stem[n:]: load_config(p) for p in sorted(folder.glob(f"{args.algorithm}_*.csv"))}
    if not configs:
        sys.exit(f"No hay configuraciones en {folder}")
    ref = configs.get(args.ref) if args.ref else None
    lines = [f"| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) |"
             + (f" Δ mediana vs {args.ref} (p.p.) | p (Wilcoxon) |" if ref else ""),
             "|---|---|---|---|---|---|---|---|---|---|---|---|" + ("---|---|" if ref else "")]
    for name, rows in configs.items():
        seeds = sorted(rows)
        u = np.array([100 * float(rows[s]["utilization"]) for s in seeds])
        last_impr = [int(rows[s]["last_improvement"]) for s in seeds]
        total_ev = [int(rows[s]["evaluations"]) for s in seeds]
        line = (f"| {name} | `{rows[seeds[0]]['params']}` | {len(seeds)} | {u.mean():.2f} | {u.std(ddof=1):.2f} | {np.median(u):.2f} "
                f"| {u.min():.2f} | {u.max():.2f} | {np.mean(last_impr):.0f} | {np.mean(total_ev):.0f} | {np.mean([float(rows[s]['time_to_best_s']) for s in seeds]):.0f} | {np.mean([float(rows[s]['time_s']) for s in seeds]):.0f} |")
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
    (folder / f"{args.algorithm}_ajuste_resumen.md").write_text(f"# Ajuste: {args.algorithm}\n\nParada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad {MAX_EVALUATIONS}.\n\n{text}\n", encoding="utf-8")
    print(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("algorithm", choices=ALGORITHMS)
    r.add_argument("name")
    r.add_argument("--set", nargs="*", default=[], metavar="PARAM=VALOR")
    r.add_argument("--seeds", type=int, nargs="*", default=TUNING_SEEDS)
    r.add_argument("--patience", type=int, default=DEFAULT_PATIENCE,
                   help="evaluaciones seguidas sin mejora para parar (X, 500 por defecto)")
    r.add_argument("--workers", type=int, default=2)
    s = sub.add_parser("summary")
    s.add_argument("algorithm", choices=ALGORITHMS)
    s.add_argument("--ref", default=None)
    args = ap.parse_args()
    cmd_run(args) if args.cmd == "run" else cmd_summary(args)


if __name__ == "__main__":
    main()
