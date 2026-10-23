# Decodificador

## 1. Para qué sirve

Las metaheurísticas no trabajan con coordenadas, sino con una **lista ordenada de ruedas**, cada una con su orientación:

```
[("R12", 2), ("R12", 1), ("R9", 0), ("R3", 2), ...]     # (tipo, eje: 0 = X, 1 = Y, 2 = Z)
```

El **decodificador** recorre la lista en orden y coloca cada rueda en el mejor hueco libre. Si una rueda no cabe en ningún sitio, la descarta. El resultado es una carga con posiciones reales, de la que se calcula la función objetivo.

Ventajas de esta separación:

- **Toda carga generada es factible** (contención R3 y no solapamiento R4), así que no hacen falta reparaciones ni penalizaciones.
- **La selección la decide el decodificador**: las ruedas descartadas son las no cargadas.
- **Ninguna rueda flota** (hipótesis H6): cada rueda se deja caer hasta apoyarse en el suelo o en otra rueda.
- **Las tres metaheurísticas comparten el decodificador**, así que resuelven exactamente el mismo problema.

El código está en `src/tire_loading/decoder.py`.

## 2. Variantes estudiadas

Las tres variantes siguen la misma regla de preferencia: entre las posiciones válidas se elige la **más al fondo** (menor x), después la **más baja** (menor z) y después la **más pegada al lateral** (menor y). Así el camión se llena desde el fondo hacia las puertas.

| Variante | Posiciones que prueba | Movimiento posterior |
|---|---|---|
| **A · Rejilla** | Rejilla regular de 10 cm en los tres ejes (decenas de miles de posiciones), recorrida en orden de preferencia. Se queda con la primera libre. | Caída vertical hasta apoyarse. |
| **B · Puntos extremos + gravedad** | Para cada rueda colocada: justo delante, al lado y encima de su caja envolvente, más la esquina del camión. Cada punto se repite pegado al suelo y a la pared lateral. | Cada candidato libre cae en vertical; se elige la mejor posición final. |
| **C · Puntos extremos + compactación** | Los mismos candidatos que B. | Cada candidato se empuja repetidamente hacia abajo, hacia el fondo y hacia el lateral hasta que no puede moverse; se elige la mejor posición final. |

Las distancias que puede moverse una rueda antes de tocar otra se calculan **de forma exacta** a partir de la condición R4 (`required_separation` en `decoder.py`), sin aproximaciones. Por eso, en C, una rueda puede encajar en el hueco curvo entre dos ruedas.

Antes de aceptar una posición, el decodificador la comprueba con las funciones de referencia de `geometry.py`. Así se garantiza que las cargas sean factibles también frente a errores de redondeo.

## 3. Diseño del experimento

Se comparan las tres variantes **con las mismas listas de ruedas**, de modo que las diferencias se deben solo al decodificador.

- **Escenario "aleatoria"**: 30 listas con las 180 unidades del inventario en orden aleatorio y orientaciones aleatorias (semillas 0–29).
- **Escenario "volumen"**: 30 listas con las 180 unidades ordenadas de mayor a menor volumen y orientaciones aleatorias (semillas 0–29). Se parece más a las listas "buenas" que producirán las metaheurísticas.
- **Medidas**: aprovechamiento del camión, número de ruedas cargadas y por tipo, tiempo por decodificación, factibilidad y apoyo de todas las ruedas.
- **Tests estadísticos** (los datos están pareados por lista): test de Friedman para las tres variantes y Wilcoxon de rangos con signo por pares, con corrección de Holm. Nivel de significación: 0,05.
- **Equipo**: las 180 decodificaciones se ejecutaron en la misma máquina, con 2 procesos en paralelo.

Para reproducirlo:

```
python scripts/compare_decoders.py
```

Los datos brutos están en `results/decoders/runs.csv` y las tablas generadas automáticamente, en `results/decoders/summary.md`.

## 4. Resultados

