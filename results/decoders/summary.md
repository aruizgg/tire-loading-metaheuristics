# Comparación de decodificadores

30 listas por escenario; las mismas listas para los tres decodificadores.

## Escenario: aleatoria

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| A · Rejilla | 58.55 | 1.28 | 58.55 | 55.12 | 60.45 | 142.7 | 5.75 | 30/30 | 30/30 |
| B · Puntos extremos + gravedad | 59.43 | 1.82 | 58.99 | 55.84 | 62.62 | 143.2 | 0.75 | 30/30 | 30/30 |
| C · Puntos extremos + compactación | 59.13 | 2.00 | 59.20 | 54.65 | 63.15 | 143.8 | 1.13 | 30/30 | 30/30 |

**Test de Friedman** (aprovechamiento, datos pareados por lista): χ² = 3.27, p = 0.2.

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| A vs B | -1.18 | 12/30 | 0.12 |
| A vs C | -1.08 | 10/30 | 0.28 |
| B vs C | +0.02 | 15/30 | 0.6 |

## Escenario: volumen

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| A · Rejilla | 64.46 | 0.74 | 64.56 | 62.61 | 66.07 | 118.7 | 5.18 | 30/30 | 30/30 |
| B · Puntos extremos + gravedad | 67.53 | 0.95 | 67.47 | 65.78 | 69.30 | 115.7 | 0.28 | 30/30 | 30/30 |
| C · Puntos extremos + compactación | 67.10 | 1.37 | 67.49 | 64.56 | 69.16 | 120.9 | 0.57 | 30/30 | 30/30 |

**Test de Friedman** (aprovechamiento, datos pareados por lista): χ² = 42.47, p = 6e-10.

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| A vs B | -2.99 | 0/30 | 5.6e-09 |
| A vs C | -2.97 | 1/30 | 7.1e-08 |
| B vs C | +0.29 | 17/30 | 0.18 |
