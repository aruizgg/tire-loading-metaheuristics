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
