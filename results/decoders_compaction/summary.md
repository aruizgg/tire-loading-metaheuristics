# Comparación de decodificadores

30 listas por escenario; las mismas listas para todos los decodificadores.

## Escenario: aleatoria

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| T · Puntos extremos + tangentes + gravedad | 60.96 | 2.09 | 60.75 | 57.34 | 64.36 | 146.5 | 1.03 | 30/30 | 30/30 |
| TC · Puntos extremos + tangentes + compactación | 60.92 | 2.00 | 61.14 | 56.94 | 65.18 | 147.9 | 1.51 | 30/30 | 30/30 |

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| T vs TC | +0.28 | 16/30 | 0.77 |

## Escenario: volumen

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| T · Puntos extremos + tangentes + gravedad | 68.81 | 0.88 | 69.03 | 66.73 | 70.39 | 128.3 | 0.55 | 30/30 | 30/30 |
| TC · Puntos extremos + tangentes + compactación | 68.20 | 1.45 | 68.52 | 64.78 | 70.96 | 131.0 | 1.01 | 30/30 | 30/30 |

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| T vs TC | +0.25 | 19/30 | 0.034 |
