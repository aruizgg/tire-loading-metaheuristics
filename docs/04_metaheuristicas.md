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
| **Solución inicial** | Lista ordenada por volumen de mayor a menor (las ruedas grandes primero), con las orientaciones al azar a partir de la semilla de la ejecución. Ver «Solución inicial» más abajo. |
| **Función objetivo** | Volumen vacío del camión (a minimizar). |
| **Parada** | 500 evaluaciones seguidas sin mejorar la mejor solución, o 5 000 en total. |

### Solución inicial

Las tres metaheurísticas parten de una lista aleatoria **ordenada por volumen de mayor a menor**: primero las R12, después las R11, y así hasta las R1. El orden es estable, de modo que las orientaciones siguen siendo las aleatorias de la semilla, y la semilla sigue dando variedad entre ejecuciones. Función común: `initial_sequence(instancia, rng)`, en `decoder.py`.

| Solución inicial (semillas 100–119) | Aprovechamiento |
|---|---|
| Lista aleatoria | 60,96 % (57,45–65,12) |
| La misma lista, de mayor a menor | 68,54 % (66,49–70,73) |

- Es una heurística clásica de empaquetado (colocar primero lo más grande): las ruedas grandes necesitan huecos grandes, y en una lista aleatoria las ruedas pequeñas que van antes ya los fragmentan.
- Solo usa las dimensiones de las ruedas, no su categoría.
- Las tres metaheurísticas usan la misma, para que la comparación siga midiendo solo cómo busca cada una.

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

### Diseño: ILS por zonas de tamaño

El ILS trabaja con la lista común, pero organizada en **zonas de ruedas de tamaño parecido**: grandes, medianas y pequeñas, en ese orden.

| Componente | Decisión | Valor base | Para el ajuste |
|---|---|---|---|
| **Zonas** | Una por grupo de tamaño. Los grupos se calculan con los saltos de volumen entre tipos (ver abajo): R10–R12, R6–R9 y R1–R5. | salto ×2 | — |
| **Solución inicial** | La común (de mayor a menor): cada zona empieza con su grupo. | — | — |
| **Búsqueda local** | Primera mejora: se prueba un vecino al azar y, si mejora, se acepta y se sigue desde él. Termina tras *K* vecinos seguidos sin mejora. Movimientos: giro de cualquier rueda; intercambio e inserción dentro de la zona; excepción: pasar una rueda a otra zona. | *K* = 25 (ronda 1); excepción 10 %, giro 50 %, intercambio e inserción 20 % cada uno (ronda 2) | *K*; probabilidad de cada movimiento |
| **Perturbación** | Barajar un tramo dentro de una zona y sortear de nuevo sus orientaciones. | 10 ruedas | Largo del tramo |
| **Aceptación** | Mejor o igual. | — | — |

**Por qué zonas.** Las ruedas grandes necesitan huecos grandes y conviene colocarlas primero (ver «Solución inicial»). Con los movimientos comunes aplicados en cualquier posición, la búsqueda puede deshacer ese orden mezclando ruedas grandes y pequeñas al principio de la lista, cambios que recolocan casi todo el camión y casi nunca mejoran. Limitando el intercambio y la inserción a la zona, la estructura por tamaños se mantiene y la búsqueda se concentra en lo que sí puede mejorar la carga: el orden y la orientación entre ruedas parecidas.

**Grupos de tamaño.** Los tipos se ordenan por volumen y se separan donde el volumen se multiplica por más de 2 de un tipo al siguiente. Con los datos del enunciado hay dos saltos claros, ×3,5 entre R9 y R10 y ×2,0 entre R4 y R6, mientras que entre los demás tipos el volumen se multiplica como mucho por 1,5. Los grupos se calculan con las dimensiones de las ruedas: **el programa no lee la categoría** (`load_instance` solo lee tipo, anchura, diámetro y unidades). Coinciden con las categorías del enunciado porque cada categoría agrupa ruedas de tamaño parecido.

**Excepción.** Permite saltarse la estructura cuando conviene: por ejemplo, llevar una rueda grande al final de la lista para que solo entre si queda hueco (y dejar sitio a varias medianas), o meter una pequeña entre las grandes para rellenar un hueco. Sacar una rueda de su zona no la excluye de la carga: el decodificador la sigue intentando colocar en su nueva posición, y si se abre un hueco, entra. El mismo movimiento puede devolverla a su zona.

