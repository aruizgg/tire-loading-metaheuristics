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

### Versión 1: movimientos sobre la lista (decodificador B)

La primera versión trabajaba sobre la lista de ruedas, que el decodificador B convertía en una carga desde cero en cada evaluación.

- **Solución inicial:** las 180 unidades en orden y orientación aleatorios.
- **Búsqueda local:** primera mejora con vecinos aleatorios, hasta *K* = 100 vecinos seguidos sin mejora. Movimientos: adelantar una rueda descartada (peso 0,2), reorientar una rueda (0,4) e intercambiar dos ruedas de la lista (0,4).
- **Perturbación:** *k* = 5 intercambios o reorientaciones aleatorios a la vez.
- **Aceptación:** mejor o igual.

**Resultado** (20 semillas de ajuste): **65,89 %** de aprovechamiento medio (desv. típ. 1,17), partiendo de cargas iniciales de ~59,5 %; la búsqueda mejora 6,4 puntos. Datos en `results/tuning/ils/anterior_listas_B_base.csv`.

**Problema detectado: poca localidad.** Como el decodificador coloca las ruedas en orden, un cambio en la lista recoloca todas las que vienen detrás: un intercambio de dos ruedas reorganiza de media el 38 % del camión, y la perturbación hace cambios de tamaño parecido (`02_decodificador.md`, apartado 7). La búsqueda local y la perturbación apenas se distinguen.

### Versión 2: sacar y rellenar (decodificador T2)

Para dar localidad a los movimientos, la solución pasa a ser la carga con las posiciones fijadas, y la metaheurística decide **qué ruedas sacar**; el decodificador rellena el hueco con las que están fuera (`02_decodificador.md`, apartados 7 a 10).

- **Solución inicial:** lista aleatoria, construida con T2 (tangencias y segunda pasada de relleno).
- **Búsqueda local:** sacar una rueda cargada al azar y rellenar (`remove_one`); se acepta el primer vecino que mejora estrictamente; termina tras *K* = 100 vecinos seguidos sin mejora.
- **Perturbación:** vaciar una zona de *k* = 5 ruedas vecinas y rellenar (`remove_zone`), aceptándola aunque empeore.
- **Aceptación:** mejor o igual.
- **Soluciones no factibles:** no se generan.
- **Parada:** la común (500 evaluaciones seguidas sin mejora, tope de 5 000).

**Resultado** (las mismas 20 semillas): **62,84 %** (desv. típ. 1,98, mín 59,94, máx 66,62), significativamente **peor** que la versión 1 (mediana de las diferencias −2,9 puntos, mejor solo en 2 de 20 semillas, Wilcoxon p = 2·10⁻⁵). La carga inicial es mejor (61,66 % frente a ~59,5 %), pero la búsqueda solo la mejora **1,2 puntos**: cada movimiento cambia muy poco (~1 % del camión al sacar una rueda) y la estructura general de la carga (dónde y cómo van las ruedas grandes), que fija la lista aleatoria inicial, apenas se puede modificar. Cada ejecución hace de media 883 evaluaciones, 5,7 perturbaciones (2,6 aceptadas) y tarda unos 2,5 minutos. Datos en `results/tuning/ils/base.csv`.

**Perturbación por segmentos.** En lugar de una zona de ruedas vecinas en el espacio, se saca un **segmento** de *k* ruedas consecutivas de la lista de cargadas (elemento de inicio al azar y longitud *k*) y se rellena (`remove_segment`, opción `perturbation="segment"`). Así se puede tocar cualquier tramo de la carga, incluido el fondo del camión, sin alterar el resto. Con *k* = 5 (`segmento_k5`): **62,67 %** (desv. típ. 1,79), igual que la zona en 14 de 20 semillas y mejor en ninguna (Wilcoxon p = 0,04). En 14 de 20 semillas la mejor solución ya se tiene al terminar la primera búsqueda local: con 5 ruedas la perturbación no saca a la búsqueda del óptimo local. Hipótesis siguiente: probar segmentos más largos.

**Segmentos más largos.** Con las mismas 20 semillas:

| Configuración | Aprov. medio (%) | Desv. típ. | Semillas mejor / peor que `base` | Wilcoxon p | Perturbaciones por ejecución |
|---|---|---|---|---|---|
| `base` (zona de 5) | 62,84 | 1,98 | — | — | 5,7 |
| `segmento_k5` | 62,67 | 1,79 | 0 / 6 | 0,04 | 4,6 |
| `segmento_k15` | 62,67 | 1,76 | 1 / 6 | 0,09 | 4,8 |
| `segmento_k30` | 62,68 | 1,89 | 2 / 10 | 0,06 | 4,3 |
| `segmento_k60` | 62,80 | 2,01 | 4 / 10 | 0,38 | 4,3 |

El tamaño del segmento no cambia el resultado: con segmentos más largos hay más semillas que mejoran y también más que empeoran, pero la media no se mueve. Lo que sí se ve es que **cada ejecución solo hace 4–5 perturbaciones**: la búsqueda local gasta al menos *K* = 100 evaluaciones antes de terminar y la parada común corta a las 500 sin mejora, así que tras la última mejora apenas caben 4 o 5 intentos de salto. Hipótesis siguiente: bajar *K* para que quepan más perturbaciones en el mismo presupuesto.

**Búsqueda local más corta (*K*).** Con la perturbación de `base` (zona de 5) y las mismas 20 semillas:

