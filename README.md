# tire-loading-metaheuristics

3D tire loading optimization for a semi-trailer using Simulated Annealing, Iterated Local Search and Variable Neighborhood Descent.

Given an inventory of 12 tire types (15 units each) and a 13.62 × 2.48 × 2.65 m trailer, decide **which tires to load, in which orientation and where**, so that the empty space is minimized. Tires are modelled as solid cylinders that can lie `flat` or stand `parallel_to_end` / `parallel_to_side`.

## Repository structure

```
data/tires.json            Instance: truck dimensions and tire inventory
docs/modelo.md             Mathematical model (Spanish)
src/tire_loading/
    instance.py            Sets and parameters (tire types, volumes, truck)
    geometry.py            Orientations, containment and exact non-overlap test
    io_json.py             Export/import of solutions in the required JSON format
scripts/make_test_json.py  Test file to check origin and orientations in the viewer
tests/                     Unit tests (pytest)
results/                   Output JSON files and experiment results
```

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