**Búsqueda local: primera mejora.** Con 180 ruedas, cada solución tiene miles de vecinos: evaluarlos todos en cada paso agotaría el presupuesto en muy pocos pasos.

**Valor de *K*.** Está ligado a la parada común: tras la última mejora, el ILS solo tiene unas 500 evaluaciones antes de pararse, así que caben unas 500 / *K* perturbaciones: unas 19 con *K* = 25 y unas 10 con *K* = 50. Se eligió *K* = 25 en el ajuste (ronda 1).

**Más giros que intercambios e inserciones.** El giro es el movimiento más barato: cambia una sola rueda y, si está al final de la carga, recoloca muy poco. En el ajuste, con los tres movimientos a partes iguales, el giro ya producía la mitad de las mejoras de la búsqueda local; al darle el 50 % de los intentos, la búsqueda sigue mejorando durante más tiempo (ronda 2).

**Perturbación.** Barajar un tramo de 10 ruedas dentro de una zona es un cambio importante que conserva el principio de la carga hasta el tramo y la estructura por zonas. Sortear de nuevo las orientaciones del tramo añade un salto en las orientaciones, que la búsqueda local solo cambia de una en una. El tramo empieza en una rueda cargada elegida al azar.

**Aceptación: mejor o igual.** Es el criterio estándar del ILS. Aceptar los empates permite moverse entre soluciones distintas con el mismo aprovechamiento, que son frecuentes porque muchos cambios no alteran qué ruedas entran.

### Implementación

Código en `src/tire_loading/ils_zonas.py` (función `ils_zonas`, registrada en `scripts/tune.py` como `ils`). Parámetros: `max_fails` (*K*), `segment` (largo del tramo), `p_exception` (probabilidad de la excepción), `jump` (salto de volumen que separa los grupos) y `w_swap`, `w_insert`, `w_orient` (pesos relativos del intercambio, la inserción y el giro cuando no toca la excepción; por defecto 1, 1 y 2,5). Detalles que fija la implementación:

- **Límites de las zonas.** Forman parte de la solución: la excepción los desplaza una posición y la búsqueda local y la perturbación los respetan.
- **Cambios inútiles.** Se descartan los movimientos y perturbaciones que seguro no alteran la carga (`moves.is_neutral`), como en el diseño común.
- **Tramo en zonas pequeñas.** El tramo se coloca dentro de la zona; si la zona tiene menos ruedas que el tramo, se baraja la zona entera.
- **Empates.** En la búsqueda local, un vecino igual de bueno no se acepta y cuenta como fallo; los empates solo se aceptan entre óptimos locales.
- **Registro.** En `stats` de cada ejecución se guardan los grupos, las búsquedas locales, las perturbaciones, los óptimos aceptados por mejora o por empate y los rechazados, las mejoras de la búsqueda local por tipo de movimiento (incluida la excepción), las evaluaciones gastadas en cada parte y los límites de las zonas de la solución actual.

`src/tire_loading/ils.py` contiene la versión sin zonas, que se descartó; `ils_zonas` reutiliza de ahí las comparaciones entre soluciones.

---

## 3. Variable Neighbourhood Descent (VND)

### Idea

Un mínimo local lo es respecto a un entorno: una solución que ningún vecino de un entorno mejora puede tener vecinos mejores en otro. El VND usa varios entornos *N*₁, …, *N*ₖₘₐₓ, ordenados de menor a mayor, y cambia de entorno de forma determinista cuando el actual deja de mejorar:

```
x = solución_inicial
k = 1
mientras k ≤ kmax:
    x' = vecino de x en N_k que mejora
    si existe:  x = x', k = 1        (volver al primer entorno)
    si no:      k = k + 1            (pasar al siguiente)
devolver x                           (mínimo local respecto a todos los entornos)
```

A diferencia del ILS, no tiene perturbación ni criterio de aceptación: solo baja, y termina en un mínimo local común a todos los entornos (Duarte et al., 2018).

### Diseño

