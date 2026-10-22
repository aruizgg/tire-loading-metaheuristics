# Marco experimental común

## 1. Por qué hace falta

El enunciado exige comparar las tres metaheurísticas **en condiciones equivalentes** (apartado 8): el mismo problema, las mismas ruedas, el mismo camión, la misma definición de calidad, las mismas restricciones, condiciones de parada comparables, un presupuesto computacional equivalente y el mismo equipo.

Si cada metaheurística se programara por separado, sería fácil romper alguna de estas condiciones sin darse cuenta. Por ejemplo, una podría evaluar las soluciones de otra forma o gastar más esfuerzo de cálculo que las demás. Para evitarlo, las tres se ejecutan dentro de un **marco común** (`src/tire_loading/framework.py`) que controla todo lo que debe ser igual. Cada metaheurística solo decide **qué soluciones probar**.

## 2. Cómo funciona

El marco tiene dos piezas:

- **El evaluador** (`Evaluator`). Es la única forma que tiene una metaheurística de saber lo buena que es una solución. Recibe una lista de ruedas (tipo y orientación), la decodifica en una carga y devuelve su espacio vacío y su aprovechamiento. Además:
  - cuenta cada evaluación;
  - detiene la ejecución cuando se cumple el criterio de parada (apartado 4);
  - recuerda la mejor solución encontrada;
  - registra la curva de convergencia: en qué evaluación **y en qué instante (segundos desde el inicio)** se encontró cada mejora.

- **El ejecutor** (`run_algorithm`). Lanza una metaheurística con una semilla y el criterio de parada común, mide el tiempo y, al terminar, recoge los resultados en un registro (`RunRecord`).

Cada metaheurística es una función que recibe el evaluador, un generador de números aleatorios y sus parámetros. No decide cuándo parar ni cómo se calcula la calidad de una solución: eso lo hace el marco.

## 3. Cómo se garantiza cada condición del apartado 8

| Condición | Cómo se garantiza |
|---|---|
| Mismo problema, ruedas, camión y restricciones | Las tres leen la misma instancia (`data/tires.json`) y colocan las ruedas con el mismo decodificador (B, ver `02_decodificador.md`), que solo genera cargas factibles. |
| Misma definición de calidad | Las tres evalúan con la misma función: espacio vacío del camión (ver `01_modelo.md`). |
| Presupuesto equivalente y condición de parada comparable | Todas usan el mismo criterio de parada: X evaluaciones seguidas sin mejorar la mejor solución, con el mismo tope de seguridad. Lo controla el evaluador, no cada algoritmo. Como el número de evaluaciones que usa cada ejecución varía, se registra y se tiene en cuenta en el análisis (apartado 4). |
| Mismas semillas | Cada ejecución recibe una semilla, de la que sale todo el azar del algoritmo. Se usarán las mismas semillas para las tres metaheurísticas. |
| Mismo equipo | Todas las ejecuciones definitivas se lanzarán en el mismo ordenador. |

## 4. Criterio de parada

Todas las metaheurísticas usan **el mismo criterio de parada, por estancamiento**: la ejecución termina cuando pasan **X = 500 evaluaciones seguidas sin mejorar la mejor solución encontrada**. Una evaluación es una llamada al decodificador; cuenta siempre, aunque la solución ya se hubiera evaluado antes. Cada vez que se encuentra una solución mejor, la cuenta vuelve a cero.

Además hay un **tope de seguridad de 5 000 evaluaciones**, igual para todas, por si una ejecución no llegara a estancarse nunca. Se registra cuál de los dos motivos detuvo cada ejecución (`stop_reason`).

**Valor de X: 500 evaluaciones**, el mismo para las tres metaheurísticas. Se ha elegido así porque:

- **No corta a los algoritmos mientras exploran.** Una metaheurística puede pasar bastantes evaluaciones sin mejorar y seguir haciendo su trabajo: el ILS tras cada perturbación, el recocido simulado mientras la temperatura es alta, el VND al recorrer un vecindario. Un X demasiado pequeño favorecería a los algoritmos que mejoran rápido al principio y penalizaría a los que exploran.
- **Para bastante antes del tope.** 500 es el 10 % del tope de seguridad, de modo que lo normal es que las ejecuciones terminen por estancamiento y no por el tope.
- **Tiempo asumible.** Con unos 0,13 s por evaluación, una ejecución típica (1 000–2 000 evaluaciones) tarda 2–4 minutos.

Cuando estén implementadas las metaheurísticas se comprobará que casi ninguna ejecución termina por el tope y que la última mejora suele quedar claramente antes del final.

**Por qué este criterio.** Cada algoritmo se ejecuta mientras sigue encontrando mejoras y se detiene cuando deja de progresar, en lugar de cortarlo a un número fijo de evaluaciones que puede ser demasiado corto para unos y demasiado largo para otros.

**Consecuencia para la comparación.** Con este criterio, cada ejecución usa un número distinto de evaluaciones, así que la calidad de la solución no se puede comparar sin mirar también el esfuerzo. Por eso se registran, para cada ejecución, las **evaluaciones totales** y la **evaluación en que se encontró la mejor solución**, y el análisis compara las metaheurísticas tanto en aprovechamiento como en evaluaciones y tiempo usados.

Se mide en evaluaciones y no en tiempo porque el número de evaluaciones no depende del ordenador ni de lo optimizado que esté el código de cada metaheurística, y casi todo el tiempo de cálculo está en el decodificador, que es común. El tiempo de ejecución se registra igualmente, como información adicional.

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
| Evaluación en que se encontró la mejor solución | `last_improvement` |
| Tiempo hasta encontrar la mejor solución (s) | `time_to_best_s` |
| Motivo de parada (estancamiento o tope) | `stop_reason` |
| Tiempo de ejecución (s) | `time_s` |
| Factibilidad de la solución | `feasible` |

Se guardan también el decodificador, el criterio de parada (X y tope), los parámetros del algoritmo, contadores propios de cada algoritmo (`stats`) y la curva de convergencia, con la evaluación, el aprovechamiento y el tiempo transcurrido en cada mejora. Así se puede estudiar la convergencia tanto en evaluaciones como en tiempo.

Para **reconstruir la mejor carga** se guardan la mejor lista de ruedas y las posiciones de cada rueda en el formato JSON del visor. Como el decodificador es determinista, la lista basta para reproducir la carga exacta, y las posiciones permiten abrirla directamente en el visor.

La factibilidad se comprueba al final de cada ejecución con las funciones de referencia de la geometría (contención y no solapamiento), independientemente del decodificador.

## 6. Reproducibilidad

Con la misma semilla, el mismo criterio de parada y los mismos parámetros, una ejecución da **exactamente el mismo resultado**: el azar sale solo de la semilla y el decodificador es determinista. Está comprobado en `tests/test_framework.py`.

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
