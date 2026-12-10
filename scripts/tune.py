"""Ajuste de parámetros: ejecuta configuraciones de un algoritmo con las semillas de ajuste.

Las semillas de ajuste (100-119 por defecto) son distintas de las de la comparación final
(0-29), para no adaptar los algoritmos a las ejecuciones con las que se van a comparar.

Uso:
  # ejecutar una configuración (se guarda en results/<algoritmo>/ajuste/<algoritmo>_<nombre>.csv)
  python scripts/tune.py run sa base
  python scripts/tune.py run sa t50 --set t0=50
  python scripts/tune.py run random base
  python scripts/tune.py run ils base
  python scripts/tune.py run ils k25 --set max_fails=25
  python scripts/tune.py run vnd base
  python scripts/tune.py run vnd rvnd --set variant=aleatorio

  # varias configuraciones a la vez, compartiendo los procesos (no quedan procesadores
  # parados mientras terminan las últimas semillas de una configuración)
  python scripts/tune.py runmany ils --config tramo5 segment=5 --config tramo20 segment=20 --workers 10

  # presupuesto fijo en lugar de parada por estancamiento, en otra subcarpeta de results/<algoritmo>/
  python scripts/tune.py runmany ils --config base_4000 --patience 1000000 --max-evaluations 4000 --folder presupuesto --workers 10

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
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402

from tire_loading.framework import DEFAULT_PATIENCE, run_algorithm  # noqa: E402
from tire_loading.ils_zonas import ils_zonas  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.io_json import to_dict  # noqa: E402
from tire_loading.random_search import random_search  # noqa: E402
from tire_loading.vnd import vnd  # noqa: E402
from tire_loading.recocido import recocido  # noqa: E402

ALGORITHMS = {
    "random": random_search,
    "ils": ils_zonas,           # ILS por zonas de tamaño (docs/04_metaheuristicas.md)
    "vnd": vnd,                 # VND (docs/04_metaheuristicas.md, apartado 3)
    "rs": recocido,
}
TUNING_SEEDS = list(range(100, 120))   # 20 semillas de ajuste
MAX_EVALUATIONS = 5000   # tope de seguridad común
RESULTS = ROOT / "results"


def tuning_dir(algorithm: str, folder: str = "ajuste") -> Path:
    """Carpeta de los resultados: results/<algoritmo>/ajuste/ (u otra subcarpeta)."""
    return RESULTS / algorithm / folder


def parse_value(v: str):
    try:
        return json.loads(v)
    except json.JSONDecodeError:
        return v


def parse_params(pairs) -> dict:
    """['max_fails=25', 'segment=20'] -> {'max_fails': 25, 'segment': 20}"""
    return {k: parse_value(v) for k, v in (kv.split("=", 1) for kv in pairs)}


def full_params(algo, params):
    """Parámetros explícitos más los valores por defecto del algoritmo."""
    sig = inspect.signature(ALGORITHMS[algo])
    defaults = {k: v.default for k, v in sig.parameters.items() if v.default is not inspect.Parameter.empty}
    return {**defaults, **params}


def run_one(job):
    algo, seed, patience, max_evaluations, params = job
    rec = run_algorithm(algo, ALGORITHMS[algo], load_instance(), seed, patience, max_evaluations, **params)
    row = rec.to_row()
    row["params"] = json.dumps(full_params(algo, params), sort_keys=True)
    row["history"] = json.dumps(rec.history)
    row["best_sequence"] = json.dumps(rec.best_sequence)
    return row, to_dict(f"{algo} semilla {seed}", rec.best_placements)


class Config:
    """Una configuración en ejecución: sus semillas terminadas y su fichero parcial.

    Cada semilla terminada se guarda al momento en <algoritmo>_<nombre>.partial.jsonl. Si el
    proceso se corta, al relanzar el mismo comando se reutilizan las semillas ya hechas.
    """

    def __init__(self, algorithm: str, name: str, params: dict, patience: int,
                 max_evaluations: int = MAX_EVALUATIONS, folder: str = "ajuste"):
        self.algorithm, self.name, self.params, self.patience = algorithm, name, params, patience
        self.max_evaluations = max_evaluations
        self.out = tuning_dir(algorithm, folder)
        self.out.mkdir(parents=True, exist_ok=True)
        self.prefix = f"{algorithm}_{name}"                    # p. ej. ils_base
        self.partial = self.out / f"{self.prefix}.partial.jsonl"
        signature = {"params": full_params(algorithm, params), "patience": patience}
        if max_evaluations != MAX_EVALUATIONS:                 # así siguen valiendo los parciales anteriores
            signature["max_evaluations"] = max_evaluations
        self.signature = json.dumps(signature, sort_keys=True)
        self.done = {}                                         # semilla -> (fila, solución para el visor)
        if self.partial.exists():
            for line in self.partial.read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                if rec["signature"] == self.signature:
                    self.done[rec["row"]["seed"]] = (rec["row"], rec["solution"])
            if self.done:
                print(f"  Se reutilizan {len(self.done)} semillas ya terminadas de {self.partial.name}", flush=True)
        self._fp = None

    def add(self, row: dict, solution: dict) -> None:
        self.done[row["seed"]] = (row, solution)
        if self._fp is None:
            self._fp = open(self.partial, "a", encoding="utf-8")
        self._fp.write(json.dumps({"signature": self.signature, "row": row, "solution": solution}) + "\n")
        self._fp.flush()

    def close(self) -> None:
        if self._fp is not None:
            self._fp.close()
            self._fp = None

    def finish(self, seeds: list[int]) -> None:
        """Escribe el CSV y la mejor carga, y borra el fichero parcial."""
        self.close()
        results = [self.done[s] for s in seeds]
        rows = [r for r, _ in results]
        k = max(range(len(rows)), key=lambda i: rows[i]["utilization"])   # mejor carga, para el visor
        for old in self.out.glob(f"{self.prefix}_mejor_semilla*_visor.json"):   # de una ejecución anterior
            old.unlink()
        best_path = self.out / f"{self.prefix}_mejor_semilla{rows[k]['seed']}_visor.json"
        best_path.write_text(json.dumps(results[k][1], indent=2), encoding="utf-8")
        path = self.out / f"{self.prefix}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        if self.partial.exists():
            self.partial.unlink()                              # ya está todo en el CSV
        u = np.array([100 * r["utilization"] for r in rows])
        print(f"{self.algorithm}/{self.name} {self.params}: media {u.mean():.2f} %, desv. {u.std(ddof=1):.2f}, "
              f"mín {u.min():.2f}, máx {u.max():.2f}, evaluaciones {np.mean([r['evaluations'] for r in rows]):.0f}, "
              f"hasta la mejor {np.mean([r['time_to_best_s'] for r in rows]):.0f} s, tiempo medio {np.mean([r['time_s'] for r in rows]):.0f} s "
              f"-> {path.relative_to(ROOT)}", flush=True)


def run_configs(algorithm: str, configs: list[tuple[str, dict]], seeds: list[int], patience: int, workers: int,
                max_evaluations: int = MAX_EVALUATIONS, folder: str = "ajuste", stop_after: float | None = None) -> None:
    """Ejecuta varias configuraciones con las mismas semillas, compartiendo los procesos.

    Las ejecuciones se reparten por semilla (todas las configuraciones de la semilla 100,
    después las de la 101...), así que las configuraciones avanzan a la par. Cada ejecución
    depende solo de su semilla y sus parámetros: el resultado es el mismo que lanzándolas
    por separado.

    Con `stop_after` (minutos), pasado ese tiempo no se empiezan ejecuciones nuevas: se
    terminan las que están en marcha y el programa acaba. Las semillas terminadas quedan en
    el fichero parcial, y al relanzar el mismo comando se continúa desde ahí.
    """
    state = {name: Config(algorithm, name, params, patience, max_evaluations, folder) for name, params in configs}
    for cfg in state.values():
        if all(s in cfg.done for s in seeds):
            cfg.finish(seeds)
    jobs = [(name, (algorithm, s, patience, max_evaluations, cfg.params))
            for s in seeds for name, cfg in state.items() if s not in cfg.done]
    t0 = time.perf_counter()
    print(f"Ejecución iniciada ({time.strftime('%H:%M')}): {algorithm}, configuraciones {', '.join(state)}, "
          f"{len(jobs)} ejecuciones pendientes, {workers} procesos", flush=True)
    stopped = False
    queue = iter(jobs)
    try:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futures = {}

            def submit_next() -> None:
                job = next(queue, None)
                if job is not None:
                    futures[ex.submit(run_one, job[1])] = job[0]
                    label = f"{job[0]} " if len(state) > 1 else ""
                    print(f"  [{label}en marcha] semilla {job[1][1]} ({time.strftime('%H:%M')})", flush=True)

            for _ in range(workers):                     # solo tantas ejecuciones en marcha como procesos
                submit_next()
            while futures:
                done, _ = wait(futures, return_when=FIRST_COMPLETED)
                fut = done.pop()
                cfg = state[futures.pop(fut)]
                if stop_after and not stopped and time.perf_counter() - t0 > 60 * stop_after:
                    stopped = True
                    print(f"  --stop-after: no se empiezan más ejecuciones; "
                          f"relanza el mismo comando para continuar", flush=True)
                if not stopped:
                    submit_next()
                row, solution = fut.result()
                cfg.add(row, solution)
                label = f"{cfg.name} " if len(state) > 1 else ""
                print(f"  [{label}{len(cfg.done)}/{len(seeds)}] semilla {row['seed']}: {100 * row['utilization']:.2f} %, "
                      f"{row['evaluations']} evaluaciones, {row['time_s']:.0f} s "
                      f"(transcurrido {time.perf_counter() - t0:.0f} s)", flush=True)
                if all(s in cfg.done for s in seeds):
                    cfg.finish(seeds)
    finally:
        for cfg in state.values():
            cfg.close()
    pending = sum(s not in cfg.done for cfg in state.values() for s in seeds)
    status = f"quedan {pending} ejecuciones; relanza el mismo comando para continuar" if pending else "todas las semillas terminadas"
    print(f"Ejecución finalizada ({time.strftime('%H:%M')}, {(time.perf_counter() - t0) / 3600:.1f} h): {status}", flush=True)


def cmd_run(args):
    run_configs(args.algorithm, [(args.name, parse_params(args.set))], args.seeds, args.patience, args.workers,
                args.max_evaluations, args.folder, args.stop_after)


def cmd_runmany(args):
    configs = [(c[0], parse_params(c[1:])) for c in args.config]
    names = [name.lower() for name, _ in configs]           # Windows no distingue mayúsculas en los ficheros
    if len(set(names)) != len(names):
        sys.exit("Hay configuraciones con el mismo nombre")
    run_configs(args.algorithm, configs, args.seeds, args.patience, args.workers, args.max_evaluations, args.folder,
                args.stop_after)


def load_config(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    return {int(r["seed"]): r for r in rows}


def cmd_summary(args):
    from scipy import stats
    folder = tuning_dir(args.algorithm, args.folder)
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
    (folder / f"{args.algorithm}_{args.folder}_resumen.md").write_text(f"# Ajuste: {args.algorithm}\n\nParada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad {MAX_EVALUATIONS}.\n\n{text}\n", encoding="utf-8")
    print(text)


def add_common(p):
    p.add_argument("--seeds", type=int, nargs="*", default=TUNING_SEEDS)
    p.add_argument("--patience", type=int, default=DEFAULT_PATIENCE,
                   help="evaluaciones seguidas sin mejora para parar (X, 500 por defecto)")
    p.add_argument("--workers", type=int, default=2, help="procesos en paralelo")
    p.add_argument("--max-evaluations", type=int, default=MAX_EVALUATIONS,
                   help=f"tope de evaluaciones ({MAX_EVALUATIONS} por defecto)")
    p.add_argument("--folder", default="ajuste", help="subcarpeta de results/<algoritmo>/ (ajuste por defecto)")
    p.add_argument("--stop-after", type=float, default=None, metavar="MINUTOS",
                   help="no empezar ejecuciones nuevas pasados estos minutos (se continúa al relanzar)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="una configuración")
    r.add_argument("algorithm", choices=ALGORITHMS)
    r.add_argument("name")
    r.add_argument("--set", nargs="*", default=[], metavar="PARAM=VALOR")
    add_common(r)
    m = sub.add_parser("runmany", help="varias configuraciones a la vez, compartiendo los procesos")
    m.add_argument("algorithm", choices=ALGORITHMS)
    m.add_argument("--config", action="append", nargs="+", required=True, metavar="NOMBRE",
                   help="nombre de la configuración seguido de sus parámetros PARAM=VALOR (se repite por configuración)")
    add_common(m)
    s = sub.add_parser("summary", help="tabla comparativa de las configuraciones probadas")
    s.add_argument("algorithm", choices=ALGORITHMS)
    s.add_argument("--ref", default=None)
    s.add_argument("--folder", default="ajuste", help="subcarpeta de results/<algoritmo>/ (ajuste por defecto)")
    args = ap.parse_args()
    {"run": cmd_run, "runmany": cmd_runmany, "summary": cmd_summary}[args.cmd](args)


if __name__ == "__main__":
    main()