**Las 180 cargas son factibles y en todas ellas las ruedas están apoyadas.**

### Escenario "aleatoria"

| Variante | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) |
|---|---|---|---|---|---|---|---|
| A · Rejilla | 58,55 | 1,28 | 58,55 | 55,12 | 60,45 | 142,7 | 5,75 |
| B · PE + gravedad | 59,43 | 1,82 | 58,99 | 55,84 | 62,62 | 143,2 | 0,75 |
| C · PE + compactación | 59,13 | 2,00 | 59,20 | 54,65 | 63,15 | 143,8 | 1,13 |

Friedman: χ² = 3,27, p = 0,20. **No hay diferencias significativas** entre las tres variantes.

### Escenario "volumen"

| Variante | Aprov. medio (%) | Desv. típ. | Mediana | Mín | Máx | Ruedas (media) | Tiempo medio (s) |
|---|---|---|---|---|---|---|---|
| A · Rejilla | 64,46 | 0,74 | 64,56 | 62,61 | 66,07 | 118,7 | 5,18 |
| B · PE + gravedad | 67,53 | 0,95 | 67,47 | 65,78 | 69,30 | 115,7 | 0,28 |
| C · PE + compactación | 67,10 | 1,37 | 67,49 | 64,56 | 69,16 | 120,9 | 0,57 |

Friedman: χ² = 42,47, p = 6·10⁻¹⁰. Comparaciones por pares (Wilcoxon, Holm):

| Par | Mediana de la diferencia (p.p.) | Listas en que gana el primero | p ajustado |
|---|---|---|---|
| A vs B | −2,99 | 0/30 | 5,6·10⁻⁹ |
| A vs C | −2,97 | 1/30 | 7,1·10⁻⁸ |
| B vs C | +0,29 | 17/30 | 0,18 |

![Aprovechamiento por variante](../results/decoders/utilization.png)

![Tiempo por decodificación](../results/decoders/time.png)

## 5. Análisis

1. **La rejilla (A) es la peor opción.** Con listas ordenadas por volumen aprovecha unos 3 puntos porcentuales menos que B y C (pierde en 30 de 30 listas frente a B y en 29 de 30 frente a C), y es entre 5 y 18 veces más lenta. Con una rejilla, las ruedas solo pueden quedar en múltiplos de 10 cm y siempre sobra algo de hueco. Una rejilla más fina reduciría ese hueco, pero sería todavía más lenta.

2. **B y C dan un aprovechamiento equivalente.** En ningún escenario la diferencia es significativa (p = 0,60 y p = 0,18). C carga más ruedas (120,9 frente a 115,7 en el escenario "volumen"), pero más pequeñas. Con listas ordenadas por volumen, B consigue cargar de media las 15 R12 y C solo 13,6. La compactación coloca cada rueda en la posición más compacta posible en ese momento, pero esa decisión local puede dejar menos sitio a las ruedas grandes que vienen después.

3. **B es el doble de rápido que C** (0,28 s frente a 0,57 s por decodificación con listas ordenadas). Con el mismo presupuesto de tiempo, una metaheurística con B puede evaluar el doble de soluciones.

4. **El orden de la lista importa más que el decodificador.** Pasar de listas aleatorias a listas ordenadas por volumen sube el aprovechamiento unos 8 puntos (de ~59 % a ~67,5 %), mientras que la diferencia entre B y C es menor de medio punto. Esto justifica el uso de metaheurísticas: lo que más mejora la carga es optimizar **qué ruedas se intentan cargar, en qué orden y con qué orientación**.

## 6. Decisión

Se propone usar **B (puntos extremos + gravedad)** como decodificador común de las tres metaheurísticas: iguala a C en calidad, es el doble de rápido y es más sencillo de explicar. C queda disponible (`method="C"`) por si, con listas ya optimizadas, la compactación resultara ventajosa; se puede volver a comparar cuando las metaheurísticas estén implementadas.

