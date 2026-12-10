# Recocido simulado (RS): resultados

Configuración final: T0 = 0,05 · α = 0,97 · L = 200 · criterio de parada común (500 evaluaciones sin mejora, tope 5 000).

## Calibración (semillas 100–105)

| Configuración | Media | Mediana | Desv. |
|---|---|---|---|
| T02_a97_L200 | 71,05 % | 71,13 % | 0,56 |
| T005_a97_L200 (elegida) | 72,02 % | 72,16 % | 0,73 |
| T02_a99_L500 | 70,93 % | 70,92 % | 0,50 |

## Finales (semillas 0–29)

Media 72,29 % · mediana 72,31 % · desviación 0,54 · mínimo 70,99 % · máximo 73,27 %.

## Comparación con ILS y VND (30 semillas cada uno)

| Algoritmo | Media | Mediana | Desv. |
|---|---|---|---|
| ILS | 72,84 % | 72,84 % | 0,48 |
| VND | 72,47 % | 72,43 % | 0,74 |
| RS | 72,29 % | 72,31 % | 0,54 |

- Kruskal-Wallis: H = 14,17, p = 0,0008.
- RS vs ILS: p ajustado (Holm) < 0,001.
- RS vs VND: p ajustado = 0,31 (sin diferencia significativa).
- ILS vs VND: p ajustado = 0,03.
