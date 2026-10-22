# Ajuste: ils

Presupuesto: 500 evaluaciones.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Tiempo medio (s) | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| acepta_mejor | `{"accept_ties": false, "max_fails": 20, "strength": 5, "w_insert": 0.5, "w_reorient": 0.25, "w_swap": 0.25}` | 10 | 70.01 | 0.67 | 70.24 | 68.72 | 70.76 | 290 | 70 | — | — |
| base | `{"accept_ties": true, "max_fails": 20, "strength": 5, "w_insert": 0.5, "w_reorient": 0.25, "w_swap": 0.25}` | 10 | 70.01 | 0.67 | 70.24 | 68.72 | 70.76 | 290 | 66 | — | — |
| fails10 | `{"accept_ties": true, "max_fails": 10, "strength": 5, "w_insert": 0.5, "w_reorient": 0.25, "w_swap": 0.25}` | 10 | 69.71 | 0.53 | 69.65 | 68.64 | 70.41 | 355 | 65 | -0.31 | 0.13 |
| fails40 | `{"accept_ties": true, "max_fails": 40, "strength": 5, "w_insert": 0.5, "w_reorient": 0.25, "w_swap": 0.25}` | 10 | 70.36 | 0.65 | 70.45 | 69.10 | 71.37 | 389 | 68 | +0.43 | 0.13 |
| insert_alto | `{"accept_ties": true, "max_fails": 20, "strength": 5, "w_insert": 0.8, "w_reorient": 0.1, "w_swap": 0.1}` | 10 | 70.02 | 0.69 | 70.11 | 68.91 | 70.88 | 318 | 70 | +0.13 | 0.62 |
| insert_bajo | `{"accept_ties": true, "max_fails": 20, "strength": 5, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 10 | 70.39 | 0.41 | 70.58 | 69.59 | 70.79 | 298 | 62 | +0.35 | 0.084 |
| k10 | `{"accept_ties": true, "max_fails": 20, "strength": 10, "w_insert": 0.5, "w_reorient": 0.25, "w_swap": 0.25}` | 10 | 69.56 | 0.65 | 69.73 | 68.38 | 70.43 | 239 | 69 | -0.37 | 0.014 |
| k2 | `{"accept_ties": true, "max_fails": 20, "strength": 2, "w_insert": 0.5, "w_reorient": 0.25, "w_swap": 0.25}` | 10 | 70.17 | 0.73 | 70.34 | 69.19 | 71.40 | 405 | 72 | +0.09 | 0.49 |
| k20 | `{"accept_ties": true, "max_fails": 20, "strength": 20, "w_insert": 0.5, "w_reorient": 0.25, "w_swap": 0.25}` | 10 | 69.75 | 0.60 | 69.65 | 69.03 | 70.86 | 310 | 66 | -0.08 | 0.32 |
