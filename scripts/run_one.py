"""Ejecuta un algoritmo una vez (una semilla) y guarda el resultado en results/<algoritmo>/pruebas/.

Sirve para pruebas sueltas, por ejemplo para ver cómo se comporta una configuración antes
del ajuste. Guarda dos ficheros, con un nombre que indica el algoritmo, sus parámetros,
el criterio de parada (X) y la semilla:

  results/ils/pruebas/ils_K50_tramo10_X500_semilla100.json        registro completo de la ejecución
  results/ils/pruebas/ils_K50_tramo10_X500_semilla100_visor.json  la mejor carga, para abrirla en el visor

Uso:
  python scripts/run_one.py ils --seed 100
  python scripts/run_one.py ils --seed 100 --set max_fails=25 segment=20
  python scripts/run_one.py ils --seed 100 --patience 50        # parada más corta, para probar
  python scripts/run_one.py vnd --seed 100 --set variant=aleatorio

Los algoritmos disponibles son los registrados en ALGORITHMS de scripts/tune.py.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tune import ALGORITHMS, MAX_EVALUATIONS, full_params, parse_value  # noqa: E402  (mismo registro que el ajuste)

from tire_loading.framework import DEFAULT_PATIENCE, run_algorithm  # noqa: E402
from tire_loading.instance import load_instance  # noqa: E402
from tire_loading.io_json import save_solution  # noqa: E402

PARAM_LABELS = {"max_fails": "K", "segment": "tramo", "temperature": "T", "perturbation": "pert", "levels": "niveles", "acceptance": "acept", "init": "inicio", "p_exception": "pexc", "jump": "salto", "w_swap": "pinter", "w_insert": "pins", "w_orient": "pgiro", "neighborhoods": "entornos", "variant": "variante", "search": "busqueda"}   # abreviaturas de los parámetros en los nombres


def run_label(algorithm: str, params: dict, patience: int, seed: int) -> str:
    """Nombre de la ejecución, p. ej. ils_K50_tramo10_X500_semilla100."""
    parts = [algorithm]
    parts += [f"{PARAM_LABELS.get(k, k)}{v}" for k, v in sorted(params.items())]
    parts += [f"X{patience}", f"semilla{seed}"]
    return "_".join(str(p).replace(" ", "") for p in parts)


def with_progress(algorithm, every: int):
    """Envuelve un algoritmo para mostrar cómo va cada `every` evaluaciones (no cambia el resultado)."""
    def wrapped(ev, rng, **params):
        evaluate = ev.evaluate

        def evaluate_and_report(seq):
            res = evaluate(seq)
            if every and ev.evaluations % every == 0:
                print(f"  evaluación {ev.evaluations}: mejor {100 * ev.best.utilization:.2f} % "
                      f"(encontrada en la {ev.last_improvement}), {ev.elapsed:.0f} s", flush=True)
            return res

        ev.evaluate = evaluate_and_report
        algorithm(ev, rng, **params)
    return wrapped


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("algorithm", choices=ALGORITHMS)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--set", nargs="*", default=[], metavar="PARAM=VALOR", help="parámetros del algoritmo")
    ap.add_argument("--patience", type=int, default=DEFAULT_PATIENCE,
                    help="X: evaluaciones seguidas sin mejora para parar (500 por defecto)")
    ap.add_argument("--folder", default="pruebas", help="subcarpeta de results/<algoritmo>/ (pruebas por defecto)")
    ap.add_argument("--progress", type=int, default=100, help="mostrar el progreso cada N evaluaciones (0: nunca)")
    args = ap.parse_args()

    params = {k: parse_value(v) for k, v in (kv.split("=", 1) for kv in args.set)}
    params = full_params(args.algorithm, params)            # con los valores por defecto, para el registro
    label = run_label(args.algorithm, params, args.patience, args.seed)
    out = ROOT / "results" / args.algorithm / args.folder
    out.mkdir(parents=True, exist_ok=True)
    print(f"{label}: en marcha", flush=True)

    algorithm = with_progress(ALGORITHMS[args.algorithm], args.progress)
    rec = run_algorithm(args.algorithm, algorithm, load_instance(), args.seed,
                        args.patience, MAX_EVALUATIONS, **params)
    rec.save(out / f"{label}.json")
    save_solution(out / f"{label}_visor.json", label, rec.best_placements)

    loaded = ", ".join(f"{k}: {v}" for k, v in rec.counts.items() if v)
    print(f"\nAprovechamiento {100 * rec.utilization:.2f} %, espacio vacío {rec.objective:.3f} m³, "
          f"{rec.n_loaded} ruedas ({loaded}), factible: {rec.feasible}")
    print(f"Evaluaciones {rec.evaluations} (mejor en la {rec.last_improvement}), parada: {rec.stop_reason}, "
          f"tiempo {rec.time_s:.0f} s (mejor a los {rec.time_to_best_s:.0f} s)")
    print(f"Contadores: {json.dumps(rec.stats, sort_keys=True)}")
    print(f"Guardado en {(out / label).relative_to(ROOT)}.json y _visor.json")


if __name__ == "__main__":
    main()
