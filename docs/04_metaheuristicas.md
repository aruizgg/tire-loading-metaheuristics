# Metaheurísticas

Las tres metaheurísticas comparten la representación de las soluciones y el decodificador (ver `02_decodificador.md`), y se ejecutan dentro del marco común (ver `03_marco_experimental.md`). Una solución es una **lista con las 180 unidades del inventario**, cada una con su orientación; el decodificador B la convierte en una carga factible y decide qué ruedas caben. Por eso **no existen soluciones no factibles**: cualquier lista da una carga válida.

---

## Iterated Local Search (ILS)

Código: `src/tire_loading/ils.py`.

### Idea

El ILS alterna dos fases:

1. **Búsqueda local** (explotación): a partir de una solución, prueba pequeños cambios y acepta los que mejoran, hasta llegar a un óptimo local.
2. **Perturbación** (exploración): aplica un cambio más grande al óptimo local para salir de él, y vuelve a aplicar la búsqueda local.

Un **criterio de aceptación** decide si el nuevo óptimo local sustituye al actual. El proceso se repite hasta agotar el presupuesto de evaluaciones.

```
s = búsqueda_local(solución_inicial)
repetir hasta agotar el presupuesto:
    s' = búsqueda_local(perturbación(s))
    si s' es mejor o igual que s:  s = s'
```

### Componentes

**Solución inicial.** Las 180 unidades ordenadas de mayor a menor volumen, con orientaciones aleatorias, que dependen de la semilla. En el estudio del decodificador este orden dio un aprovechamiento muy superior al de una lista aleatoria (~67,5 % frente a ~59 %), así que el ILS parte de una base razonable sin ser determinista.

**Búsqueda local: primera mejora con vecinos aleatorios.** Recorrer todos los vecinos es inviable: solo los intercambios de dos ruedas son unos 16 000, y cada evaluación cuesta del orden de 0,1 s. Por eso se prueban **vecinos elegidos al azar** y se acepta **el primero que mejora estrictamente**. La búsqueda local termina cuando se han probado *K* vecinos seguidos sin mejora (óptimo local aproximado).

**Movimientos (vecindarios).** Cada vecino se genera con uno de estos movimientos, elegido al azar según unos pesos:

| Movimiento | Qué hace | Por qué |
|---|---|---|
| Adelantar una descartada | Coge una rueda que no cupo y la mueve a una posición anterior de la lista | Específico del problema: actúa directamente sobre la **selección**, dando a una rueda descartada la oportunidad de entrar antes de que se llene el hueco |
| Reorientar | Cambia la orientación de una rueda | Actúa sobre la **orientación** |
| Intercambiar | Intercambia dos ruedas distintas de la lista | Cambia el **orden de colocación** y, con él, las posiciones |

Para saber qué ruedas se descartaron se recorre la lista junto con la carga resultante (`placed_flags` en `decoder.py`).

**Perturbación.** Se aplican *k* intercambios o cambios de orientación aleatorios a la vez. *k* es la fuerza de la perturbación: si es pequeña, la búsqueda local suele volver al mismo óptimo; si es grande, equivale a empezar de cero.

**Criterio de aceptación: mejor o igual.** El nuevo óptimo local sustituye al actual si su espacio vacío es menor o igual. Aceptar empates permite moverse entre cargas distintas con el mismo aprovechamiento. No se aceptan empeoramientos: en el ILS la exploración la aporta la perturbación. Esto lo diferencia del recocido simulado, que explora aceptando empeoramientos con cierta probabilidad.

**Exploración y explotación.**
- Explotación: la búsqueda local de primera mejora y el movimiento de adelantar ruedas descartadas.
- Exploración: la perturbación y la elección aleatoria de vecinos.

**Soluciones no factibles.** No se generan: el decodificador solo produce cargas factibles.

**Criterio de parada.** El presupuesto común de 500 evaluaciones, controlado por el marco.

**Parámetros.**

| Parámetro | Significado | Valor inicial |
|---|---|---|
| `max_fails` (*K*) | Vecinos seguidos sin mejora para terminar la búsqueda local | 20 |
| `strength` (*k*) | Cambios aleatorios de la perturbación | 5 |
| `w_insert`, `w_reorient`, `w_swap` | Probabilidad relativa de cada movimiento | 0,5 / 0,25 / 0,25 |

### Ajuste de parámetros

Procedimiento común a las tres metaheurísticas:

- **Semillas de ajuste 100–109**, distintas de las de la comparación final (0–29), para no adaptar los algoritmos a las ejecuciones con las que se compararán.
- **Mismo presupuesto que en la comparación final**: 500 evaluaciones.
- Cada configuración se ejecuta con las 10 semillas de ajuste y se compara con la de referencia de forma pareada (mediana de las diferencias y test de Wilcoxon).
- Se cambia **un aspecto cada vez** y se anota aquí cada configuración probada, para que el esfuerzo de ajuste sea comparable entre algoritmos.

Los datos están en `results/tuning/ils/` y se generan con `python scripts/tune.py run ils <nombre> --set parámetro=valor`.

**Referencia: búsqueda aleatoria** (sin parámetros, una sola ejecución): 64,25 % de aprovechamiento medio (desv. típ. 0,64).

| Configuración | Cambio respecto a la anterior | Aprov. medio (%) | Desv. típ. | Mín | Máx | Evaluación de la última mejora (media) | Conclusión |
|---|---|---|---|---|---|---|---|
| `base` | Versión inicial: *K* = 20, *k* = 5, pesos 0,5 / 0,25 / 0,25 | 70,01 | 0,67 | 68,72 | 70,76 | 290 | Supera a la búsqueda aleatoria en las 10 semillas (+5,8 p.p. de media; Wilcoxon p = 0,002). Mejora la solución inicial (67,85 %) en 2,2 p.p. |
