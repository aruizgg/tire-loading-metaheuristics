# Ajuste: ils

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | `{"max_fails": 50, "segment": 10}` | 20 | 67.09 | 1.24 | 67.01 | 64.80 | 69.17 | 1300 | 1800 | 1823 | 2468 | — | — |
| creciente | `{"levels": 6, "max_fails": 50, "perturbation": "creciente", "segment": 10, "temperature": 0.0}` | 20 | 66.74 | 1.18 | 66.71 | 65.12 | 69.93 | 919 | 1419 | 1246 | 1931 | -0.11 | 0.26 |
| decreciente | `{"levels": 6, "max_fails": 50, "perturbation": "decreciente", "segment": 10, "temperature": 0.0}` | 20 | 67.29 | 1.17 | 67.03 | 65.42 | 69.79 | 1570 | 2069 | 2058 | 2730 | +0.12 | 0.43 |
| k100 | `{"max_fails": 100, "segment": 10}` | 20 | 66.80 | 1.16 | 66.75 | 64.22 | 68.71 | 908 | 1408 | 1142 | 1763 | -0.47 | 0.19 |
| k25 | `{"max_fails": 25, "segment": 10}` | 20 | 67.15 | 1.40 | 67.15 | 64.00 | 69.76 | 1109 | 1609 | 1482 | 2106 | +0.13 | 0.7 |
| rw | `{"acceptance": "siempre", "levels": 6, "max_fails": 50, "perturbation": "aleatoria", "segment": 10, "temperature": 0.0}` | 20 | 66.80 | 0.93 | 66.74 | 65.34 | 68.47 | 894 | 1394 | 1228 | 1846 | -0.33 | 0.079 |
| temp0.3 | `{"max_fails": 50, "segment": 10, "temperature": 0.3}` | 20 | 67.10 | 1.54 | 66.93 | 64.02 | 69.52 | 1290 | 1790 | 1788 | 2446 | +0.09 | 0.38 |
| temp1 | `{"max_fails": 50, "segment": 10, "temperature": 1}` | 20 | 66.86 | 1.34 | 66.93 | 64.88 | 69.35 | 1067 | 1567 | 1480 | 2154 | -0.03 | 0.33 |
| tramo20 | `{"max_fails": 50, "segment": 20}` | 20 | 67.14 | 1.25 | 67.02 | 64.00 | 69.19 | 1179 | 1679 | 1762 | 2501 | +0.07 | 0.78 |
| tramo30 | `{"max_fails": 50, "segment": 30}` | 20 | 67.06 | 1.13 | 67.33 | 64.00 | 68.73 | 1154 | 1654 | 1723 | 2513 | +0.17 | 0.76 |
| tramo5 | `{"max_fails": 50, "segment": 5}` | 20 | 66.60 | 1.23 | 66.72 | 64.00 | 68.89 | 1009 | 1509 | 1527 | 2298 | +0.06 | 0.47 |
