# Ajuste: ils

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| anterior_listas_B_base | `{"max_fails": 100, "strength": 5, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 20 | 65.89 | 1.17 | 65.64 | 63.93 | 68.30 | 700 | 1200 | 138 | 237 | +2.92 | 1.9e-05 |
| base | `{"max_fails": 100, "strength": 5}` | 20 | 62.84 | 1.98 | 62.96 | 59.94 | 66.62 | 383 | 883 | 76 | 148 | — | — |
| segmento_k15 | `{"max_fails": 100, "perturbation": "segment", "strength": 15}` | 20 | 62.67 | 1.76 | 62.96 | 59.94 | 66.29 | 306 | 806 | 58 | 134 | +0.00 | 0.086 |
| segmento_k30 | `{"max_fails": 100, "perturbation": "segment", "strength": 30}` | 20 | 62.68 | 1.89 | 62.87 | 59.21 | 66.33 | 280 | 780 | 56 | 129 | -0.06 | 0.06 |
| segmento_k5 | `{"max_fails": 100, "perturbation": "segment", "strength": 5}` | 20 | 62.67 | 1.79 | 62.96 | 59.94 | 66.29 | 242 | 742 | 45 | 120 | +0.00 | 0.041 |
| segmento_k60 | `{"max_fails": 100, "perturbation": "segment", "strength": 60}` | 20 | 62.80 | 2.01 | 62.87 | 59.21 | 66.29 | 247 | 747 | 47 | 122 | -0.14 | 0.38 |
