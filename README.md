# tire-loading-metaheuristics

3D tire loading optimization for a semi-trailer using Iterated Local Search (ILS), Variable Neighborhood Descent (VND) and Simulated Annealing (recocido simulado, RS).

Given an inventory of 12 tire types (15 units each) and a 13.62 × 2.48 × 2.65 m trailer, decide **which tires to load, in which orientation and where**, so that the empty space is minimized. Tires are modelled as solid cylinders that can lie `flat`, `parallel_to_end` or `parallel_to_side`.

## Results (30 final runs per algorithm, seeds 0–29)

| Algorithm | Mean utilization | Median | Std. dev. | Best run |
|---|---|---|---|---|
| ILS (`ils_zonas`) | 72.84 % | 72.84 % | 0.48 | 74.03 % |
| VND (basic variant) | 72.47 % | 72.43 % | 0.74 | 74.19 % |
| RS (`recocido`) | 72.09 % | 72.13 % | 0.66 | 73.43 % |

Friedman: χ² = 16.07, p = 0.0003. Paired Wilcoxon with Holm correction: ILS vs RS p = 0.00006; ILS vs VND p = 0.023; VND vs RS p = 0.021. Details in `docs/resultados_rs.md` and in the report in `docs/`.

## Repository structure

```
data/tires.json                 Instance: truck dimensions and tire inventory
docs/01_modelo.md               Mathematical model (Spanish)
docs/02_decodificador.md        Decoder design (Spanish)
docs/03_marco_experimental.md   Common experimental framework and fair comparison (Spanish)
docs/04_metaheuristicas.md      Common design of the metaheuristics, ILS and VND design (Spanish)
docs/herramientas.md            How to use the scripts and modules (Spanish)
docs/resultados_rs.md           RS calibration, final runs and statistical comparison
docs/memoria_rs.md              RS status notes
docs/                           Final report (memoria) of the group work
presentacion/                   Presentation slides (PDF and PPTX)
notebooks/rs_resultados.ipynb   RS calibration, 30 final runs, statistics and plots
src/tire_loading/
    instance.py                 Sets and parameters (tire types, volumes, truck)
    geometry.py                 Orientations, containment and exact non-overlap test
    io_json.py                  Export/import of solutions in the required JSON format
    decoder.py                  Decoder: tire sequence -> feasible load (extreme points + tangents); common initial solution
    moves.py                    Common moves (swap, insertion, orientation change) and random neighbours
    framework.py                Common framework: evaluation budget, best solution, run records
    random_search.py            Random search baseline (minimal example of the framework)
    ils_zonas.py                Iterated Local Search by size zones (`ils` in tune.py)
    ils.py                      ILS without zones (discarded) and shared helpers
    vnd.py                      Variable Neighborhood Descent (B-VND, P-VND, C-VND, U-VND and RVND variants)
    recocido.py                 Simulated annealing (RS), geometric cooling, `rs` in tune.py
scripts/make_test_json.py       Test file to check origin and orientations in the viewer
scripts/random_solution.py      Random feasible solutions to validate the geometry in the viewer
scripts/run_one.py              Single run of an algorithm (results/<algorithm>/pruebas/)
scripts/tune.py                 Parameter tuning runs (tuning seeds 100-119, stagnation stopping); algorithms: random, ils, vnd, rs
tests/                          Unit tests (pytest)
results/<algorithm>/            Results per algorithm: pruebas/ (single runs), ajuste/ (tuning), comparacion/ (final runs)
results/rs/ajuste_rs/           RS calibration (seeds 100-105), one JSON per seed
results/rs/tiempos/             RS final runs (seeds 0-29) on the same computer as ILS and VND: rs_final.csv and best-solution JSON for the viewer
results/visor/                  Geometry checks for the viewer
```

See **[docs/herramientas.md](docs/herramientas.md)** for usage examples of every script and module.

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python -m pytest
python scripts/make_test_json.py
```

## Running the experiments

- ILS and VND: `python scripts/tune.py runmany ils ...` and `python scripts/tune.py runmany vnd ...` (see `docs/herramientas.md`). Final runs use seeds 0–29 with the `comparacion` folder.
- RS: open `notebooks/rs_resultados.ipynb` and run all cells. Each seed is saved when it finishes, so an interrupted run resumes where it stopped. Set `CONFIG_FINAL` to override the automatic choice (highest median in calibration).
- Single RS run: `python scripts/run_one.py rs --seed 100 --patience 100 --progress 100`.

## Status

- [x] Mathematical model
- [x] Decoder and common experimental framework
- [x] Iterated Local Search (ILS)
- [x] Variable Neighborhood Descent (VND)
- [x] Simulated Annealing / recocido simulado (RS)
- [x] Experiments (30 final runs per algorithm) and statistical analysis
- [x] Best-solution JSON files and report
- [ ] Visual check of the best solutions in the course viewer
- [x] RS: factibility check and convergence curve from `results/rs/tiempos/rs_final.csv`
