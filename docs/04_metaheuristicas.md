# Metaheurísticas

Las tres metaheurísticas comparten la representación de las soluciones y el decodificador (ver `02_decodificador.md`), y se ejecutan dentro del marco común (ver `03_marco_experimental.md`). Una solución es una **lista con las 180 unidades del inventario**, cada una con su orientación; el decodificador B la convierte en una carga factible y decide qué ruedas caben. Por eso **no existen soluciones no factibles**: cualquier lista da una carga válida.

---

## Iterated Local Search (ILS)

Código: `src/tire_loading/ils.py`.

### Idea

El ILS alterna dos fases:

1. **Búsqueda local** (explotación): a partir de una solución, prueba pequeños cambios y acepta los que mejoran, hasta llegar a un óptimo local.
2. **Perturbación** (exploración): aplica un cambio más grande al óptimo local para salir de él, y vuelve a aplicar la búsqueda local.

Un **criterio de aceptación** decide si el nuevo óptimo local sustituye al actual. El proceso se repite hasta que el marco común detiene la ejecución.

```
s = búsqueda_local(solución_inicial)
repetir hasta que se cumpla el criterio de parada:
    s' = búsqueda_local(perturbación(s))
    si s' es mejor o igual que s:  s = s'
```

### Componentes

**Solución inicial.** Las 180 unidades en orden aleatorio y con orientaciones aleatorias, según la semilla. Así el resultado depende solo de la búsqueda y no de una heurística de construcción.

**Búsqueda local: primera mejora con vecinos aleatorios.** Recorrer todos los vecinos es inviable: solo los intercambios de dos ruedas son unos 16 000, y cada evaluación cuesta del orden de 0,1 s. Por eso se prueban **vecinos elegidos al azar** y se acepta **el primero que mejora estrictamente**. La búsqueda local termina cuando se han probado *K* vecinos seguidos sin mejora (óptimo local aproximado).

**Movimientos (vecindarios).** Cada vecino se genera con uno de estos movimientos, elegido al azar según unos pesos:

| Movimiento | Qué hace | Qué decisión modifica |
|---|---|---|
| Adelantar una descartada | Coge una rueda que no cupo y la mueve a una posición anterior de la lista | **Selección**: da a una rueda descartada la oportunidad de entrar antes de que se ocupe el hueco |
| Reorientar | Cambia la orientación de una rueda | **Orientación** |
| Intercambiar | Intercambia dos ruedas distintas de la lista | **Orden de colocación** y, con él, las posiciones |

Para saber qué ruedas se descartaron se recorre la lista junto con la carga resultante (`placed_flags` en `decoder.py`).

**Perturbación.** Se aplican *k* intercambios o cambios de orientación aleatorios a la vez, sin evaluar entre medias. *k* es la fuerza de la perturbación.

**Criterio de aceptación: mejor o igual.** El nuevo óptimo local sustituye al actual si su espacio vacío es menor o igual. No se aceptan empeoramientos: en el ILS la exploración la aporta la perturbación. Esto lo diferencia del recocido simulado, que explora aceptando empeoramientos con cierta probabilidad.

**Exploración y explotación.**
- Explotación: la búsqueda local de primera mejora.
- Exploración: la perturbación, la solución inicial aleatoria y la elección aleatoria de vecinos.

**Soluciones no factibles.** No se generan: el decodificador solo produce cargas factibles.

**Criterio de parada.** El común: 500 evaluaciones seguidas sin mejorar la mejor solución, con tope de 5 000 (ver `03_marco_experimental.md`).

**Parámetros (configuración inicial).**

| Parámetro | Significado | Valor inicial |
|---|---|---|
| `max_fails` (*K*) | Vecinos seguidos sin mejora para terminar la búsqueda local | 100 |
| `strength` (*k*) | Cambios aleatorios de la perturbación | 5 |
| `w_insert`, `w_reorient`, `w_swap` | Probabilidad relativa de cada movimiento | 0,2 / 0,4 / 0,4 |

Con *K* = 100, cada ciclo de perturbación y búsqueda local gasta al menos 100 evaluaciones, de modo que, antes de que se cumpla el criterio de parada (500 evaluaciones sin mejora global), el ILS dispone de varios intentos de perturbación. En cada ejecución se registran las perturbaciones realizadas y las aceptadas (`stats`).

### Ajuste de parámetros

Procedimiento común a las tres metaheurísticas:

- **20 semillas de ajuste (100–119)**, distintas de las de la comparación final (0–29), para no adaptar los algoritmos a las ejecuciones con las que se compararán.
- **Mismo criterio de parada que en la comparación final.**
- Cada configuración se compara con la de referencia de forma pareada (mediana de las diferencias y test de Wilcoxon, con corrección de Holm cuando hay varias comparaciones).
- Se anota aquí cada configuración probada, para que el esfuerzo de ajuste sea comparable entre algoritmos.

Los datos están en `results/tuning/ils/` y se generan con `python scripts/tune.py run ils <nombre> --set parámetro=valor`.

| Configuración | Cambio | Aprov. medio (%) | Desv. típ. | Mín | Máx | Evaluaciones (media) | Conclusión |
|---|---|---|---|---|---|---|---|
| `base` | Configuración inicial | 65,89 | 1,17 | 63,93 | 68,30 | 1 200 | Las 20 ejecuciones paran por estancamiento (ninguna llega al tope); la última mejora llega de media en la evaluación 700. El ILS hace de media 3,7 perturbaciones por ejecución (entre 2 y 7) y acepta 1,4. Parte de una solución inicial aleatoria con ~59,5 % de aprovechamiento. |

**Barrido de la fuerza de la perturbación (*k*).** Se cambia solo *k* respecto a `base` (*k* = 5). Comparación pareada con `base` en las 20 semillas (mediana de las diferencias, Wilcoxon y corrección de Holm para las 3 comparaciones):

| Configuración | *k* | Aprov. medio (%) | Desv. típ. | Mín | Máx | Evaluaciones (media) | Perturbaciones (media) | Mejora a `base` en | Δ mediana (p.p.) | p | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `k2` | 2 | 66,12 | 1,18 | 64,12 | 68,08 | 1 579 | 5,1 | 12 / 20 | +0,30 | 0,20 | 0,61 |
| `base` | 5 | 65,89 | 1,17 | 63,93 | 68,30 | 1 200 | 3,7 | — | — | — | — |
| `k10` | 10 | 65,78 | 0,80 | 64,40 | 67,33 | 1 124 | 3,2 | 6 / 20 | −0,13 | 0,35 | 0,70 |
| `k20` | 20 | 65,72 | 1,04 | 64,32 | 67,84 | 1 224 | 3,5 | 7 / 20 | −0,26 | 0,38 | 0,70 |

**Conclusión:** hay una tendencia suave a favor de perturbaciones más débiles: con *k* = 2 el ILS sigue encontrando mejoras durante más tiempo (más evaluaciones y más perturbaciones antes de estancarse) y obtiene el mejor aprovechamiento medio, mientras que *k* = 10 y *k* = 20 quedan ligeramente por debajo de *k* = 5. Ninguna diferencia es estadísticamente significativa. Se adopta **_k_ = 2** como nuevo punto de partida. No se prueba *k* = 1: con un único cambio, la búsqueda local tiende a volver al mismo óptimo, de modo que la perturbación dejaría de cumplir su función de sacar a la búsqueda del óptimo local.
