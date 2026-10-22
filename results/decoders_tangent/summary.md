# Comparación de decodificadores

30 listas por escenario; las mismas listas para todos los decodificadores.

## Escenario: aleatoria

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| B · Puntos extremos + gravedad | 59.43 | 1.82 | 58.99 | 55.84 | 62.62 | 143.2 | 0.26 | 30/30 | 30/30 |
| T · Puntos extremos + tangentes + gravedad | 60.96 | 2.09 | 60.75 | 57.34 | 64.36 | 146.5 | 1.08 | 30/30 | 30/30 |

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| B vs T | -1.52 | 8/30 | 0.0014 |

## Escenario: volumen

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| B · Puntos extremos + gravedad | 67.53 | 0.95 | 67.47 | 65.78 | 69.30 | 115.7 | 0.12 | 30/30 | 30/30 |
| T · Puntos extremos + tangentes + gravedad | 68.81 | 0.88 | 69.03 | 66.73 | 70.39 | 128.3 | 0.56 | 30/30 | 30/30 |

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| B vs T | -1.21 | 1/30 | 3.7e-09 |
