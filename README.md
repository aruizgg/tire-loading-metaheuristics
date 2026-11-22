# tire-loading-metaheuristics

3D tire loading optimization for a semi-trailer using Simulated Annealing, Iterated Local Search and Variable Neighborhood Descent.

Given an inventory of 12 tire types (15 units each) and a 13.62 × 2.48 × 2.65 m trailer, decide **which tires to load, in which orientation and where**, so that the empty space is minimized. Tires are modelled as solid cylinders that can lie `flat` or stand `parallel_to_end` / `parallel_to_side`.

## Repository structure

```
data/tires.json                 Instance: truck dimensions and tire inventory
docs/01_modelo.md               Mathematical model (Spanish)
docs/02_decodificador.md        Decoder design (Spanish)
docs/03_marco_experimental.md   Common experimental framework and fair comparison (Spanish)
docs/04_metaheuristicas.md      Common design of the metaheuristics, ILS and VND design (Spanish)
docs/herramientas.md            How to use the scripts and modules (Spanish)
src/tire_loading/
    instance.py                 Sets and parameters (tire types, volumes, truck)
    geometry.py                 Orientations, containment and exact non-overlap test
    io_json.py                  Export/import of solutions in the required JSON format
    decoder.py                  Decoder: tire sequence -> feasible load (extreme points + tangents); common initial solution
    moves.py                    Common moves (swap, insertion, orientation change) and random neighbours
    framework.py                Common framework: evaluation budget, best solution, run records
    random_search.py            Random search baseline (minimal example of the framework)
    ils_zonas.py                Iterated Local Search by size zones (the ILS; `ils` in tune.py)
    ils.py                      ILS without zones (discarded) and shared helpers
    vnd.py                      Variable Neighborhood Descent (B-VND, P-VND, C-VND, U-VND and RVND variants)
scripts/make_test_json.py       Test file to check origin and orientations in the viewer
scripts/random_solution.py      Random feasible solutions to validate the geometry in the viewer
scripts/run_one.py              Single run of an algorithm (results/<algorithm>/pruebas/)
scripts/tune.py                 Parameter tuning runs (tuning seeds 100-119, stagnation stopping)
tests/                          Unit tests (pytest)
results/<algorithm>/            Results per algorithm: pruebas/ (single runs), ajuste/ (tuning), comparacion/ (final runs)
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

## Status

- [x] Mathematical model
- [ ] Simulated Annealing
- [ ] Iterated Local Search
- [ ] Variable Neighborhood Descent
- [ ] Experiments (≥ 30 runs per algorithm) and statistical analysis
- [ ] Best-solution JSON files and report