| Componente | Decisión | Valor base | Para el ajuste |
|---|---|---|---|
| **Zonas** | Las del ILS: R10–R12, R6–R9 y R1–R5 (saltos de volumen ×2). El intercambio y la inserción no mezclan zonas. | salto ×2 | — |
| **Solución inicial** | La común (de mayor a menor). Con la misma semilla es la misma lista que en el ILS. | — | — |
| **Entornos** | *N*₁ giro, *N*₂ intercambio dentro de la zona, *N*₃ inserción dentro de la zona, *N*₄ excepción (pasar una rueda a otra zona). | los cuatro, en ese orden | Qué entornos y en qué orden |
| **Exploración de un entorno** | Primera mejora: todos los vecinos en orden aleatorio, sin repetir; se acepta el primero estrictamente mejor. | primera mejora | Primera o mejor mejora |
| **Cambio de entorno** | B-VND: tras una mejora se vuelve a *N*₁; sin mejora se pasa al siguiente. | B-VND | B-VND, P-VND, C-VND, U-VND, RVND |
| **Fin** | Mínimo local de todos los entornos, o la parada común si llega antes. | — | — |

**Tamaño de los entornos** (lista inicial de mayor a menor, zonas de 45, 60 y 75 ruedas):

| Entorno | Movimiento | Vecinos | Que pueden alterar la carga (semilla 100) |
|---|---|---|---|
| *N*₁ | Giro: cambiar la orientación de una rueda por una de las otras dos | 360 | 319 |
| *N*₂ | Intercambio de dos ruedas de la misma zona | 5 535 | 4 836 |
| *N*₃ | Inserción en otra posición de la misma zona (sin la posición contigua, que es un intercambio) | 10 716 | 10 046 |
| *N*₄ | Excepción: pasar una rueda a cualquier hueco de otra zona | 21 510 | 21 424 |

**Orden de los entornos: de menor a mayor.** Es el orden habitual del VND: los entornos pequeños se recorren enteros en pocas evaluaciones y los grandes solo se usan cuando los pequeños ya no mejoran. Coincide además con lo aprendido en el ajuste del ILS: el giro es el movimiento que más mejoras produce (el 70 % en la configuración final), y la excepción, el que menos.

**Por qué zonas.** Por el mismo motivo que en el ILS: los intercambios e inserciones que mezclan ruedas grandes y pequeñas al principio de la lista recolocan casi todo el camión y casi nunca mejoran. En el VND pesa todavía más, porque un entorno se recorre entero: sin zonas, el intercambio tendría 16 110 vecinos en lugar de 5 535. Con `jump` muy grande hay una sola zona, y los entornos son los movimientos comunes sin zonas.

**Primera mejora en orden aleatorio.** La regla práctica de la literatura recomienda la mejor mejora cuando la solución inicial es voraz, como la nuestra, pero con evaluaciones de cerca de 1 s no es viable: un solo paso de mejor mejora en *N*₁ cuesta unas 320 evaluaciones, así que el tope de 5 000 permitiría unos 15 pasos. Con primera mejora, el orden importa, y se recorre al azar para no favorecer ninguna parte de la lista. Los vecinos se recorren **sin repetir**: si se termina un entorno sin mejora, la solución es de verdad un mínimo local respecto a él. Esta es la diferencia con la búsqueda local del ILS, que prueba vecinos al azar (con repetición) y se detiene tras *K* fallos.

**Cambios inútiles.** Como en el diseño común, se saltan los vecinos que seguro dan la misma carga (`moves.is_neutral`). No gastan evaluación.

**Variantes del cambio de entorno.** Todas terminan cuando ningún entorno mejora la solución:

| Variante | Tras una mejora | Sin mejora |
|---|---|---|
| B-VND (`basico`) | vuelve a *N*₁ | pasa a *N*ₖ₊₁ |
| P-VND (`pipe`) | sigue en *N*ₖ | pasa a *N*ₖ₊₁ (circular) |
| C-VND (`ciclico`) | pasa a *N*ₖ₊₁ (circular) | pasa a *N*ₖ₊₁ (circular) |
| U-VND (`union`) | un único entorno, la unión de todos, recorrido en orden aleatorio | — |
| RVND (`aleatorio`) | vuelven a estar todos los entornos | se descarta *N*ₖ y se elige otro al azar entre los que quedan |

En P-VND y C-VND el recorrido es circular y terminan tras *k*ₘₐₓ entornos seguidos sin mejora, para que el resultado sea también un mínimo local de todos los entornos. El RVND es el de Penna, Subramanian y Ochi (2013).