**Limitaciones del estudio:** las orientaciones de las listas son aleatorias, solo se ha probado un paso de rejilla (10 cm) y las listas no están optimizadas, así que las conclusiones se refieren al comportamiento del decodificador ante listas de calidad baja (aleatorias) y media (ordenadas por volumen).

## 7. Posiciones fijadas (localidad)

### El problema

El decodificador coloca las ruedas en el orden de la lista, así que un cambio en una posición puede recolocar todas las ruedas que vienen detrás. Se midió sobre 4 cargas (listas aleatorias de las semillas 100–103), aplicando movimientos sueltos y comparando con la carga de partida:

| Movimiento | Ruedas que cambian de sitio (media) | Mediana |
|---|---|---|
| Intercambiar dos ruedas de la lista | 38,4 % | 37,5 % |
| Reorientar una rueda cargada | 27,7 % | 22,1 % |

Es decir, un cambio "pequeño" en la lista reorganiza de media entre un cuarto y un tercio del camión. La representación tiene **poca localidad**: los vecinos de una solución no se parecen a ella, lo que dificulta el trabajo de una búsqueda local.

### La solución

Cada rueda de la lista puede llevar, además de su tipo y orientación, una **posición fijada** `(código, eje, (x, y, z))`. El decodificador trabaja en dos fases:

1. **Ruedas con posición fijada:** se colocan en su posición, de abajo arriba. Solo pueden bajar por gravedad si ha desaparecido lo que tenían debajo. Si su sitio ya no es válido, pasan a la fase 2.
2. **Ruedas sin posición fijada** (las que no cupieron, las que se han reorientado…): se colocan en el orden de la lista con la regla normal, en los huecos libres.

Con `Evaluator(..., anchor=True)`, cada solución evaluada se devuelve con la posición de cada rueda cargada ya fijada, así que al modificarla el resto del camión se mantiene. Una lista **sin** posiciones fijadas se decodifica exactamente igual que antes.

Para que la evaluación sea reproducible, las posiciones forman parte de la solución: la representación pasa a ser **lista + posiciones fijadas** (híbrida).

### Resultado

Con las mismas cargas y los mismos movimientos:

| Movimiento | Sin posiciones fijadas | Con posiciones fijadas |
|---|---|---|
| Intercambiar dos ruedas de la lista | 38,4 % de ruedas cambian de sitio | **0,0 %** |
| Reorientar una rueda cargada | 27,7 % | **1,3 %** |
| Tiempo por decodificación | 0,22 s | **0,07 s** |

Con posiciones fijadas, un cambio solo afecta a la rueda modificada y, como mucho, a las que tenía encima. Además, decodificar es unas 3 veces más rápido, porque las ruedas fijadas no necesitan buscar sitio.

**Consecuencia para las metaheurísticas:** con posiciones fijadas, el orden de la lista solo importa para las ruedas sin posición. Intercambiar dos ruedas ya colocadas no cambia nada, y reorientar una suele hacer que pierda su sitio. Los movimientos de las metaheurísticas deben rediseñarse para trabajar sobre las posiciones: por ejemplo, liberar algunas ruedas (quitarles la posición fijada) para dejar hueco y que entren otras.

### Movimientos de "sacar y rellenar"

Con posiciones fijadas, la forma natural de modificar una carga es **sacar ruedas y rellenar el hueco** (`src/tire_loading/moves.py`, común a las tres metaheurísticas):

- `remove_one`: saca una rueda cargada elegida al azar.
- `remove_zone`: saca una rueda al azar y sus vecinas más cercanas (una zona del camión).

Las ruedas sacadas pierden su posición y pasan al final de la lista, **detrás de las que ya estaban fuera**. Al evaluar la nueva lista, el decodificador deja el resto del camión como estaba y **rellena** el hueco: recorre en orden las ruedas que están fuera e intenta meter cada una, primero en su orientación y, si no cabe, en las otras dos; si en una pasada entra alguna, repite con las que siguen fuera, hasta que no entra ninguna más. Así las ruedas que estaban fuera tienen prioridad para ocupar el hueco, y las sacadas solo vuelven a entrar si sigue quedando sitio.

