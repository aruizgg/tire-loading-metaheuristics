# Comparación de decodificadores

30 listas por escenario; las mismas listas para todos los decodificadores.

## Escenario: aleatoria

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| T · Puntos extremos + tangentes + gravedad | 60.96 | 2.09 | 60.75 | 57.34 | 64.36 | 146.5 | 1.04 | 30/30 | 30/30 |
| T2 · T + segunda pasada (relleno) | 61.78 | 1.79 | 61.59 | 58.73 | 65.21 | 149.2 | 1.64 | 30/30 | 30/30 |

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| T vs T2 | -0.64 | 0/30 | 6.8e-06 |

## Escenario: volumen

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| T · Puntos extremos + tangentes + gravedad | 68.81 | 0.88 | 69.03 | 66.73 | 70.39 | 128.3 | 0.57 | 30/30 | 30/30 |
| T2 · T + segunda pasada (relleno) | 69.90 | 0.86 | 70.14 | 68.13 | 71.42 | 137.7 | 1.15 | 30/30 | 30/30 |

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| T vs T2 | -0.98 | 0/30 | 1.8e-06 |