**Interacción con la parada común.** El VND solo puede mejorar la mejor solución, así que el contador de la parada (500 evaluaciones sin mejora) cuenta las evaluaciones desde su último paso de mejora. Recorrer *N*₁ entero sin mejora cuesta unas 320 evaluaciones, y quedan unas 180 para buscar en *N*₂, que tiene unos 5 000 vecinos. Con el B-VND, lo normal será que la ejecución termine por la parada común mientras recorre *N*₂, sin llegar a *N*₃ ni a *N*₄. Si el VND llega a un mínimo local de todos sus entornos antes de la parada común, termina ahí (motivo de parada «fin del algoritmo»): el VND puro no tiene forma de salir de él. Por eso, el orden de los entornos y la variante son los parámetros principales del ajuste.

### Implementación

Código en `src/tire_loading/vnd.py` (función `vnd`, registrada en `scripts/tune.py` como `vnd`). Parámetros: `neighborhoods` (entornos en orden, separados por comas, de entre `orient`, `swap`, `insert` y `exception`), `variant` (`basico`, `pipe`, `ciclico`, `union` o `aleatorio`), `search` (`primera` o `mejor`) y `jump` (salto de volumen que separa los grupos, como en el ILS). Detalles que fija la implementación:

- **Límites de las zonas.** Forman parte de la solución, como en el ILS: la excepción los desplaza una posición.
- **Empates.** Un vecino igual de bueno no se acepta: el VND solo se mueve a soluciones estrictamente mejores.
- **Mejor mejora.** Con `search="mejor"` se evalúa el entorno entero; si la parada común llega a mitad del recorrido, la mejor solución ya la ha guardado el `Evaluator`.
- **Registro.** En `stats` de cada ejecución se guardan los grupos y los entornos, cuántas veces se exploró cada entorno (`exploraciones_<entorno>`) y cuántas se recorrió entero sin mejora (`agotados_<entorno>`), las evaluaciones y las mejoras por tipo de movimiento, los límites de las zonas de la solución actual y, si el VND termina por sí solo, `minimo_local_de_todos`.
- **Piezas reutilizables.** `neighborhood_moves` (todos los movimientos de un entorno), `apply_zone_move`, `explore` (un entorno, por primera o mejor mejora) y `change_neighborhoods` (el cambio de entorno de cada variante), que se puede usar como búsqueda local dentro de otra metaheurística (ILS + VND).

---

## 4. Ajuste de parámetros

Procedimiento común a las tres metaheurísticas:

- **20 semillas de ajuste (100–119)**, distintas de las de la comparación final (0–29), para no adaptar los algoritmos a las ejecuciones con las que se compararán.
- **Mismo criterio de parada que en la comparación final.**
- Cada configuración se compara con la de referencia de forma pareada (mediana de las diferencias y test de Wilcoxon, con corrección de Holm cuando hay varias comparaciones).
- Se anota aquí cada configuración probada, para que el esfuerzo de ajuste sea comparable entre algoritmos.

Los datos se guardan en `results/<algoritmo>/ajuste/` (ver `herramientas.md`) y se generan con `python scripts/tune.py run <algoritmo> <nombre> --set parámetro=valor`.

### ILS

Criterio de elección: una variante sustituye a la configuración de referencia si es significativamente mejor (Wilcoxon pareado, α = 0,05, con corrección de Holm por el número de variantes de la ronda). Si ninguna lo es, se desempata por regularidad: se elige la de mejor mediana y menor dispersión (rango intercuartílico), porque interesa obtener buenas soluciones de forma sistemática.

**Referencia** (*K* = 50, excepción 10 %, tramo de 10; `results/ils/ajuste/ils_base.csv`, semillas 100–119): media 72,40 %, mediana 72,35 %, desviación típica 0,67, rango intercuartílico 1,08, mínimo 71,32 %, máximo 73,54 %; 1 463 evaluaciones de media (mejor solución en la 963). La correlación entre el aprovechamiento inicial y el final es −0,29: el resultado no depende de la solución de partida.

**Ronda 1: *K*** (excepción 10 %, tramo de 10, semillas 100–119).