Prueba inicial (búsqueda local que solo acepta mejoras, 150 movimientos `remove_one` desde 3 cargas aleatorias): cada movimiento cambia de sitio en torno al 1 % de las ruedas, 1 de cada 30 movimientos mejora y el aprovechamiento sube entre 0,7 y 1,4 puntos.

## 8. Posiciones tangentes (variante T)

### Idea

Los candidatos de B salen de las cajas envolventes de las ruedas colocadas, así que no ven las posiciones en las que una rueda **encaja en el hueco curvo** entre otras. La variante **T** añade a los candidatos de B las posiciones en las que la rueda nueva **toca a la vez dos objetos**, que es la técnica clásica del empaquetado de círculos:

- **Dos ruedas:** el centro de la rueda nueva está a distancia *r* + *r₁* de una y *r* + *r₂* de la otra, es decir, en la intersección de dos circunferencias (como mucho, 2 puntos por pareja).
- **Una rueda y una pared o el suelo:** intersección de una circunferencia con una recta.

Solo se calculan entre ruedas con **la misma orientación** que la nueva: en el plano perpendicular a su eje todas son círculos. A lo largo del eje, la rueda nueva se alinea con la cara de sus vecinas o con la pared. Con ruedas de pie da lugar a filas encajadas en panal; con ruedas tumbadas, a patrones hexagonales vistos desde arriba. Los cruces con ruedas de otra orientación se siguen resolviendo con los candidatos de B y la caída por gravedad. Todos los candidatos caen por gravedad y se elige el mejor con la misma regla que en B.

### Comparación con B (mismas listas que en el apartado 3)

| Listas | B | T | T gana en | Δ mediana (p.p.) | p (Wilcoxon) | Tiempo B | Tiempo T |
|---|---|---|---|---|---|---|---|
| Aleatorias (30) | 59,43 % | **60,96 %** | 22 / 30 | +1,52 | 0,0014 | 0,26 s | 1,08 s |
| Ordenadas por volumen (30) | 67,53 % | **68,81 %** | 29 / 30 | +1,21 | 4·10⁻⁹ | 0,12 s | 0,56 s |

T mete más ruedas (128 frente a 116 con listas ordenadas por volumen) y mejora el aprovechamiento de forma significativa en los dos escenarios. Los resultados de B coinciden con los del apartado 4. Datos en `results/decoders_tangent/` (`python scripts/compare_decoders.py --methods B T --out decoders_tangent`).

### Tangencias solo cerca del hueco

Generar las tangencias con todas las parejas de ruedas del camión es lo que hace lento a T. En el relleno de los movimientos de sacar y rellenar, antes de cada movimiento ya se había intentado meter todo lo que cabía, así que el único espacio libre nuevo es el que dejan las ruedas sacadas (y las que caen al quedarse sin apoyo). Por eso, cuando se conoce el hueco, T solo usa para las tangencias las ruedas a menos de 2,5 m de él; los candidatos de B se siguen generando en todo el camión. Para ello, los movimientos de sacar anotan la posición anterior de cada rueda sacada, que solo sirve para localizar el hueco. La carga inicial, construida desde cero, usa T completo.

Comparación en el relleno (búsqueda local que solo acepta mejoras, 150 movimientos `remove_one` desde las cargas iniciales de las semillas 100–105):

| Decodificador | Carga inicial | Tras 150 movimientos | Tiempo por evaluación |
|---|---|---|---|
| B | 59,95 % | 61,12 % | 0,12 s |
| T, tangencias en todo el camión | 61,31 % | 62,70 % | 0,39 s |
| **T, tangencias cerca del hueco** | 61,31 % | **62,85 %** | **0,17 s** |

