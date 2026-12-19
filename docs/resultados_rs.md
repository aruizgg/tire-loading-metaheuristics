# Recocido simulado (RS): resultados

Configuración final: T0 = 0,05 · α = 0,9253 · L = 50 · T_min = 0,0001 · solución inicial de mayor a menor · criterio de parada común (500 evaluaciones sin mejora, tope 5 000).

## Calibración (semillas 100–105)

| Configuración | T0 | α | L | Media | Mediana |
|---|---|---|---|---|---|
| T02_a97_L200 | 0,20 | 0,97 | 200 | 71,05 % | 71,13 % |
| T005_a97_L200 | 0,05 | 0,97 | 200 | 72,02 % | 72,16 % |
| T005_a925_L50 (elegida) | 0,05 | 0,9253 | 50 | 72,27 % | 72,41 % |
| T005_a856_L25 | 0,05 | 0,8561 | 25 | 72,16 % | 72,11 % |
| T02_a99_L500 | 0,20 | 0,99 | 500 | 70,93 % | 70,92 % |

Se elige la configuración con mayor mediana.

## Finales (semillas 0–29)

Ejecución en el mismo ordenador que el ILS y el VND (`python scripts/tiempos.py --workers 6`; `results/rs/tiempos/rs_final.csv`).

Media 72,09 % · mediana 72,13 % · desviación 0,66 · mínimo 70,95 % · máximo 73,43 % (semilla 10, 141 ruedas) · 1 727 evaluaciones de media (mejor solución en la 1 227) · 31,1 minutos por ejecución (21,9 hasta la mejor).

- Temperatura final: mediana 0,0039 (percentiles 25 y 75: 0,0021 y 0,0078); la búsqueda se detiene entre los niveles 14 y 70, antes de llegar a T_min.
- Empeoramientos aceptados: 6,1 de media por ejecución (entre 1 y 13).

Las ejecuciones anteriores con la misma configuración (`results/rs/comparacion_v2/`, en otro ordenador) dan 72,11 % de media y 72,15 % de mediana. Coinciden en 10 de las 30 semillas: el RS es sensible a diferencias de redondeo entre ordenadores, porque decidir si se sortea la aceptación de un vecino depende de diferencias de volumen muy pequeñas. Para la comparación se usan las del mismo ordenador.

## Comparación con ILS y VND (30 semillas cada uno, mismo ordenador)

| Algoritmo | Media | Mediana | Desv. | Mejor | Tiempo por ejecución |
|---|---|---|---|---|---|
| ILS | 72,84 % | 72,84 % | 0,48 | 74,03 % | 28,2 min |
| VND | 72,47 % | 72,43 % | 0,74 | 74,19 % | 19,8 min |
| RS | 72,09 % | 72,13 % | 0,66 | 73,43 % | 31,1 min |

Los tres algoritmos usan las mismas semillas, así que los resultados van emparejados por semilla: se usa la prueba de Friedman y, por pares, Wilcoxon de rangos con signo con corrección de Holm.

- Friedman: χ² = 16,07, p = 0,0003.
- RS vs ILS: mediana de las diferencias −0,95 p.p., p ajustado (Holm) = 0,00006.
- RS vs VND: mediana de las diferencias −0,39 p.p., p ajustado = 0,021.
- ILS vs VND: mediana de las diferencias +0,30 p.p., p ajustado = 0,023.

El RS queda por detrás del ILS y del VND, y las dos diferencias son significativas.
