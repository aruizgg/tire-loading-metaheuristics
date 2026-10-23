# Comparación de decodificadores

30 listas por escenario; las mismas listas para todos los decodificadores.

## Escenario: aleatoria

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| T2 · T + segunda pasada (relleno) | 61.78 | 1.79 | 61.59 | 58.73 | 65.21 | 149.2 | 1.34 | 30/30 | 30/30 |
| T2K · T2 eligiendo por número de contactos | 59.34 | 2.60 | 59.41 | 53.59 | 64.06 | 148.6 | 1.47 | 30/30 | 30/30 |
| T2L · T2 eligiendo lo más bajo dentro de la zona ocupada | 59.14 | 1.82 | 59.07 | 55.90 | 62.58 | 149.6 | 1.31 | 30/30 | 30/30 |
| T2A · T2 por capas (abajo, fondo, lateral) | 57.92 | 2.59 | 57.81 | 52.74 | 62.66 | 151.6 | 1.20 | 30/30 | 30/30 |
| T2G · T2 eligiendo el menor crecimiento de la carga | 61.78 | 1.79 | 61.59 | 58.73 | 65.21 | 149.2 | 1.35 | 30/30 | 30/30 |
| T2H · T2 eligiendo el menor hueco alrededor | 58.18 | 2.55 | 58.27 | 53.86 | 63.50 | 147.4 | 1.43 | 30/30 | 30/30 |

**Test de Friedman** (aprovechamiento, datos pareados por lista): χ² = 80.46, p = 6.7e-16.

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| T2 vs T2K | +1.66 | 26/30 | 0.00021 |
| T2 vs T2L | +2.37 | 28/30 | 1.1e-05 |
| T2 vs T2A | +3.09 | 28/30 | 3.9e-07 |
| T2 vs T2G | +0.00 | 0/30 | 1 |
| T2 vs T2H | +3.27 | 28/30 | 6.1e-06 |
| T2K vs T2L | +0.46 | 16/30 | 1 |
| T2K vs T2A | +1.01 | 21/30 | 0.041 |
| T2K vs T2G | -1.66 | 4/30 | 0.00021 |
| T2K vs T2H | +1.59 | 22/30 | 0.11 |
| T2L vs T2A | +1.53 | 21/30 | 0.041 |
| T2L vs T2G | -2.37 | 2/30 | 1.1e-05 |
| T2L vs T2H | +0.92 | 19/30 | 0.22 |
| T2A vs T2G | -3.09 | 2/30 | 3.9e-07 |
| T2A vs T2H | +0.11 | 17/30 | 1 |
| T2G vs T2H | +3.27 | 28/30 | 6.1e-06 |

## Escenario: volumen

| Decodificador | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) | Factibles | Apoyadas |
|---|---|---|---|---|---|---|---|---|---|
| T2 · T + segunda pasada (relleno) | 69.90 | 0.86 | 70.14 | 68.13 | 71.42 | 137.7 | 0.93 | 30/30 | 30/30 |
| T2K · T2 eligiendo por número de contactos | 70.05 | 0.80 | 70.20 | 68.38 | 71.35 | 139.2 | 1.12 | 30/30 | 30/30 |
| T2L · T2 eligiendo lo más bajo dentro de la zona ocupada | 69.90 | 0.69 | 69.92 | 68.61 | 71.29 | 138.1 | 1.69 | 30/30 | 30/30 |
| T2A · T2 por capas (abajo, fondo, lateral) | 69.81 | 0.80 | 69.78 | 67.81 | 71.32 | 137.0 | 1.48 | 30/30 | 30/30 |
| T2G · T2 eligiendo el menor crecimiento de la carga | 69.90 | 0.86 | 70.14 | 68.13 | 71.42 | 137.7 | 0.96 | 30/30 | 30/30 |
| T2H · T2 eligiendo el menor hueco alrededor | 69.44 | 0.68 | 69.40 | 68.35 | 70.67 | 136.1 | 1.49 | 30/30 | 30/30 |

**Test de Friedman** (aprovechamiento, datos pareados por lista): χ² = 18.38, p = 0.0025.

**Wilcoxon por pares** (corrección de Holm):

| Par | Mediana de la diferencia (p.p.) | Gana el primero | p ajustado |
|---|---|---|---|
| T2 vs T2K | -0.16 | 11/30 | 1 |
| T2 vs T2L | +0.17 | 18/30 | 1 |
| T2 vs T2A | +0.02 | 15/30 | 1 |
| T2 vs T2G | +0.00 | 0/30 | 1 |
| T2 vs T2H | +0.41 | 22/30 | 0.19 |
| T2K vs T2L | +0.17 | 21/30 | 0.64 |
| T2K vs T2A | +0.11 | 16/30 | 1 |
| T2K vs T2G | +0.16 | 19/30 | 1 |
| T2K vs T2H | +0.69 | 23/30 | 0.022 |
| T2L vs T2A | +0.02 | 15/30 | 1 |
| T2L vs T2G | -0.17 | 12/30 | 1 |
| T2L vs T2H | +0.58 | 20/30 | 0.061 |
| T2A vs T2G | -0.02 | 15/30 | 1 |
| T2A vs T2H | +0.25 | 22/30 | 0.19 |
| T2G vs T2H | +0.41 | 22/30 | 0.19 |