Limitar las tangencias al hueco no pierde calidad (en 5 de las 6 semillas el resultado es idéntico y en la otra es mejor) y hace T 2,2 veces más rápido, solo un 40 % más lento que B. Todas las cargas son factibles y sin ruedas flotando.

## 9. Compactación horizontal con tangencias (variante TC)

Se probó si, una vez añadidas las tangencias, compensa también la compactación en los otros ejes: **TC** es T más el empuje de cada candidato hacia el fondo, hacia el lateral y otra vez hacia abajo, repitiendo hasta que no se mueve (lo mismo que hacía C sobre B).

**Construyendo desde cero** (mismas 60 listas que en el apartado 3):

| Listas | T | TC | T gana en | Δ mediana T − TC (p.p.) | p (Wilcoxon) | Tiempo T | Tiempo TC |
|---|---|---|---|---|---|---|---|
| Aleatorias | 60,96 % | 60,92 % | 16 / 30 | +0,28 | 0,77 | 1,03 s | 1,51 s |
| Ordenadas por volumen | **68,81 %** | 68,20 % | 19 / 30 | +0,25 | **0,034** | 0,55 s | 1,01 s |

**En el relleno** (150 movimientos `remove_one` desde las cargas iniciales de las semillas 100–105, tangencias cerca del hueco):

| Decodificador | Carga inicial | Tras 150 movimientos | Mejora | Tiempo por evaluación |
|---|---|---|---|---|
| T | 61,31 % | 62,85 % | +1,54 | 0,17 s |
| TC | 61,78 % | 63,29 % | +1,50 | 0,21 s |

**Conclusión:** la compactación horizontal no aporta una mejora clara. Construyendo desde cero empata con T en listas aleatorias y es **peor** con listas ordenadas por volumen (diferencia significativa), con más variabilidad; en el relleno la mejora durante la búsqueda es la misma y la pequeña ventaja final viene de la carga inicial (solo 6 semillas). Además es entre un 25 % y un 85 % más lenta. Se mantiene **T sin compactación horizontal**: el encaje horizontal entre ruedas ya lo cubren las posiciones tangentes. Datos en `results/decoders_compaction/`.

## 10. Segunda pasada en la carga inicial (variante T2)

Al construir una carga desde cero, T coloca cada rueda de la lista **una sola vez** y **solo en su orientación**. En cambio, el relleno de los movimientos de sacar y rellenar prueba las tres orientaciones y repite pasadas hasta que no entra nada. Por eso el primer movimiento de una búsqueda solía meter ruedas que ya cabían desde el principio.

**T2** construye la carga con T y, a continuación, aplica el **mismo relleno**: con las ruedas colocadas ya fijas, recorre en orden las que han quedado fuera, prueba cada una en su orientación y en las otras dos, y repite pasadas hasta que no entra ninguna más.

Mismas 60 listas que en el apartado 3:

| Listas | T | T2 | T2 mejor / igual / peor | Δ mediana (p.p.) | p (Wilcoxon) | Ruedas T → T2 | Tiempo T | Tiempo T2 |
|---|---|---|---|---|---|---|---|---|
| Aleatorias | 60,96 % | **61,78 %** | 23 / 7 / 0 | +0,64 | 7·10⁻⁶ | 146,5 → 149,2 | 1,04 s | 1,64 s |
| Ordenadas por volumen | 68,81 % | **69,90 %** | 29 / 1 / 0 | +0,98 | 2·10⁻⁶ | 128,3 → 137,7 | 0,57 s | 1,15 s |

**Conclusión:** la segunda pasada **nunca empeora** (no puede: solo añade ruedas a la carga de T) y mejora en 52 de las 60 listas, con +0,6 a +1,0 puntos de mediana, de forma muy significativa. Cuesta más tiempo, pero solo se aplica una vez por ejecución, al construir la carga inicial. Así, la carga inicial y el relleno de los movimientos usan exactamente la misma lógica. Datos en `results/decoders_second_pass/`.

