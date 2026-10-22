# Ajuste: ils

Parada: X evaluaciones seguidas sin mejora (columna patience del CSV); tope de seguridad 5000.

| Configuración | Parámetros | Semillas | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Eval. hasta la mejor (media) | Evaluaciones totales (media) | Tiempo hasta la mejor (media, s) | Tiempo total (media, s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| anterior_listas_B_base | `{"max_fails": 100, "strength": 5, "w_insert": 0.2, "w_reorient": 0.4, "w_swap": 0.4}` | 20 | 65.89 | 1.17 | 65.64 | 63.93 | 68.30 | 700 | 1200 | 138 | 237 |
| base | `{"max_fails": 100, "strength": 5}` | 20 | 62.84 | 1.98 | 62.96 | 59.94 | 66.62 | 383 | 883 | 76 | 148 |
