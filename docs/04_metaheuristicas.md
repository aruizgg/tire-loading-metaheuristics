# Metaheurísticas

Las tres metaheurísticas (recocido simulado, ILS y VND) comparten todo salvo la estrategia de búsqueda: la representación, los movimientos, la solución inicial, el decodificador (`02_decodificador.md`), la función objetivo y el criterio de parada, que aplica el marco común (`03_marco_experimental.md`). Así, en la comparación las diferencias se deben solo a cómo busca cada una.

Las tres son metaheurísticas **de trayectoria**: generan una solución inicial y después la modifican paso a paso, decidiendo qué cambios hacer y si se quedan con el resultado.

---

## 1. Diseño común

| | Decisión |
|---|---|
| **Representación** | Lista con las 180 ruedas del inventario (15 de cada tipo), cada una con su tipo y su orientación. El orden es la prioridad con la que el decodificador intenta colocarlas. |
| **Decodificador** | Puntos extremos + tangentes, gravedad, regla del fondo, solo la orientación de la lista y una sola pasada (`02_decodificador.md`). |
| **Soluciones no factibles** | No existen: cualquier lista da una carga factible. |
| **Solución inicial** | Lista aleatoria: orden y orientaciones al azar, a partir de la semilla de la ejecución. |
| **Función objetivo** | Volumen vacío del camión (a minimizar). |
| **Parada** | 500 evaluaciones seguidas sin mejorar la mejor solución, o 5 000 en total. |

### Movimientos

Son los cambios elementales que se pueden hacer a una lista. Las tres metaheurísticas los usan, aunque cada una los combine a su manera.

| Movimiento | Qué hace |
|---|---|
| **Intercambio** | Cambia de sitio dos ruedas de la lista. |
| **Inserción** | Saca una rueda de su posición y la mete en otra. |
| **Cambio de orientación** | Cambia la orientación de una rueda por una de las otras dos. |

- Cada vecino se obtiene eligiendo uno de los tres movimientos **con la misma probabilidad (un tercio)**, aplicado en **cualquier posición** de la lista al azar.
- **Solo se generan cambios que pueden alterar la carga**, porque los demás gastarían una evaluación en balde. Se descartan:
  - los que dejan la lista igual (por ejemplo, intercambiar dos ruedas del mismo tipo y orientación);
  - los que solo afectan a un tramo de ruedas que se han quedado fuera seguidas, sin ninguna cargada en medio, y no meten en él ninguna rueda (tipo y orientación) que no estuviera ya. Todas las ruedas de ese tramo se intentaron colocar con la misma carga y no cupieron, así que vuelven a no caber y la carga final es la misma.
- No basta con exigir que el cambio toque una rueda cargada. Intercambiar dos ruedas que se han quedado fuera con alguna cargada en medio adelanta una de ellas, que puede caber antes, y cambiar la orientación de una rueda que se ha quedado fuera puede hacer que quepa. En listas aleatorias, esa regla descartaría alrededor del 17 % de las inserciones y de los cambios de orientación, que sí pueden alterar la carga.
- Si el cambio sorteado no puede alterar la carga, se vuelven a sortear las posiciones sin cambiar de movimiento, para que cada uno siga teniendo probabilidad un tercio.
- Código: `src/tire_loading/moves.py`. Los tests comprueban, decodificando, que los cambios descartados dan exactamente la misma carga.

**Intensidad de un movimiento.** Por la propiedad del decodificador (`02_decodificador.md`, apartado 4), un cambio en la posición *i* solo recoloca las ruedas posteriores. Los movimientos al principio de la lista reorganizan casi todo el camión y los del final son retoques. Se permite cualquier posición porque la búsqueda debe poder corregir las peores decisiones de una lista aleatoria, que suelen estar al principio, y porque la búsqueda se regula sola: al principio muchos cambios grandes mejoran y se aceptan, y más adelante solo siguen mejorando los retoques.

---

