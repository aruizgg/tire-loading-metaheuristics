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
- Cada cambio implica **al menos una rueda cargada**: un cambio solo entre ruedas que se han quedado fuera no altera la carga y gastaría una evaluación en balde.
- No se generan cambios que dejen la lista igual (por ejemplo, intercambiar dos ruedas del mismo tipo y orientación).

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
| **Perturbación** | Desordenar un tramo de la lista. | 10 ruedas | Tramos más cortos y más largos |
| **Aceptación** | Mejor o igual. | — | — |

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

---

## 3. Ajuste de parámetros

Procedimiento común a las tres metaheurísticas:

- **20 semillas de ajuste (100–119)**, distintas de las de la comparación final (0–29), para no adaptar los algoritmos a las ejecuciones con las que se compararán.
- **Mismo criterio de parada que en la comparación final.**
- Cada configuración se compara con la de referencia de forma pareada (mediana de las diferencias y test de Wilcoxon, con corrección de Holm cuando hay varias comparaciones).
- Se anota aquí cada configuración probada, para que el esfuerzo de ajuste sea comparable entre algoritmos.

Los datos se guardan en `results/tuning/<algoritmo>/` y se generan con `python scripts/tune.py run <algoritmo> <nombre> --set parámetro=valor`.
