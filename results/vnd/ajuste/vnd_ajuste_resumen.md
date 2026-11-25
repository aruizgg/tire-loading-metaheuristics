# Ajuste: vnd

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | `{"jump": 2.0, "neighborhoods": "orient,swap,insert,exception", "search": "primera", "variant": "basico"}` | 20 | 72.18 | 0.57 | 72.29 | 70.77 | 73.01 | 543 | 1043 | 931 | 1861 | — | — |
| n2exc | `{"jump": 2.0, "neighborhoods": "orient,exception,swap,insert", "search": "primera", "variant": "basico"}` | 20 | 72.21 | 0.72 | 72.29 | 70.77 | 73.94 | 514 | 1014 | 1055 | 2339 | +0.00 | 0.54 |
| n2ins | `{"jump": 2.0, "neighborhoods": "orient,insert,swap,exception", "search": "primera", "variant": "basico"}` | 20 | 72.25 | 0.67 | 72.31 | 70.77 | 73.89 | 567 | 1067 | 1226 | 2333 | +0.00 | 0.6 |
| rvnd | `{"jump": 2.0, "neighborhoods": "orient,swap,insert,exception", "search": "primera", "variant": "aleatorio"}` | 20 | 70.85 | 1.00 | 70.93 | 68.39 | 72.91 | 376 | 876 | 580 | 1450 | -1.50 | 4.8e-05 |
| union | `{"jump": 2.0, "neighborhoods": "orient,swap,insert,exception", "search": "primera", "variant": "union"}` | 20 | 70.67 | 1.06 | 70.69 | 68.32 | 72.21 | 590 | 1090 | 1070 | 1965 | -1.34 | 5.7e-06 |
