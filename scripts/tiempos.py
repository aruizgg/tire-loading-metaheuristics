"""Comparación final de tiempos: ILS, VND y RS con las semillas 0-29 en un mismo ordenador.

Las 90 ejecuciones comparten un único grupo de procesos y se reparten intercaladas
(ILS, VND y RS de la semilla 0, después los de la 1...), para que los tres algoritmos
corran con la misma carga del ordenador. Cada semilla terminada se guarda al momento en
results/<algoritmo>/tiempos/<algoritmo>_final.partial.jsonl; si se corta, al relanzar
el mismo comando se continúa por donde se quedó.

    python scripts/tiempos.py --workers 6
"""
import argparse, sys, time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tune import Config, run_one, MAX_EVALUATIONS  # noqa: E402
from tire_loading.framework import DEFAULT_PATIENCE  # noqa: E402

PARAMS = {   # configuraciones finales, las mismas que en results/<algoritmo>/comparacion*
    "ils": {"jump": 2.0, "max_fails": 25, "p_exception": 0.1, "segment": 10, "w_insert": 1.0, "w_orient": 2.5, "w_swap": 1.0},
    "vnd": {"jump": 2.0, "neighborhoods": "orient,swap,insert,exception", "search": "primera", "variant": "basico"},
    "rs": {"L": 50, "T0": 0.05, "T_min": 0.0001, "alpha": 0.9253, "init": "mayor_a_menor"},
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--seeds", type=int, nargs="*", default=list(range(30)))
    a = p.parse_args()
    state = {algo: Config(algo, "final", params, DEFAULT_PATIENCE, MAX_EVALUATIONS, "tiempos") for algo, params in PARAMS.items()}
    for cfg in state.values():
        if all(s in cfg.done for s in a.seeds):
            cfg.finish(a.seeds)
    jobs = [(algo, (algo, s, DEFAULT_PATIENCE, MAX_EVALUATIONS, cfg.params))
            for s in a.seeds for algo, cfg in state.items() if s not in cfg.done]
    t0 = time.perf_counter()
    print(f"Inicio {time.strftime('%d/%m %H:%M')}: {len(jobs)} ejecuciones pendientes, {a.workers} procesos", flush=True)
    queue = iter(jobs)
    try:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            futures = {}

            def submit_next():
                job = next(queue, None)
                if job is not None:
                    futures[ex.submit(run_one, job[1])] = job[0]
                    print(f"  [en marcha] {job[0]} semilla {job[1][1]} ({time.strftime('%H:%M')})", flush=True)

            for _ in range(a.workers):
                submit_next()
            while futures:
                done, _ = wait(futures, return_when=FIRST_COMPLETED)
                fut = done.pop()
                cfg = state[futures.pop(fut)]
                submit_next()
                row, solution = fut.result()
                cfg.add(row, solution)
                print(f"  [{cfg.algorithm} {len(cfg.done)}/{len(a.seeds)}] semilla {row['seed']}: {100 * row['utilization']:.2f} %, "
                      f"{row['evaluations']} evaluaciones, {row['time_s']:.0f} s ({time.strftime('%H:%M')})", flush=True)
                if all(s in cfg.done for s in a.seeds):
                    cfg.finish(a.seeds)
    finally:
        for cfg in state.values():
            cfg.close()
    pending = sum(s not in cfg.done for cfg in state.values() for s in a.seeds)
    print(f"Fin {time.strftime('%d/%m %H:%M')} ({(time.perf_counter() - t0) / 3600:.1f} h): "
          + (f"quedan {pending}; relanza el mismo comando" if pending else "todas terminadas"), flush=True)


if __name__ == "__main__":
    main()
