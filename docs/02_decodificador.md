# Decodificador

## 1. Para qué sirve

Las metaheurísticas no trabajan con coordenadas, sino con una **lista ordenada de ruedas**, cada una con su orientación:

```
[("R12", 2), ("R12", 1), ("R9", 0), ("R3", 2), ...]     # (tipo, eje: 0 = X, 1 = Y, 2 = Z)
```

La lista contiene las 180 unidades del inventario. El **decodificador** la recorre en orden y coloca cada rueda en el camión; si una rueda no cabe, se queda fuera. El resultado es una carga con posiciones reales, de la que se calcula la función objetivo.

Ventajas de esta separación:

- **Toda carga generada es factible** (contención R3 y no solapamiento R4), así que no hacen falta reparaciones ni penalizaciones.
- **Ninguna rueda flota** (hipótesis H6): cada rueda cae hasta apoyarse en el suelo o en otra rueda.
- **Las tres metaheurísticas comparten el decodificador**, así que resuelven exactamente el mismo problema.

**Reparto de papeles.** La lista decide el **orden** en que se intentan colocar las ruedas y la **orientación** de cada una y, a través de ambos, **qué ruedas entran**. El decodificador solo decide **dónde** va cada rueda, con una regla fija y determinista: no cambia orientaciones ni reordena la lista. Así, todo lo que se optimiza está en la lista, que es lo que modifican las metaheurísticas.

El código está en `src/tire_loading/decoder.py`.

## 2. Cómo coloca cada rueda

Coordenadas: **x** va del fondo del camión a la puerta, **y** de un lateral al otro y **z** del suelo al techo.

Para cada rueda de la lista, en orden:

1. **Inventario.** Si ya se han colocado todas las unidades de su tipo, se salta.
2. **Posiciones candidatas**, de dos clases:
   - **Puntos extremos.** El decodificador ve cada rueda colocada como su caja envolvente. Las candidatas son la esquina del camión (fondo, abajo, pegada al lateral) y, por cada rueda colocada, los puntos justo **delante**, **al lado** y **encima** de su caja. Cada punto se repite también bajado al suelo y llevado contra la pared lateral.
   - **Puntos tangentes.** Para las ruedas colocadas con el mismo eje que la nueva (en el plano perpendicular a ese eje todas son círculos), las posiciones en las que la nueva **toca a dos de ellas a la vez** (intersección de circunferencias) o **a una de ellas y a una pared o al suelo**. A lo largo del eje, la rueda se alinea con la cara de sus vecinas o con la pared. Son las posiciones de encaje en panal, que las cajas envolventes no ven.
3. **Descarte** de las candidatas que chocan con alguna rueda o se salen del camión.
4. **Gravedad.** Cada candidata cae en vertical hasta apoyarse en el suelo o en otra rueda.
5. **Elección.** Entre las candidatas válidas, la **más al fondo** (menor x); si hay empate, la **más baja** (menor z); si sigue habiéndolo, la **más pegada al lateral** (menor y).
6. Si no queda ninguna candidata válida, la rueda **se queda fuera**.

```
puntos extremos (cajas)              puntos tangentes (círculos)
      ___     ___                          ___   ___
     /   \   /   \                        / ● \ / ● \       ← encaja en el valle
    |  ●  | |  ●  |                       \___/ \___/
     \___/   \___/                       / ● \ / ● \ / ● \
    [caja ] [caja ]                      \___/ \___/ \___/
```

Las distancias que puede caer una rueda y las colisiones se calculan **de forma exacta** a partir de la condición R4 (`required_separation`), sin aproximaciones. Antes de aceptar una posición se comprueba con las funciones de referencia de `geometry.py`, de modo que las cargas son factibles también frente a errores de redondeo.

## 3. Decisiones de diseño

| Aspecto | Decisión | Motivo |
|---|---|---|
| Posiciones candidatas | Puntos extremos + tangentes | Los puntos extremos solo colocan las ruedas en cuadrícula; las tangentes aprovechan el hueco curvo entre ruedas, que es donde se pierde más espacio con cilindros. Probar posiciones en una rejilla regular sería mucho más lento y menos preciso. |
| Gravedad | Sí | Garantiza la hipótesis H6 (ninguna rueda flota). |
| Regla de elección | Fondo, después abajo, después lateral | Llena el camión de forma ordenada, del fondo a la puerta, y deja menos huecos inservibles que las reglas de «mejor ajuste» (más contactos, menor hueco alrededor), que eligen bien cada rueda por separado pero no tienen en cuenta las que vienen después. Además, las últimas ruedas de la lista quedan cerca de la puerta, así que los cambios al final de la lista solo afectan a esa zona. |
| Orientación | Solo la de la lista | La orientación es una decisión de la metaheurística, no del decodificador. |
| Ruedas que no caben | Se quedan fuera, sin segunda pasada | Una segunda pasada no permite llegar a ninguna carga nueva: una rueda que no cabe no influye en las siguientes, así que moverla al final de la lista da exactamente el mismo resultado que reintentarla al final. Esa lista está a un solo movimiento (una inserción), de modo que la metaheurística puede encontrarla por sí misma. |

## 4. Propiedad importante para las metaheurísticas

La carga tras las *k* primeras ruedas de la lista **solo depende de esas *k* ruedas**. Por tanto, un cambio en la posición *i* de la lista deja intacta la carga de las ruedas anteriores y solo recoloca las posteriores:

```
lista:  [ r1  r2  r3 … r60 … r120 … r170  r180 ]
          ↑                              ↑
   cambio aquí: se recoloca     cambio aquí: solo cambian
   casi todo el camión          las últimas ruedas
```

Los cambios al principio de la lista reorganizan el camión entero y los del final son retoques en la zona de la puerta. Esta propiedad se tiene en cuenta al diseñar los movimientos y la perturbación (`04_metaheuristicas.md`) y permite acelerar las evaluaciones con una caché (`03_marco_experimental.md`, apartado 8).
