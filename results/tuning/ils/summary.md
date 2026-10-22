# Ajuste: ils

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | `{"max_fails": 100, "strength": 5, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 20 | 65.89 | 1.17 | 65.64 | 63.93 | 68.30 | 700 | 1200 | 138 | 237 | — | — |
| k10 | `{"max_fails": 100, "strength": 10, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 20 | 65.78 | 0.80 | 65.80 | 64.40 | 67.33 | 624 | 1124 | 116 | 208 | -0.13 | 0.35 |
| k2 | `{"max_fails": 100, "strength": 2, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 20 | 66.12 | 1.18 | 66.03 | 64.12 | 68.08 | 1079 | 1579 | 202 | 294 | +0.30 | 0.2 |
| k20 | `{"max_fails": 100, "strength": 20, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 20 | 65.72 | 1.04 | 65.81 | 64.32 | 67.84 | 724 | 1224 | 129 | 218 | -0.26 | 0.38 |
| k2_fails50 | `{"max_fails": 50, "strength": 2, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 20 | 65.97 | 1.20 | 65.94 | 63.76 | 68.40 | 884 | 1384 | 155 | 244 | +0.07 | 0.84 |
