# Ajuste: ils

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| K10_segmento_k120 | `{"max_fails": 10, "perturbation": "segment", "strength": 120}` | 20 | 67.30 | 1.42 | 67.31 | 64.24 | 69.82 | 354 | 854 | 86 | 206 | +4.43 | 1.9e-06 |
| K10_segmento_k30 | `{"max_fails": 10, "perturbation": "segment", "strength": 30}` | 20 | 62.88 | 1.83 | 62.82 | 59.61 | 66.83 | 376 | 876 | 75 | 163 | +0.00 | 0.75 |
| K10_segmento_k60 | `{"max_fails": 10, "perturbation": "segment", "strength": 60}` | 20 | 63.96 | 1.37 | 63.94 | 62.11 | 67.17 | 446 | 946 | 93 | 198 | +1.07 | 0.0061 |
| K10_segmento_k90 | `{"max_fails": 10, "perturbation": "segment", "strength": 90}` | 20 | 64.55 | 1.49 | 64.85 | 60.96 | 67.24 | 274 | 774 | 64 | 175 | +1.76 | 0.0011 |
| anterior_listas_B_base | `{"max_fails": 100, "strength": 5, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 20 | 65.89 | 1.17 | 65.64 | 63.93 | 68.30 | 700 | 1200 | 138 | 237 | +2.92 | 1.9e-05 |
| base | `{"max_fails": 100, "strength": 5}` | 20 | 62.84 | 1.98 | 62.96 | 59.94 | 66.62 | 383 | 883 | 76 | 148 | — | — |
| busqueda_K10 | `{"max_fails": 10, "perturbation": "zone", "strength": 5}` | 20 | 63.24 | 2.45 | 63.01 | 58.82 | 67.53 | 544 | 1044 | 104 | 175 | +0.00 | 0.042 |
| busqueda_K25 | `{"max_fails": 25, "perturbation": "zone", "strength": 5}` | 20 | 62.89 | 2.41 | 63.01 | 58.09 | 67.19 | 510 | 1010 | 104 | 180 | +0.00 | 0.33 |
| busqueda_K50 | `{"max_fails": 50, "perturbation": "zone", "strength": 5}` | 20 | 62.81 | 2.08 | 62.90 | 59.21 | 66.83 | 434 | 934 | 90 | 170 | +0.00 | 1 |
| segmento_k15 | `{"max_fails": 100, "perturbation": "segment", "strength": 15}` | 20 | 62.67 | 1.76 | 62.96 | 59.94 | 66.29 | 306 | 806 | 58 | 134 | +0.00 | 0.086 |
| segmento_k30 | `{"max_fails": 100, "perturbation": "segment", "strength": 30}` | 20 | 62.68 | 1.89 | 62.87 | 59.21 | 66.33 | 280 | 780 | 56 | 129 | -0.06 | 0.06 |
| segmento_k5 | `{"max_fails": 100, "perturbation": "segment", "strength": 5}` | 20 | 62.67 | 1.79 | 62.96 | 59.94 | 66.29 | 242 | 742 | 45 | 120 | +0.00 | 0.041 |
| segmento_k60 | `{"max_fails": 100, "perturbation": "segment", "strength": 60}` | 20 | 62.80 | 2.01 | 62.87 | 59.21 | 66.29 | 247 | 747 | 47 | 122 | -0.14 | 0.38 |