| Configuración | *K* | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Perturbaciones (media) | Mejores / peores semillas | Δ mediana vs base (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 50 | 72,40 | 0,67 | 72,35 | 1,08 | 71,32 | 73,54 | 1 463 | 11,2 | — | — | — | — |
| k25 | 25 | 72,58 | 0,58 | 72,43 | 0,67 | 71,83 | 73,99 | 1 813 | 33,4 | 12 / 8 | +0,10 | 0,39 | 0,72 |
| k100 | 100 | 72,21 | 0,44 | 72,12 | 0,67 | 71,48 | 73,10 | 1 503 | 5,2 | 9 / 10 | −0,04 | 0,36 | 0,72 |

Ninguna variante es significativamente distinta de la referencia. Por el desempate se elige **K = 25**: tiene la mejor mediana y la menor dispersión, además de la mejor media, el mejor peor caso y la mejor carga de la ronda (73,99 %). Hace tres veces más perturbaciones y gasta más evaluaciones (1 813 de media frente a 1 463), porque sigue encontrando mejoras durante más tiempo. **K = 25 pasa a ser la referencia** de las rondas siguientes (`results/ils/ajuste/ils_k25.csv`) y el valor por defecto de `ils_zonas`.

**Ronda 2: probabilidad de cada movimiento** (*K* = 25, tramo de 10, semillas 100–119; referencia *K* = 25). Fuera de la excepción, los movimientos se eligen con pesos (`w_swap`, `w_insert`, `w_orient`); en la referencia los tres pesan igual (30 % cada uno con la excepción al 10 %).

| Configuración | Excepción | Giro / intercambio / inserción | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Mejores / peores semillas | Δ mediana vs k25 (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| k25 | 10 % | 30 / 30 / 30 % | 72,58 | 0,58 | 72,43 | 0,67 | 71,83 | 73,99 | 1 813 | — | — | — | — |
| exc0 | 0 % | 33 / 33 / 33 % | 72,71 | 0,56 | 72,77 | 0,72 | 71,67 | 73,92 | 1 878 | 16 / 4 | +0,21 | 0,048 | 0,15 |
| exc20 | 20 % | 27 / 27 / 27 % | 72,30 | 0,66 | 72,42 | 0,63 | 70,92 | 73,75 | 1 424 | 10 / 10 | −0,04 | 0,31 | 0,31 |
| giro50 | 10 % | 50 / 20 / 20 % | 72,82 | 0,49 | 72,82 | 0,41 | 71,33 | 73,77 | 2 092 | 15 / 5 | +0,29 | 0,076 | 0,15 |

Ninguna variante es significativamente mejor tras la corrección de Holm. Por el desempate se elige **giro50**: mejor mediana y menor dispersión de la ronda, y también la mejor media. En la referencia, el giro producía el 51 % de las mejoras de la búsqueda local con el 30 % de los intentos; en giro50 produce el 70 % y la búsqueda sigue encontrando mejoras durante más tiempo (2 092 evaluaciones de media frente a 1 813). La excepción solo aporta el 6 % de las mejoras: subirla al 20 % empeora la media y adelanta la parada. 52 de las 60 ejecuciones de esta ronda se hicieron en otra máquina; los resultados no dependen de la máquina (se comprobó que una misma semilla da la misma solución), pero los tiempos no son comparables con los de otras rondas. **giro50 pasa a ser la referencia** (`results/ils/ajuste/ils_giro50.csv`) y el valor por defecto de `ils_zonas`.

**Ronda 3: combinaciones** (*K* = 25, tramo de 10, semillas 100–119; referencia giro50).

| Configuración | Excepción | Giro / intercambio / inserción | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Mejores / peores semillas | Δ mediana vs giro50 (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| giro50 | 10 % | 50 / 20 / 20 % | 72,82 | 0,49 | 72,82 | 0,41 | 71,33 | 73,77 | 2 092 | — | — | — | — |
| giro50_exc0 | 0 % | 50 / 25 / 25 % | 72,67 | 0,53 | 72,66 | 0,82 | 71,60 | 73,45 | 1 765 | 8 / 12 | −0,16 | 0,33 | 0,66 |
| giro70 | 10 % | 70 / 10 / 10 % | 72,91 | 0,55 | 72,96 | 0,99 | 72,04 | 73,90 | 1 527 | 11 / 9 | +0,11 | 0,57 | 0,66 |

Ninguna variante es significativamente distinta. Quitar la excepción, que en la ronda 2 apuntaba a mejorar, empeora cuando el giro ya es alto. giro70 tiene algo mejor la mediana pero más del doble de dispersión, y se estanca antes: con el giro al 70 %, el intercambio y la inserción casi dejan de aportar mejoras (10 % entre los dos). Como la diferencia de mediana es muy pequeña y el criterio prima la regularidad, **se mantiene giro50**.

**Ronda 4: largo del tramo** (*K* = 25, giro 50 %, excepción 10 %, semillas 100–119; referencia giro50, tramo de 10).

| Configuración | Tramo | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Perturbaciones (media) | Empates aceptados (media) | Mejores / peores semillas | Δ mediana vs giro50 (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| giro50 | 10 | 72,82 | 0,49 | 72,82 | 0,41 | 71,33 | 73,77 | 2 092 | 37,4 | 3,7 | — | — | — | — |
| tramo5 | 5 | 72,67 | 0,45 | 72,78 | 0,37 | 71,49 | 73,21 | 1 782 | 34,5 | 6,5 | 9 / 11 | −0,03 | 0,35 | 0,35 |
| tramo20 | 20 | 72,61 | 0,46 | 72,56 | 0,49 | 71,68 | 73,76 | 1 543 | 23,4 | 0,8 | 6 / 14 | −0,27 | 0,048 | 0,097 |

Ninguna variante es significativamente mejor; **se mantiene el tramo de 10**, que tiene la mejor mediana y la mejor media. Con 20 ruedas la perturbación aleja demasiado la solución: casi nunca vuelve a un óptimo igual de bueno (0,8 empates aceptados por ejecución) y empeora en 14 de las 20 semillas. Con 5, la búsqueda acepta muchos más empates y se mueve sobre todo entre soluciones equivalentes.

**Configuración final del ILS:** *K* = 25, excepción 10 %, giro 50 %, intercambio e inserción 20 % cada uno, tramo de 10 y grupos por saltos de volumen ×2 (los valores por defecto de `ils_zonas`). El salto de volumen no se ajustó: los dos saltos de los datos (×3,5 y ×2,0) destacan claramente sobre los demás (×1,5 como mucho), así que los grupos vienen dados por los propios datos. Esfuerzo de ajuste: 4 rondas, 9 configuraciones además de la base, 20 semillas cada una (200 ejecuciones).

### ILS: resultado final

Configuración final (valores por defecto de `ils_zonas`) con las semillas de la comparación (0–29) y la parada común; `results/ils/comparacion/ils_final.csv`, generado con `python scripts/tune.py run ils final --seeds 0 1 … 29 --folder comparacion`.

| Medida | Final (semillas 0–29) | Ajuste (giro50, semillas 100–119) |
|---|---|---|
| Media | 72,84 % | 72,82 % |
| Desviación típica | 0,48 | 0,49 |
| Mediana | 72,84 % | 72,82 % |
| Rango intercuartílico | 0,58 | 0,41 |
| Mínimo – máximo | 71,85 – 74,03 % | 71,33 – 73,77 % |
| Ruedas cargadas (media) | 140,8 (132–148) | 140,1 |
| Evaluaciones (media) | 1 676 (mejor solución en la 1 176) | 2 092 (en la 1 592) |

Las 30 ejecuciones son factibles y terminan por estancamiento; cada una tarda unos 35 minutos. El resultado con semillas nuevas coincide con el del ajuste (intervalo de confianza del 95 % de la media: 72,67–73,02 %), así que el ajuste no se adaptó a las semillas 100–119. Sobre la solución inicial de mayor a menor (68,57 % de media), el ILS gana 4,28 puntos. La mejor carga es la de la semilla 7, con un 74,03 % (`results/ils/comparacion/ils_final_mejor_semilla7_visor.json`).


### VND

Mismo procedimiento y criterio de elección que en el ILS: una variante sustituye a la de referencia si es significativamente mejor (Wilcoxon pareado, α = 0,05, con corrección de Holm); si ninguna lo es, se desempata por regularidad (mejor mediana y menor rango intercuartílico).

**Referencia** (B-VND, entornos giro → intercambio → inserción → excepción, primera mejora; `results/vnd/ajuste/vnd_base.csv`, semillas 100–119): media 72,18 %, mediana 72,29 %, desviación típica 0,57, rango intercuartílico 0,58, mínimo 70,77 %, máximo 73,01 %; 1 043 evaluaciones de media (mejor solución en la 543).

**Ronda 1: cambio de entorno** (mismos entornos y primera mejora, semillas 100–119).

| Configuración | Variante | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Mejores / peores semillas | Δ mediana vs base (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | B-VND | 72,18 | 0,57 | 72,29 | 0,58 | 70,77 | 73,01 | 1 043 | — | — | — | — |
| rvnd | RVND | 70,85 | 1,00 | 70,93 | 0,81 | 68,39 | 72,91 | 876 | 2 / 18 | −1,50 | 4,8·10⁻⁵ | 4,8·10⁻⁵ |
| union | U-VND | 70,67 | 1,06 | 70,69 | 1,12 | 68,32 | 72,21 | 1 090 | 1 / 19 | −1,34 | 5,7·10⁻⁶ | 1,1·10⁻⁵ |

Las dos variantes son **significativamente peores** que el B-VND, empeoran en casi todas las semillas y tienen casi el doble de dispersión. Las 60 ejecuciones son factibles y terminan por estancamiento.

El motivo está en el coste de cada entorno. En el B-VND, el giro encuentra una mejora cada unas 30 evaluaciones (28,2 mejoras en 838 evaluaciones por ejecución); los demás movimientos, una cada 50–100 evaluaciones como mucho. El RVND y el U-VND reparten las evaluaciones entre los cuatro entornos y gastan la mayoría en los grandes (inserción y excepción): mejoran más despacio y la parada común los detiene antes (876 y 1 090 evaluaciones, con la mejor solución en la 376 y la 590, frente a la 543 del B-VND con un resultado mucho mejor). Con evaluaciones caras, conviene agotar primero el entorno barato y productivo, que es justo lo que hace el B-VND.

El B-VND se comporta como se preveía en el diseño («Interacción con la parada común»): agota el entorno de giro 1,5 veces por ejecución, encuentra 0,5 mejoras por ejecución en el intercambio y la parada común lo detiene mientras recorre el segundo entorno; no llega a la inserción ni a la excepción. Sube de 68,54 % (solución inicial) a 72,18 %. Con las mismas semillas, el ILS (configuración giro50) queda 0,76 puntos por encima en mediana (p = 0,004): la perturbación del ILS le permite seguir mejorando cuando el VND, que solo puede bajar, se queda en un mínimo local.

**Se mantiene el B-VND** como referencia y valor por defecto de `vnd`. No se prueban P-VND ni C-VND: el P-VND solo se diferencia del B-VND tras una mejora en el segundo entorno (0,5 por ejecución), así que daría casi lo mismo, y el C-VND dejaría el giro tras cada mejora, como el RVND.

**Ronda 2: segundo entorno** (B-VND, primera mejora, semillas 100–119; referencia base). El giro se mantiene como primer entorno y se prueba qué movimiento usar cuando deja de mejorar: `n2ins` (giro → inserción → intercambio → excepción) y `n2exc` (giro → excepción → intercambio → inserción).

| Configuración | Segundo entorno | Media (%) | Desv. típ. | Mediana | Rango intercuartílico | Mín | Máx | Evaluaciones (media) | Mejores / peores / iguales | Δ mediana vs base (p.p.) | p (Wilcoxon) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | intercambio | 72,18 | 0,57 | 72,29 | 0,58 | 70,77 | 73,01 | 1 043 | — | — | — | — |
| n2ins | inserción | 72,25 | 0,67 | 72,31 | 0,57 | 70,77 | 73,89 | 1 067 | 2 / 4 / 14 | +0,00 | 0,60 | 1 |
| n2exc | excepción | 72,21 | 0,72 | 72,29 | 0,77 | 70,77 | 73,94 | 1 014 | 3 / 5 / 12 | +0,00 | 0,54 | 1 |

**Ninguna diferencia es significativa.** En 12–14 de las 20 semillas el resultado es idéntico al de la referencia: el giro hace casi todo el trabajo (unas 28,5 mejoras por ejecución en las tres configuraciones) y el segundo entorno solo aporta 0,45 mejoras por ejecución con la inserción y 0,4 con la excepción, frente a 0,5 del intercambio. Las pocas semillas que cambian lo hacen en los dos sentidos: la 105 gana casi 2 puntos con cualquiera de los dos órdenes, y otras pierden entre 0,1 y 0,9. Ninguna configuración llega al tercer entorno. Las 40 ejecuciones son factibles y terminan por estancamiento.

**Se mantiene la referencia** (giro → intercambio → inserción → excepción). La mediana es prácticamente la misma (72,31 % con `n2ins` frente a 72,29 %), así que el desempate por regularidad tampoco justifica el cambio: `n2ins` tiene un rango intercuartílico igual (0,57 frente a 0,58) pero más desviación típica, y `n2exc` es más disperso. Con la parada común, el resultado del VND lo decide casi por completo el primer entorno, y el orden de los demás apenas influye.

**Configuración final del VND** (valores por defecto de `vnd`): B-VND, entornos giro → intercambio → inserción → excepción, primera mejora en orden aleatorio, zonas de tamaño con `jump` = 2. Esfuerzo de ajuste: 2 rondas, 4 configuraciones además de la base, 20 semillas cada una (100 ejecuciones).

### VND: resultado final

Configuración final (valores por defecto de `vnd`) con las semillas de la comparación (0–29) y la parada común; `results/vnd/comparacion/vnd_final.csv`, generado con `python scripts/tune.py run vnd final --seeds 0 1 … 29 --folder comparacion`.

| Medida | Final (semillas 0–29) | Ajuste (base, semillas 100–119) |
|---|---|---|
| Media | 72,47 % | 72,18 % |
| Desviación típica | 0,74 | 0,57 |
| Mediana | 72,43 % | 72,29 % |
| Rango intercuartílico | 0,93 | 0,58 |
| Mínimo – máximo | 71,07 – 74,19 % | 70,77 – 73,01 % |
| Ruedas cargadas (media) | 143,3 (136–151) | 143,8 |
| Evaluaciones (media) | 1 286 (mejor solución en la 786) | 1 043 (en la 543) |

Las 30 ejecuciones son factibles y terminan por estancamiento; cada una tarda unos 47 minutos. El intervalo de confianza del 95 % de la media es 72,20–72,75 %, compatible con el resultado del ajuste. Sobre la solución inicial de mayor a menor (68,57 % de media), el VND gana 3,90 puntos.

El reparto del esfuerzo confirma lo visto en el ajuste: de media, 1 054 evaluaciones en el giro (31,0 mejoras, entorno agotado 1,9 veces por ejecución) y 231 en el intercambio (0,9 mejoras). Ninguna ejecución llega a la inserción ni a la excepción.

**Comparación con el ILS** (mismas semillas 0–29): el ILS queda por encima en mediana (72,84 % frente a 72,43 %; mediana de las diferencias −0,30 puntos para el VND, p = 0,023 en el test de Wilcoxon pareado) y es más regular (desviación típica 0,48 frente a 0,74). El VND gana en 10 semillas y pierde en 20. Es lo esperado: el VND termina en cuanto llega a un mínimo local de giro e intercambio, mientras que la perturbación del ILS le permite seguir mejorando (1 676 evaluaciones de media, con la mejor solución en la 1 176).

Aun así, **la mejor carga encontrada hasta ahora es del VND**: semilla 10, con un 74,19 % y 145 ruedas (`results/vnd/comparacion/vnd_final_mejor_semilla10_visor.json`), por encima del 74,03 % de la mejor del ILS (semilla 7). Con la misma semilla, el ILS llega al 73,96 %.

### Esfuerzo de ajuste

El enunciado pide que las metaheurísticas se ajusten con un esfuerzo comparable. Se cuentan las ejecuciones del ajuste de parámetros de cada algoritmo, con las semillas de ajuste (100–119); las 30 ejecuciones finales de cada uno (semillas 0–29) no forman parte del ajuste.

| | ILS | VND |
|---|---|---|
| Parámetros ajustados | 4: *K*, probabilidad de la excepción, peso del giro, largo del tramo | 2: cambio de entorno (variante), orden de los entornos |
| Rondas | 4 | 2 |
| Configuraciones (además de la referencia) | 9 | 4 |
| Configuraciones por parámetro ajustado | 2,25 | 2 |
| Ejecuciones (20 semillas por configuración) | 200 | 100 |

El ILS tiene el doble de ejecuciones porque tiene el doble de parámetros que ajustar; por parámetro, el esfuerzo es el mismo (unas dos variantes de cada uno). Los dos algoritmos siguieron el mismo procedimiento y el mismo criterio de elección (Wilcoxon pareado con corrección de Holm y, si ninguna variante es significativamente mejor, desempate por mediana y rango intercuartílico), y en los dos el ajuste terminó por la misma razón: en la última ronda ninguna variante mejoraba significativamente a la referencia.

