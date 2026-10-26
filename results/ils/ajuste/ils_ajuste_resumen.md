# Ajuste: ils

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) | Δ mediana vs giro50 (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | `{"jump": 2.0, "max_fails": 50, "p_exception": 0.1, "segment": 10}` | 20 | 72.40 | 0.67 | 72.35 | 71.32 | 73.54 | 963 | 1463 | 856 | 1282 | -0.26 | 0.09 |
| exc0 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0, "segment": 10, "w_insert": 1.0, "w_orient": 1.0, "w_swap": 1.0}` | 20 | 72.71 | 0.56 | 72.77 | 71.67 | 73.92 | 1378 | 1878 | 926 | 1290 | -0.21 | 0.22 |
| exc20 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0.2, "segment": 10, "w_insert": 1.0, "w_orient": 1.0, "w_swap": 1.0}` | 20 | 72.30 | 0.66 | 72.42 | 70.92 | 73.75 | 924 | 1424 | 654 | 1029 | -0.51 | 0.011 |
| giro50 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0.1, "segment": 10, "w_insert": 1.0, "w_orient": 2.5, "w_swap": 1.0}` | 20 | 72.82 | 0.49 | 72.82 | 71.33 | 73.77 | 1592 | 2092 | 1217 | 1623 | — | — |
| giro50_exc0 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0, "segment": 10, "w_insert": 1.0, "w_orient": 2, "w_swap": 1.0}` | 20 | 72.67 | 0.53 | 72.66 | 71.60 | 73.45 | 1265 | 1765 | 1628 | 2313 | -0.16 | 0.33 |
| giro70 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0.1, "segment": 10, "w_insert": 1.0, "w_orient": 7, "w_swap": 1.0}` | 20 | 72.91 | 0.55 | 72.96 | 72.04 | 73.90 | 1027 | 1527 | 1392 | 2113 | +0.11 | 0.57 |
| k100 | `{"jump": 2.0, "max_fails": 100, "p_exception": 0.1, "segment": 10}` | 20 | 72.21 | 0.44 | 72.12 | 71.48 | 73.10 | 1003 | 1503 | 1196 | 1849 | -0.76 | 0.001 |
| k25 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0.1, "segment": 10}` | 20 | 72.58 | 0.58 | 72.43 | 71.83 | 73.99 | 1313 | 1813 | 1505 | 2084 | -0.29 | 0.076 |
| tramo20 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0.1, "segment": 20, "w_insert": 1.0, "w_orient": 2.5, "w_swap": 1.0}` | 20 | 72.61 | 0.46 | 72.56 | 71.68 | 73.76 | 1043 | 1543 | 1260 | 1874 | -0.27 | 0.048 |
| tramo5 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0.1, "segment": 5, "w_insert": 1.0, "w_orient": 2.5, "w_swap": 1.0}` | 20 | 72.67 | 0.45 | 72.78 | 71.49 | 73.21 | 1282 | 1782 | 1588 | 2252 | -0.03 | 0.35 |
