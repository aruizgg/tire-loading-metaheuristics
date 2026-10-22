# Marco experimental común

## 1. Por qué hace falta

El enunciado exige comparar las tres metaheurísticas **en condiciones equivalentes** (apartado 8): el mismo problema, las mismas ruedas, el mismo camión, la misma definición de calidad, las mismas restricciones, condiciones de parada comparables, un presupuesto computacional equivalente y el mismo equipo.

Si cada metaheurística se programara por separado, sería fácil romper alguna de estas condiciones sin darse cuenta. Por ejemplo, una podría evaluar las soluciones de otra forma o gastar más esfuerzo de cálculo que las demás. Para evitarlo, las tres se ejecutan dentro de un **marco común** (`src/tire_loading/framework.py`) que controla todo lo que debe ser igual. Cada metaheurística solo decide **qué soluciones probar**.

## 2. Cómo funciona

El marco tiene dos piezas:

- **El evaluador** (`Evaluator`). Es la única forma que tiene una metaheurística de saber lo buena que es una solución. Recibe una lista de ruedas (tipo y orientación), la decodifica en una carga y devuelve su espacio vacío y su aprovechamiento. Además:
  - cuenta cada evaluación;
  - cuando se agota el presupuesto, detiene la ejecución;
  - recuerda la mejor solución encontrada;
  - registra la curva de convergencia: en qué evaluación se encontró cada mejora.

- **El ejecutor** (`run_algorithm`). Lanza una metaheurística con una semilla y un presupuesto, mide el tiempo y, al terminar, recoge los resultados en un registro (`RunRecord`).

Cada metaheurística es una función que recibe el evaluador, un generador de números aleatorios y sus parámetros. No decide cuándo parar ni cómo se calcula la calidad de una solución: eso lo hace el marco.

## 3. Cómo se garantiza cada condición del apartado 8

| Condición | Cómo se garantiza |
|---|---|
| Mismo problema, ruedas, camión y restricciones | Las tres leen la misma instancia (`data/tires.json`) y colocan las ruedas con el mismo decodificador (B, ver `02_decodificador.md`), que solo genera cargas factibles. |
| Misma definición de calidad | Las tres evalúan con la misma función: espacio vacío del camión (ver `01_modelo.md`). |
| Presupuesto equivalente y condición de parada comparable | Todas paran al alcanzar el mismo número de evaluaciones. Lo controla el evaluador, no cada algoritmo. |
| Mismas semillas | Cada ejecución recibe una semilla, de la que sale todo el azar del algoritmo. Se usarán las mismas semillas para las tres metaheurísticas. |
| Mismo equipo | Todas las ejecuciones definitivas se lanzarán en el mismo ordenador. |

## 4. Por qué el presupuesto se mide en evaluaciones

El presupuesto podría medirse en tiempo o en número de evaluaciones. Se ha elegido **número de evaluaciones**, porque:

- **No depende del ordenador**: el mismo experimento da el mismo resultado en cualquier equipo, así que es reproducible.
- **No depende de lo bien optimizado que esté el código** de cada metaheurística, sino de lo bien que elige qué soluciones probar, que es lo que se quiere comparar.
- **Casi todo el tiempo de cálculo está en el decodificador**, que es común a las tres. Por tanto, el mismo número de evaluaciones supone un esfuerzo de cálculo muy parecido.

Una evaluación es una llamada al decodificador. Cuenta siempre, aunque la solución ya se hubiera evaluado antes. El tiempo de ejecución se registra igualmente, como información adicional.

## 5. Qué se registra en cada ejecución

El registro de cada ejecución contiene todo lo que pide el apartado 10:

| Dato | Campo |
|---|---|
| Metaheurística | `metaheuristic` |
| Semilla | `seed` |
| Valor de la función objetivo (espacio vacío, m³) | `objective` |
| Medida de aprovechamiento (fracción del camión ocupada) | `utilization` |
| Número total de ruedas cargadas | `n_loaded` |
| Unidades cargadas de cada tipo | `R1` … `R12` |
| Número de evaluaciones realizadas | `evaluations` |
| Tiempo de ejecución (s) | `time_s` |
| Factibilidad de la solución | `feasible` |

Se guardan también el decodificador, el presupuesto, los parámetros del algoritmo y la curva de convergencia.

Para **reconstruir la mejor carga** se guardan la mejor lista de ruedas y las posiciones de cada rueda en el formato JSON del visor. Como el decodificador es determinista, la lista basta para reproducir la carga exacta, y las posiciones permiten abrirla directamente en el visor.

La factibilidad se comprueba al final de cada ejecución con las funciones de referencia de la geometría (contención y no solapamiento), independientemente del decodificador.

## 6. Reproducibilidad

Con la misma semilla, el mismo presupuesto y los mismos parámetros, una ejecución da **exactamente el mismo resultado**: el azar sale solo de la semilla y el decodificador es determinista. Está comprobado en `tests/test_framework.py`.

## 7. Línea base: búsqueda aleatoria

Como referencia mínima se incluye una **búsqueda aleatoria** (`src/tire_loading/random_search.py`), que en cada evaluación prueba una lista de ruedas completamente al azar. No es una de las tres metaheurísticas: sirve para comprobar que estas aportan algo. Una metaheurística que no supere a la búsqueda aleatoria con el mismo presupuesto no estaría aprovechando la información de las soluciones que evalúa.

## 8. Aceleración de las evaluaciones

Casi todo el tiempo de una ejecución se va en decodificar listas. Para que las 90 ejecuciones (y el ajuste de parámetros) sean viables, el decodificador incorpora tres mejoras. **Ninguna cambia el resultado**: con la misma lista se obtiene exactamente la misma carga, y cada llamada sigue contando como una evaluación.

1. **Solo se calcula la geometría exacta de las parejas cercanas.** Antes de aplicar la condición de no solapamiento a un candidato y una rueda colocada, se comprueba si sus cajas envolventes se cruzan; si no se cruzan, no pueden chocar y la pareja se descarta. Con el camión lleno, cada candidato solo tiene unas pocas ruedas cerca de las más de cien colocadas.

2. **Reutilización del principio de la lista (caché de prefijos).** La carga tras las *k* primeras ruedas solo depende de esas *k* ruedas. Si una lista nueva empieza igual que otra ya decodificada, que es lo habitual en una búsqueda local porque los movimientos cambian la lista a partir de una posición, se recupera esa parte de la carga y solo se decodifica el resto. Se guardan las 8 últimas listas decodificadas.

3. **No se repiten intentos inútiles.** Si una rueda de un tipo y orientación no cabe y después no se coloca ninguna otra, tampoco cabrá en el siguiente intento, porque la carga es la misma. Esto evita repetir trabajo al final de la lista, cuando el camión ya está lleno.

**Comprobación:** se han decodificado 33 listas (aleatorias y ordenadas por volumen, con los decodificadores A, B y C) con la versión original y con la optimizada, y las cargas son idénticas rueda a rueda. Un test (`tests/test_decoder.py`) comprueba además que la caché da el mismo resultado que decodificar desde cero.

**Mejora medida** con 20 vecinos típicos de una búsqueda local (intercambios de dos ruedas y cambios de orientación), decodificador B:

| Listas | Original (s/evaluación) | Optimizado (s/evaluación) | Aceleración |
|---|---|---|---|
| Aleatorias | 0,82 | 0,18 | 4,5× |
| Ordenadas por volumen | 0,37 | 0,12 | 3,2× |

Los tiempos absolutos dependen del ordenador; lo relevante es la proporción.
