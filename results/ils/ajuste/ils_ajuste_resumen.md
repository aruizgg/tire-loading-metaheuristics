# Ajuste: ils

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | `{"max_fails": 50, "segment": 10}` | 20 | 67.09 | 1.24 | 67.01 | 64.80 | 69.17 | 1300 | 1800 | 1823 | 2468 | — | — |
| k100 | `{"max_fails": 100, "segment": 10}` | 20 | 66.80 | 1.16 | 66.75 | 64.22 | 68.71 | 908 | 1408 | 1142 | 1763 | -0.47 | 0.19 |
| k25 | `{"max_fails": 25, "segment": 10}` | 20 | 67.15 | 1.40 | 67.15 | 64.00 | 69.76 | 1109 | 1609 | 1482 | 2106 | +0.13 | 0.7 |