## 11. Regla de elección de la posición (variantes T2K, T2L, T2A, T2G y T2H)

Hasta aquí, entre las posiciones candidatas válidas (ya caídas por gravedad), el decodificador elige siempre la **más al fondo**, después la más baja y después la más pegada al lateral. Se probaron otras cinco reglas, todas sobre T2 (mismas candidatas, misma gravedad y misma segunda pasada); en todas, los empates se deshacen con la regla del fondo:

- **T2K, número de contactos:** la posición en la que la rueda toca más objetos (paredes, suelo, techo y otras ruedas). Se considera que dos objetos se tocan si están a menos de 1 mm; para las ruedas se usa la misma comprobación exacta de colisión con la rueda nueva agrandada 1 mm.
- **T2L, lo más bajo dentro de la zona ocupada:** si la rueda cabe sin alargar la zona ya ocupada del camión, la posición más baja; si no, la que menos la alarga.
- **T2A, por capas:** la más baja, después la más al fondo, después la más pegada al lateral.
- **T2G, menor crecimiento de la carga:** la que menos alarga la zona ocupada hacia la puerta.
- **T2H, menor hueco alrededor:** la que deja menos espacio libre alrededor de la rueda, medido como la suma de las distancias libres en las seis direcciones hasta una pared u otra rueda (cada distancia limitada al tamaño de la propia rueda en esa dirección: un hueco mayor ya es espacio abierto).

Las mismas 30 listas por escenario que en los apartados anteriores:

| Regla | Listas aleatorias | Ordenadas por volumen | Tiempo por carga |
|---|---|---|---|
| **Fondo (T2)** | **61,78 %** | 69,90 % | 0,9–1,3 s |
| Menor crecimiento (T2G) | 61,78 % (idéntica) | 69,90 % (idéntica) | 1,0–1,4 s |
| Número de contactos (T2K) | 59,34 % | **70,05 %** | 1,1–1,5 s |
| Lo más bajo en la zona ocupada (T2L) | 59,14 % | 69,90 % | 1,3–1,7 s |
| Menor hueco alrededor (T2H) | 58,18 % | 69,44 % | 1,4–1,5 s |
| Por capas (T2A) | 57,92 % | 69,81 % | 1,2–1,5 s |

Con listas aleatorias, la regla del fondo es significativamente mejor que todas las demás salvo T2G (entre +1,7 y +3,3 puntos de mediana, mejor en 26–28 de 30 listas; Wilcoxon con Holm, p ≤ 2·10⁻⁴). Con listas ordenadas por volumen, todas quedan entre 69,4 % y 70,1 % y ninguna difiere significativamente de la regla del fondo.

**Análisis:**

- T2G da exactamente las mismas cargas que la regla del fondo: con la orientación fijada, la posición que menos alarga la carga es siempre la más al fondo (si no la alarga, el desempate elige la más al fondo; si la alarga, la alarga menos cuanto más al fondo esté).
- Las reglas de «mejor ajuste» (contactos, hueco) eligen bien cada posición por separado, pero no tienen en cuenta el orden: con una lista aleatoria, una rueda pequeña puede ocupar un sitio muy encajado que habría aprovechado mejor una grande posterior. La regla del fondo llena el camión de forma ordenada y deja menos huecos inservibles. Cuando la lista ya viene bien ordenada, ese problema desaparece y todas las reglas acaban igual.
- Llenar por capas deja muchas ruedas pequeñas en el suelo y obliga a colocar arriba las grandes, donde encajan peor.

**Decisión:** se mantiene la regla del fondo. Es igual o mejor que las demás en los dos escenarios, es la más rápida y conserva una propiedad útil para las metaheurísticas: las últimas ruedas de la lista van cerca de la puerta, así que los cambios al final de la lista solo afectan a esa zona. Datos en `results/decoders_rule/`.