## 2. Iterated Local Search (ILS)

### Idea

El ILS alterna dos fases:

1. **Búsqueda local** (explotación): a partir de una solución, prueba cambios pequeños y acepta los que mejoran, hasta llegar a un óptimo local.
2. **Perturbación** (exploración): aplica un cambio más grande al óptimo local para salir de él, y vuelve a aplicar la búsqueda local.

Un **criterio de aceptación** decide si el nuevo óptimo local sustituye al actual. El proceso se repite hasta que el marco común detiene la ejecución.

```
s = búsqueda_local(solución_inicial)
repetir hasta que se cumpla el criterio de parada:
    s' = búsqueda_local(perturbación(s))
    si s' es mejor o igual que s:  s = s'
```

### Diseño

| Componente | Decisión | Valor base | Para el ajuste |
|---|---|---|---|
| **Búsqueda local** | Primera mejora: se prueba un vecino al azar y, si mejora, se acepta y se sigue desde él. Termina tras *K* vecinos seguidos sin mejora. | *K* = 50 | 25, 100 |
| **Perturbación** | Desordenar un tramo de la lista. | 10 ruedas | Tramos más cortos y más largos; inicio del tramo por niveles (ronda 4) |
| **Aceptación** | Mejor o igual. | — | Aceptar también peores con probabilidad exp(−Δ/*T*) (ronda 3); aceptar siempre (ronda 5) |

**Búsqueda local.** Se usa primera mejora y no mejor mejora porque, con 180 ruedas, cada solución tiene miles de vecinos: evaluarlos todos en cada paso agotaría el presupuesto en muy pocos pasos.

**Valor de *K*.** Está ligado a la parada común: tras la última mejora, el ILS solo tiene unas 500 evaluaciones antes de pararse, así que caben unas 500 / *K* perturbaciones. Con *K* = 100 apenas cabrían 5 y el ILS casi no actuaría como tal; con *K* = 50 caben unas 10. Se probarán 25 y 100 en el ajuste.

**Perturbación: desordenar un tramo.** Se elige al azar el inicio del tramo entre las ruedas cargadas y se barajan las ruedas del tramo; las orientaciones no se tocan. Se busca **un cambio importante que conserve lo máximo posible de lo aprendido**. El conocimiento de una lista está en tres sitios: el principio de la lista hasta el primer cambio (esa parte de la carga se reproduce exactamente), el orden relativo de las ruedas (las prioridades ajustadas por la búsqueda) y las orientaciones. Desordenar un tramo:

- **garantiza un cambio importante**: el tramo queda reordenado y todo lo que viene detrás se recoloca;
- **conserva** el principio exacto de la carga, el orden relativo de todas las ruedas fuera del tramo y todas las orientaciones.

```
antes:    [ r1 … r40 ][ r41 … r50 ][ r51 … r180 ]
después:  [ r1 … r40 ][ barajado  ][ r51 … r180 ]
           carga idéntica  cambio      mismo orden y orientaciones;
                          importante   se reconstruye con las mismas prioridades
```

Se descartaron otras dos perturbaciones habituales:

- **Varios cambios al azar a la vez:** cada intercambio o inserción puede llevar una rueda del final al principio, y el cambio más adelantado suele caer cerca del principio; rompe el orden relativo en varios puntos.
- **Doble puente** (A-B-C-D → A-C-B-D): es la perturbación clásica del problema del viajante, donde importa qué elemento va junto a cuál y el doble puente solo cambia tres uniones. Aquí importa la posición: equivale a reconstruir el camión desde el primer corte, con una intensidad que depende solo de dónde caiga ese corte.

**Aceptación: mejor o igual.** Es el criterio estándar del ILS. Aceptar los empates permite moverse entre soluciones distintas con el mismo aprovechamiento, que son frecuentes porque muchos cambios no alteran qué ruedas entran.

### Implementación

Código en `src/tire_loading/ils.py`, con dos parámetros: `max_fails` (*K*) y `segment` (ruedas del tramo de la perturbación). Detalles que fija la implementación:

- **Tramo al final de la lista.** Si la rueda elegida para empezar el tramo está entre las últimas, el tramo se desplaza para que termine en la última rueda y tenga siempre la longitud fijada. La última rueda de la lista suele estar cargada, y un tramo recortado a una o dos ruedas apenas cambiaría nada.
- **Perturbaciones inútiles.** Si el barajado no puede alterar la carga (mismo criterio que los movimientos, por ejemplo si solo reordena ruedas iguales), se repite.
- **Empates.** En la búsqueda local, un vecino igual de bueno no se acepta y cuenta como fallo; los empates solo se aceptan entre óptimos locales.
- **Registro.** En `stats` de cada ejecución se guardan las búsquedas locales, las perturbaciones, los óptimos aceptados por mejora (`aceptadas_mejor`) o por empate (`aceptadas_igual`) y los rechazados, las mejoras de la búsqueda local por tipo de movimiento y las evaluaciones gastadas en la solución inicial, en las perturbaciones y en la búsqueda local.

### Análisis por componentes

Medido con la configuración de referencia (*K* = 50, tramo de 10) sobre sus 20 ejecuciones de ajuste, más un experimento que repite la solución inicial y la primera búsqueda local de las mismas semillas y otro que evalúa vecinos de seis soluciones finales.

| Componente | Resultado |
|---|---|
| **Inicialización** | Lista aleatoria: 60,96 % de media (57,45–65,12). La correlación entre el aprovechamiento inicial y el final es 0,65: el resultado depende mucho del punto de partida. Ordenando la misma lista con las ruedas grandes primero se parte de un 68,54 % y se llega a un 70,73 % tras la primera búsqueda local, por encima del final del ILS desde la lista aleatoria en 19 de las 20 semillas. |
| **Búsqueda local** | La primera búsqueda local aporta el 59 % de la mejora total (+3,61 puntos) con el 7 % de las evaluaciones. En total, el 98,9 % de las evaluaciones son de búsqueda local; cada una gasta 91 de media, de las que al menos el 53 % son los 50 fallos finales, y el 3,8 % de los intentos mejora. Las mejoras se reparten entre los tres movimientos (orientación 39 %, intercambio 34 %, inserción 28 %). Las soluciones finales son mínimos locales en la práctica: solo mejora el 0,2 % de 1 500 vecinos al azar, y por 0,04–0,28 puntos. |
| **Perturbación** | 18,9 por ejecución, de unas 89 evaluaciones cada una (con su búsqueda local): el 38 % mejora la solución actual, el 34 % empata y el 28 % empeora. Aporta el 41 % de la mejora total (+2,53 puntos) con el 93 % de las evaluaciones. Lo que se pierde con un cambio depende sobre todo de dónde empieza en la lista: 3,4 puntos de media si empieza en las 45 primeras posiciones (fondo del camión) y 0,4 en las 45 últimas. |
| **Aceptación** | El 34 % de las decisiones son empates (otra colocación de las mismas ruedas). Aceptar óptimos peores (ronda 3) apenas tiene efecto: solo hay unas 4 ocasiones por ejecución en que el nuevo óptimo es peor. |

Conclusión: el ILS explora poco. Cada rueda acaba de media a 7,6 posiciones de donde estaba en la lista inicial (19,1 entre dos listas aleatorias independientes), y el ILS no llega por sí mismo a la zona de las listas con las ruedas grandes delante, aunque es mucho mejor.

---

## 3. Ajuste de parámetros

Procedimiento común a las tres metaheurísticas:

- **20 semillas de ajuste (100–119)**, distintas de las de la comparación final (0–29), para no adaptar los algoritmos a las ejecuciones con las que se compararán.
- **Mismo criterio de parada que en la comparación final.**
- Cada configuración se compara con la de referencia de forma pareada (mediana de las diferencias y test de Wilcoxon, con corrección de Holm cuando hay varias comparaciones).
- Se anota aquí cada configuración probada, para que el esfuerzo de ajuste sea comparable entre algoritmos.

Los datos se guardan en `results/<algoritmo>/ajuste/` (ver `herramientas.md`) y se generan con `python scripts/tune.py run <algoritmo> <nombre> --set parámetro=valor`.

### ILS

Criterio de elección: una variante solo sustituye a la configuración de referencia si es significativamente mejor (Wilcoxon pareado, α = 0,05, con corrección de Holm por el número de variantes de la ronda).

**Ronda 1: *K*** (tramo de 10 ruedas, semillas 100–119).

| Configuración | *K* | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Perturbaciones (media) | Δ mediana vs base (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 50 | 67,09 | 1,24 | 67,01 | 1,16 | 64,80 | 69,17 | 1 800 | 18,9 | — | — | — |
| k25 | 25 | 67,15 | 1,40 | 67,15 | 1,68 | 64,00 | 69,76 | 1 609 | 36,0 | +0,13 | 0,70 | 0,70 |
| k100 | 100 | 66,80 | 1,16 | 66,75 | 1,44 | 64,22 | 68,71 | 1 408 | 5,8 | −0,47 | 0,19 | 0,38 |

Ninguna variante es significativamente distinta de la referencia, así que se mantiene *K* = 50, que además es la más regular. *K* = 25 hace el doble de perturbaciones, pero muchas más acaban rechazadas o en empate, y no mejora el resultado. Con *K* = 100 caben muy pocas perturbaciones antes de la parada (unas 6 por ejecución) y queda por debajo en 13 de las 20 semillas, aunque la diferencia no es significativa.

**Ronda 2: largo del tramo** (*K* = 50, semillas 100–119).

| Configuración | Tramo | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Perturbaciones (media) | Aceptadas mejor / igual / rechazadas (media) | Δ mediana vs base (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tramo5 | 5 | 66,60 | 1,23 | 66,72 | 1,30 | 64,00 | 68,89 | 1 509 | 18,4 | 5,0 / 9,1 / 3,3 | +0,06 | 0,47 | 1,00 |
| base | 10 | 67,09 | 1,24 | 67,01 | 1,16 | 64,80 | 69,17 | 1 800 | 18,9 | 6,8 / 6,1 / 5,0 | — | — | — |
| tramo20 | 20 | 67,14 | 1,25 | 67,02 | 1,33 | 64,00 | 69,19 | 1 679 | 15,4 | 5,8 / 1,8 / 6,8 | +0,07 | 0,78 | 1,00 |
| tramo30 | 30 | 67,06 | 1,13 | 67,33 | 1,09 | 64,00 | 68,73 | 1 654 | 13,9 | 5,5 / 0,6 / 6,8 | +0,17 | 0,76 | 1,00 |

Ninguna variante es significativamente distinta de la referencia, así que se mantiene el tramo de 10. El largo del tramo cambia cómo termina cada perturbación, pero no el resultado: con 5 ruedas la búsqueda local suele volver a una solución equivalente (la mitad de las perturbaciones acaban en empate), y con 20 o 30 casi nunca hay empate y aumentan los rechazos.

**Ronda 3: aceptación de óptimos peores** (*K* = 50, tramo de 10, semillas 100–119). Tras las rondas 1 y 2 se vio que el resultado depende mucho de la solución inicial y que la lista final se parece bastante a la inicial (desplazamiento medio de 7,6 posiciones por rueda frente a 19,1 entre dos listas aleatorias): el ILS explora poco. Se probó a aceptar también óptimos locales peores con probabilidad exp(−Δ/*T*), con Δ los puntos de aprovechamiento que se pierden (criterio de Metropolis con temperatura constante, parámetro `temperature`).

| Configuración | *T* | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Aceptadas mejor / igual / peor / rechazadas (media) | Desplazamiento inicial → final | Correlación inicial–final | Δ mediana vs base (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 0 | 67,09 | 1,24 | 67,01 | 1,16 | 64,80 | 69,17 | 1 800 | 6,8 / 6,1 / 0 / 5,0 | 7,6 | 0,65 | — | — | — |
| temp0.3 | 0,3 | 67,10 | 1,54 | 66,93 | 2,28 | 64,02 | 69,52 | 1 790 | 7,0 / 5,3 / 1,4 / 4,2 | 7,9 | 0,45 | +0,09 | 0,38 | 0,66 |
| temp1 | 1 | 66,86 | 1,34 | 66,93 | 1,91 | 64,88 | 69,35 | 1 567 | 6,7 / 4,7 / 2,2 / 2,0 | 7,7 | 0,48 | −0,03 | 0,33 | 0,66 |

(Desplazamiento: posiciones medias que se mueve cada rueda entre la lista inicial y la mejor final. Correlación inicial–final: entre el aprovechamiento de la solución inicial y el final, por semilla.)

Ninguna temperatura es significativamente distinta de la referencia, y la exploración apenas cambia: la lista final se aleja de la inicial lo mismo y la correlación con la solución inicial baja algo (de 0,65 a 0,45–0,48), una diferencia que con 20 semillas no es significativa. El motivo es que el criterio de aceptación solo actúa al final de cada búsqueda local, unas 17–19 veces por ejecución, y solo unas 4 de esas veces el nuevo óptimo es peor (de media, 0,8 puntos peor): aun aceptándolos todos, son muy pocos pasos hacia atrás para cambiar de zona. Aceptar peores con más frecuencia (en cada vecino) convertiría el ILS en un recocido simulado.

**Ronda 4: perturbación por niveles** (*K* = 50, tramo de 10, semillas 100–119). Es un cambio de diseño de la perturbación, no de sus parámetros. Un experimento sobre las soluciones finales de seis ejecuciones de la referencia mostró que lo que se pierde con un cambio depende sobre todo de en qué parte de la lista empieza (de media, 3,4 puntos si empieza en las 45 primeras posiciones y 0,4 en las 45 últimas), así que la intensidad de la perturbación la decidía el azar al elegir el inicio del tramo. En esta variante (`perturbation`), la lista se divide en 6 zonas de 30 posiciones y el tramo empieza en una rueda cargada de la zona del nivel actual. Nivel 1: zona de la puerta (final de la lista, perturbación suave); nivel 6: fondo del camión (principio de la lista, perturbación fuerte). La búsqueda local sigue actuando sobre toda la lista.

- **creciente:** se empieza en el nivel 1, se sube un nivel cada vez que la perturbación seguida de la búsqueda local no mejora la solución actual y se vuelve al 1 al mejorar (como la agitación del VNS).
- **decreciente:** al revés: se empieza en el nivel 6, se baja un nivel cada vez que no mejora y se vuelve al 6 al mejorar.

| Configuración | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Desplazamiento inicial → final | Correlación inicial–final | Mejores / peores semillas | Δ mediana vs base (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 67,09 | 1,24 | 67,01 | 1,16 | 64,80 | 69,17 | 1 800 | 7,6 | 0,65 | — | — | — | — |
| creciente | 66,74 | 1,18 | 66,71 | 1,36 | 65,12 | 69,93 | 1 419 | 6,5 | 0,52 | 9 / 11 | −0,11 | 0,26 | 0,52 |
| decreciente | 67,29 | 1,17 | 67,03 | 1,54 | 65,42 | 69,79 | 2 069 | 8,1 | 0,34 | 10 / 10 | +0,12 | 0,43 | 0,52 |

Porcentaje de perturbaciones que mejoran la solución actual, por nivel:

| Nivel | 1 (puerta) | 2 | 3 | 4 | 5 | 6 (fondo) |
|---|---|---|---|---|---|---|
| creciente | 47 % (de 137) | 31 % (68) | 24 % (45) | 18 % (34) | 11 % (28) | 17 % (23) |
| decreciente | 18 % (17) | 37 % (30) | 23 % (43) | 31 % (65) | 31 % (96) | 33 % (147) |

Ninguna variante es significativamente distinta de la referencia. La decreciente tiene la mejor media y el mejor peor caso de todas las configuraciones probadas, gasta más evaluaciones y es la que más se aleja de la solución inicial (la correlación entre el aprovechamiento inicial y el final baja de 0,65 a 0,34, aunque con 20 semillas esa diferencia no es concluyente); la creciente es la más intensificadora y para antes. La tabla por niveles muestra que la eficacia de un nivel depende sobre todo de cuándo se usa: el primer nivel de cada vuelta, justo después de una mejora, es el que más mejora en las dos variantes, sea suave o fuerte; las perturbaciones fuertes seguidas de la búsqueda local no son inútiles (un tercio mejora en la decreciente), pero alargan la búsqueda local y consumen más evaluaciones.

**Ronda 5: aceptar siempre (random walk)** (*K* = 50, tramo de 10, semillas 100–119). El extremo más explorador de la aceptación (`acceptance="siempre"`): el nuevo óptimo local sustituye siempre al actual, aunque sea peor; la mejor solución encontrada se sigue guardando aparte. Objetivo: comprobar si el límite de la exploración está en la aceptación.

| Configuración | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Óptimos peores aceptados (por ejecución) | Desplazamiento inicial → final | Correlación inicial–final | Mejores / peores / iguales | Δ mediana vs base (p.p.) | p (Wilcoxon) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 67,09 | 1,24 | 67,01 | 1,16 | 64,80 | 69,17 | 1 800 | 0 | 7,6 | 0,65 | — | — | — |
| rw | 66,80 | 0,93 | 66,74 | 1,09 | 65,34 | 68,47 | 1 394 | 2,8 | 7,8 | 0,37 | 4 / 13 / 3 | −0,33 | 0,079 |

Aceptando siempre, la solución actual se separa poco de la mejor: de media está 0,29 puntos por debajo, y lo más lejos que llega en una ejecución es 1,18 puntos de media (2,57 como máximo). La lista final se aleja de la inicial lo mismo que con la referencia. El resultado queda algo por debajo (no significativo, p = 0,079) y las ejecuciones son más cortas: al alejarse de la mejor solución tarda más en superarla y la parada por estancamiento la corta antes. Con las rondas 3 y 5, la aceptación queda descartada como límite de la exploración: el ILS apenas tiene ocasiones de aceptar óptimos peores (unas 19 decisiones por ejecución) y, aunque los acepte todos, no se aleja.

**Configuración final del ILS: *K* = 50, tramo de 10 ruedas, inicio del tramo aleatorio y aceptación «mejor o igual»** (`max_fails=50`, `segment=10`, `perturbation="aleatoria"`, `acceptance="mejor_o_igual"`, `temperature=0`, los valores por defecto de `ils`): ninguna variante es significativamente mejor. Esfuerzo: 6 configuraciones de parámetros (rondas 1 y 2, 120 ejecuciones) y 5 variantes de diseño (rondas 3 a 5, 100 ejecuciones).

**Observación sobre la parada.** Con la semilla 105, todas las configuraciones llegan al 64,00 % en la evaluación 45 y se quedan ahí. La de referencia encontró una mejora mínima en la evaluación 504, a 41 evaluaciones de la parada, y terminó en el 67,72 %; *K* = 100 salió en la evaluación 200 y llegó al 66,59 %; las otras cuatro pararon en la evaluación 545 con el 64,00 %. La parada por estancamiento (500 evaluaciones sin mejora) puede cortar ejecuciones atascadas en una meseta que aún podrían mejorar, y es una fuente de la variabilidad entre semillas.