| Configuración | Aprov. medio (%) | Desv. típ. | Máx | Semillas mejor / peor que `base` | Wilcoxon p | Perturbaciones por ejecución |
|---|---|---|---|---|---|---|
| `base` (*K* = 100) | 62,84 | 1,98 | 66,62 | — | — | 5,7 |
| `busqueda_K50` | 62,81 | 2,08 | 66,83 | 5 / 4 | 1 | 13 |
| `busqueda_K25` | 62,89 | 2,41 | 67,19 | 7 / 3 | 0,33 | 32 |
| `busqueda_K10` | 63,24 | 2,45 | 67,53 | 9 / 2 | 0,04 | 86 |

La hipótesis se confirma en parte: con *K* = 10 caben 86 perturbaciones por ejecución y el resultado mejora, pero poco (+0,4 puntos de media; p = 0,04 sin corregir, que deja de ser significativo al aplicar Holm sobre todas las configuraciones probadas). Muchos saltos pequeños siguen sin cambiar la estructura general de la carga. Hipótesis siguiente: combinar *K* = 10 con segmentos largos, ahora que hay muchas más perturbaciones.

***K* = 10 con segmentos largos.** Mismas 20 semillas:

| Configuración | Aprov. medio (%) | Desv. típ. | Máx | Mejor / peor que `base` | p | Mejor / peor que `busqueda_K10` | p | Perturbaciones por ejecución |
|---|---|---|---|---|---|---|---|---|
| `busqueda_K10` (zona de 5) | 63,24 | 2,45 | 67,53 | 9 / 2 | 0,04 | — | — | 86 |
| `K10_segmento_k30` | 62,88 | 1,83 | 66,83 | 6 / 8 | 0,75 | 3 / 11 | 0,06 | 68 |
| `K10_segmento_k60` | **63,96** | 1,37 | 67,17 | 15 / 4 | 0,006 | 12 / 7 | 0,11 | 72 |

Sacar segmentos de 60 ruedas (un tercio de la carga) con *K* = 10 da la mejor configuración del ILS v2 hasta ahora: +1,1 puntos sobre `base`, significativo incluso con la corrección de Holm, y la menor dispersión. Con 30 ruedas no se gana nada; una posible explicación es que con 60 se vacía un tramo entero del camión y el relleno puede reorganizarlo, mientras que un hueco de 30 sigue condicionado por las ruedas que lo rodean. Sigue unos 2 puntos por debajo de la versión 1. Hipótesis siguiente: segmentos aún más largos (90 y 120) para encontrar el punto óptimo antes de que la perturbación equivalga a empezar de cero.

**Segmentos aún más largos (*K* = 10).** Cada carga tiene unas 150 ruedas, así que 90 y 120 equivalen a vaciar el 60 % y el 80 % del camión:

| Configuración | Aprov. medio (%) | Desv. típ. | Mín | Máx | Mejor / peor que `base` | p | Mejor / peor que la versión 1 | p |
|---|---|---|---|---|---|---|---|---|
| `K10_segmento_k60` | 63,96 | 1,37 | 60,63 | 67,17 | 15 / 4 | 0,006 | — | — |
| `K10_segmento_k90` | 64,55 | 1,49 | 60,96 | 67,24 | 16 / 3 | 0,001 | 4 / 16 | 0,003 |
| `K10_segmento_k120` | **67,30** | 1,42 | 64,24 | **69,82** | 20 / 0 | 2·10⁻⁶ | 15 / 5 | 0,003 |

Con segmentos de 120 el ILS v2 supera por primera vez a la versión 1 (mediana de las diferencias +1,35 puntos) y mejora a `base` en las 20 semillas (+4,4 puntos); ambas diferencias se mantienen con la corrección de Holm. Cada ejecución hace unas 60 perturbaciones y tarda unos 3,5 minutos. No tiene sentido vaciar el camión entero: el decodificador volvería a colocar las ruedas en el mismo orden y saldría la misma carga.

**¿Por qué funciona?** Se comprobó si el relleno coloca mejor que la construcción inicial: partiendo de la carga inicial de cada semilla de ajuste, se aplicaron 8 perturbaciones de 120 ruedas (sin búsqueda local) y, como referencia, se construyeron 8 cargas nuevas desde cero.

| Partiendo de la carga inicial… | Cambio medio (p.p.) | Mediana | Veces que mejora | Mejor caso |
|---|---|---|---|---|
| Sacar 120 ruedas y rellenar | −2,14 | −2,50 | 25 % | +5,70 |
| Construir una carga nueva desde cero | +0,39 | +0,50 | 60 % | +7,25 |

El relleno no coloca mejor: empeora la carga tres de cada cuatro veces, probablemente porque las ruedas deben adaptarse a los huecos que deja el tramo conservado. La mejora del ILS viene de **probar muchas reconstrucciones grandes y quedarse solo con las que mejoran** (aceptación) y pulirlas con la búsqueda local. Como una carga nueva desde cero también puede mejorar mucho, se compara con una búsqueda aleatoria (apartado siguiente) para comprobar que el ILS aporta algo más que probar muchas cargas al azar.

**Conclusión:** la localidad es buena para afinar una carga, pero el ILS necesita también algún mecanismo que cambie su estructura global. La versión 1 tenía lo segundo y le faltaba lo primero; la versión 2, al revés.

### Ajuste de parámetros

Procedimiento común a las tres metaheurísticas:

- **20 semillas de ajuste (100–119)**, distintas de las de la comparación final (0–29), para no adaptar los algoritmos a las ejecuciones con las que se compararán.
- **Mismo criterio de parada que en la comparación final.**
- Cada configuración se compara con la de referencia de forma pareada (mediana de las diferencias y test de Wilcoxon, con corrección de Holm cuando hay varias comparaciones).
- Se anota aquí cada configuración probada, para que el esfuerzo de ajuste sea comparable entre algoritmos.

Los datos están en `results/tuning/ils/` y se generan con `python scripts/tune.py run ils <nombre> --set parámetro=valor`.
