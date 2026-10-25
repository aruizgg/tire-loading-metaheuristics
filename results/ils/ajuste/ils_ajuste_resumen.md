# Ajuste: ils

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | `{"jump": 2.0, "max_fails": 50, "p_exception": 0.1, "segment": 10}` | 20 | 72.40 | 0.67 | 72.35 | 71.32 | 73.54 | 963 | 1463 | 856 | 1282 | — | — |
| k100 | `{"jump": 2.0, "max_fails": 100, "p_exception": 0.1, "segment": 10}` | 20 | 72.21 | 0.44 | 72.12 | 71.48 | 73.10 | 1003 | 1503 | 1196 | 1849 | -0.04 | 0.36 |
| k25 | `{"jump": 2.0, "max_fails": 25, "p_exception": 0.1, "segment": 10}` | 20 | 72.58 | 0.58 | 72.43 | 71.83 | 73.99 | 1313 | 1813 | 1505 | 2084 | +0.10 | 0.39 |
