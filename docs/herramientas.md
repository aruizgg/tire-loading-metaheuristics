# Herramientas del proyecto

Guía rápida de los scripts y módulos que ya están listos para usar. Si añades uno nuevo, apúntalo aquí con un ejemplo.

Todos los comandos se lanzan desde la raíz del repositorio, con el entorno virtual activado.

---

## Scripts

### `scripts/make_test_json.py`: comprobar origen y orientaciones

Genera `results/visor/test_orientation.json` con tres ruedas R12, una en cada orientación, colocadas en posiciones conocidas.

```
python scripts/make_test_json.py
```

**Para qué sirve:** comprobar en el visor dónde está el origen y cómo se dibuja cada orientación. Ya está verificado: el origen está en la esquina del suelo y las orientaciones son las de `docs/01_modelo.md`.

### `scripts/random_solution.py`: soluciones aleatorias factibles

Coloca ruedas al azar y solo acepta las que caben sin chocar (muestreo con rechazo). Antes de guardar, comprueba que la solución sea factible.

```
python scripts/random_solution.py --seed 42
python scripts/random_solution.py --seed 7 --mode touching --n 80
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--seed` | 42 | Semilla; la misma semilla genera siempre la misma solución |
| `--n` | 60 | Número máximo de ruedas a colocar |
| `--mode` | `random` | `random`: posiciones al azar. `touching`: cada rueda se pega a otra o a una pared (prueba los casos límite) |
| `--max-attempts` | 20000 | Intentos máximos antes de parar |
| `--out` | `results/visor/<modo>_seed<semilla>.json` | Fichero de salida |

**Para qué sirve:** validar en el visor la geometría (contención, no solapamiento, orientaciones y formato JSON). **No es un algoritmo de optimización:** las ruedas flotan y el aprovechamiento ronda el 15 %.

### `scripts/run_one.py`: una ejecución suelta

Ejecuta un algoritmo con una semilla y el criterio de parada común, muestra el progreso cada 100 evaluaciones y guarda el resultado en `results/<algoritmo>/pruebas/`.

```
python scripts/run_one.py ils --seed 100                                   # parámetros por defecto
python scripts/run_one.py ils --seed 100 --set max_fails=25 segment=20     # cambiando parámetros
python scripts/run_one.py ils --seed 100 --patience 50                     # parada más corta, para probar
python scripts/run_one.py vnd --seed 100 --set variant=aleatorio            # el VND, con orden aleatorio de entornos (RVND)
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--seed` | — | Semilla (obligatoria) |
| `--set` | — | Parámetros del algoritmo, como `nombre=valor` |
| `--patience` | 500 | X: evaluaciones seguidas sin mejora para parar |
| `--folder` | `pruebas` | Subcarpeta de `results/<algoritmo>/` |
| `--progress` | 100 | Mostrar el progreso cada N evaluaciones (0: nunca) |

**Para qué sirve:** ver cómo se comporta una configuración antes de lanzar el ajuste con 20 semillas. Los algoritmos disponibles son los registrados en `scripts/tune.py`.

### `scripts/tune.py`: ajuste de parámetros

Ejecuta una configuración de un algoritmo con las semillas de ajuste (100–119) y el criterio de parada común (500 evaluaciones seguidas sin mejora, con tope de 5 000), y guarda los resultados en `results/<algoritmo>/ajuste/<algoritmo>_<nombre>.csv` y la mejor carga de las 20 semillas, para el visor, en `<algoritmo>_<nombre>_mejor_semilla<s>_visor.json`. **Ojo con los nombres**: Windows no distingue mayúsculas de minúsculas, así que `K10` y `k10` serían el mismo archivo.

```
python scripts/tune.py run random base                             # parámetros por defecto
python scripts/tune.py run ils k25 --set max_fails=25              # cambiando un parámetro
python scripts/tune.py run vnd base --workers 10                    # el VND con sus valores por defecto
python scripts/tune.py runmany ils --config tramo5 segment=5 --config tramo20 segment=20 --workers 10   # varias a la vez
python scripts/tune.py summary ils --ref base                      # tabla comparativa (y <algoritmo>_ajuste_resumen.md)
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--set` | — | Parámetros del algoritmo, como `nombre=valor` |
| `--seeds` | 100 … 119 | Semillas |
| `--patience` | 500 | X: evaluaciones seguidas sin mejora para parar |
| `--workers` | 2 | Procesos en paralelo |
| `--config` (solo `runmany`) | — | Nombre de una configuración seguido de sus parámetros; se repite por cada configuración |
| `--max-evaluations` | 5000 | Tope de evaluaciones. Con `--patience` muy grande se convierte en un presupuesto fijo |
| `--folder` | `ajuste` | Subcarpeta de `results/<algoritmo>/` (también en `summary`) |
| `--stop-after` | — | Minutos tras los que no se empiezan ejecuciones nuevas (las que están en marcha terminan). Sirve para partir una ronda larga en tandas: se relanza el mismo comando y continúa donde lo dejó |

Cada ejecución tarda del orden de 15–35 minutos con un solo proceso (unos 40 de media con 10 en paralelo, porque se reparten el procesador), así que conviene usar tantos procesos como núcleos tenga el ordenador (`--workers`); el script muestra una línea por semilla al terminar. **Si el proceso se corta**, las semillas terminadas no se pierden: se guardan al momento en `<algoritmo>_<nombre>.partial.jsonl` y, al relanzar el mismo comando, se reutilizan y solo se ejecutan las que faltan. Con `runmany`, varias configuraciones comparten los mismos procesos, así que no quedan procesadores parados mientras terminan las últimas semillas de cada una; los resultados son idénticos a lanzarlas por separado. Para añadir un algoritmo (SA), regístralo en el diccionario `ALGORITHMS` del script.

---

## Carpeta `results/`

Una carpeta por algoritmo (`ils`, `sa`, `vnd`, `random`) y, dentro, una por tipo de prueba. El nombre de cada fichero dice a qué resultado pertenece: algoritmo, parámetros (`K` = `max_fails`, `tramo` = `segment`), criterio de parada (`X`) y semilla.

```
results/
  <algoritmo>/
    pruebas/       ejecuciones sueltas (run_one.py)
                     ils_K50_tramo10_X500_semilla100.json         registro completo
                     ils_K50_tramo10_X500_semilla100_visor.json   mejor carga, para el visor
    ajuste/        ajuste de parámetros (tune.py)
                     ils_base.csv                                 una fila por semilla
                     ils_base_mejor_semilla107_visor.json         mejor carga de la configuración
                     ils_ajuste_resumen.md                        tabla comparativa
    comparacion/   ejecuciones de la comparación final (semillas 0-29)
  visor/           comprobaciones de la geometría en el visor (make_test_json.py, random_solution.py)
```

Los ficheros `_visor.json` tienen el formato del enunciado y se abren directamente en el visor. El registro completo (`rec.save`) incluye además los datos del apartado 10, los parámetros, los contadores del algoritmo, la curva de convergencia y la mejor lista de ruedas, con la que se puede reproducir la carga exacta.

---

## Módulos (`src/tire_loading/`)

Para importarlos desde un script de `scripts/`, añade antes `src` al path, como hacen los scripts existentes.

| Módulo | Qué ofrece |
|---|---|
| `instance.py` | `load_instance()` lee `data/tires.json` y devuelve el camión y los 12 tipos (`width`, `diameter`, `radius`, `volume`, `units`). `type_by_code("R7")` busca un tipo por su código. |
| `geometry.py` | `Placement(tire, axis, center)` es una rueda colocada (`axis`: 0 = X, 1 = Y, 2 = Z). `half_extents()` devuelve las semiextensiones, `inside_truck()` comprueba la contención (R3), `overlap()` el no solapamiento exacto (R4) e `is_feasible()` la solución completa. `empty_volume()` y `utilization()` calculan la función objetivo. |
| `decoder.py` | `decode(instancia, secuencia)` convierte una lista de pares `(código, eje)` en una carga factible y apoyada (puntos extremos + tangentes, gravedad, regla del fondo, una sola pasada; ver `02_decodificador.md`). `Decoder(instancia)` hace lo mismo con `.decode(secuencia)`, pero reutiliza el principio de listas ya decodificadas: mismo resultado y más rápido cuando se decodifican listas parecidas (es el que usa el `Evaluator`). `random_sequence(instancia, rng)` genera una lista aleatoria con todo el inventario. **`initial_sequence(instancia, rng)` es la solución inicial común de las tres metaheurísticas**: esa lista ordenada por volumen de mayor a menor, con las orientaciones al azar. `placed_flags(secuencia, carga)` indica qué ruedas de la lista se cargaron. `support_gap()` comprueba que ninguna rueda flote. |
| `moves.py` | Movimientos comunes a las tres metaheurísticas (`04_metaheuristicas.md`). `random_neighbor(lista, cargadas, rng)` devuelve un vecino al azar y el movimiento que lo genera (`Move(kind, i, j)`): intercambio, inserción o cambio de orientación con probabilidad 1/3, o el que se indique con `kind="swap"`, `"insert"` u `"orient"`. Descarta los cambios que seguro no alteran la carga (`is_neutral`). `cargadas` sale de `placed_flags(lista, carga)`. También `swap`, `insert`, `reorient` y `apply_move` para aplicar un movimiento concreto. |
| `framework.py` | Marco común de las metaheurísticas. `Evaluator(instancia, patience=500, max_evaluations=5000)` evalúa soluciones con `evaluate(secuencia)`, cuenta las evaluaciones, lanza `StopSearch` cuando pasan `patience` evaluaciones seguidas sin mejora (o al llegar al tope) y guarda la mejor solución (`best`), la evaluación y el tiempo en que se encontró (`last_improvement`, `time_to_best`) y la curva de convergencia (`history`: evaluación, aprovechamiento y segundos de cada mejora). `run_algorithm(nombre, algoritmo, instancia, seed, patience=500, **parámetros)` ejecuta un algoritmo y devuelve un `RunRecord` con los datos del apartado 10 (`to_row()` para el CSV, `save()` para guardar la ejecución completa). `full_inventory()` lista las 180 unidades. |
| `random_search.py` | Búsqueda aleatoria: ejemplo mínimo de algoritmo para el marco y línea base de comparación. |
| `ils_zonas.py` | **El ILS** (`04_metaheuristicas.md`, apartado 2), registrado en `scripts/tune.py` como `ils`: `ils_zonas(ev, rng, max_fails=25, segment=10, p_exception=0.1, jump=2.0, w_swap=1.0, w_insert=1.0, w_orient=2.5)`, con `max_fails` = *K* (vecinos seguidos sin mejora con los que termina la búsqueda local), `segment` = ruedas del tramo que baraja la perturbación, `p_exception` = probabilidad del movimiento que pasa una rueda a otra zona y `jump` = salto de volumen que separa los grupos de tamaño y `w_swap`, `w_insert`, `w_orient` = pesos relativos del intercambio, la inserción y el giro cuando no toca la excepción (por defecto, giro 50 % e intercambio e inserción 20 % cada uno; un peso 0 quita ese movimiento). Piezas: `size_groups`, `random_zone_move`, `local_search_zones` y `perturb_zones`. |
| `vnd.py` | **El VND** (`04_metaheuristicas.md`, apartado 3), registrado en `scripts/tune.py` como `vnd`: `vnd(ev, rng, neighborhoods="orient,swap,insert,exception", variant="basico", search="primera", jump=2.0)`, con `neighborhoods` = entornos en orden (giro, intercambio e inserción dentro de la zona, y excepción), `variant` = cambio de entorno (`basico`, `pipe`, `ciclico`, `union` o `aleatorio` = RVND), `search` = primera o mejor mejora y `jump` = salto de volumen de los grupos de tamaño, como en el ILS. Piezas: `neighborhood_moves`, `apply_zone_move`, `explore` y `change_neighborhoods`. |
| `ils.py` | Versión del ILS sin zonas (descartada; no está registrada en `tune.py`). `ils_zonas` reutiliza de aquí `is_better` e `is_not_worse`. |
| `io_json.py` | `save_solution(ruta, nombre, placements)` y `load_solution(ruta, instancia)` leen y escriben el formato JSON del enunciado. `ORIGIN_OFFSET` permite cambiar el origen. |

**Ejemplo:**

```python
from tire_loading.instance import load_instance
from tire_loading.geometry import Placement, half_extents, is_feasible, utilization
from tire_loading.io_json import save_solution

inst = load_instance()
r12 = inst.type_by_code("R12")
e = half_extents(r12, 2)                      # R12 tumbada
p = Placement(r12, 2, (e[0], e[1], e[2]))     # en la esquina del suelo
print(is_feasible([p], inst.truck), utilization([p], inst.truck))
save_solution("results/ejemplo.json", "ejemplo", [p])
```

---

## Cómo escribir una metaheurística

Cada metaheurística es una función que recibe el `Evaluator`, un generador aleatorio y sus parámetros. Solo puede evaluar soluciones con `ev.evaluate()`, así que todas usan el mismo decodificador, la misma función objetivo y el mismo criterio de parada. No hace falta que controle cuándo parar: cuando se cumple el criterio (X evaluaciones seguidas sin mejora, o el tope), `evaluate` lanza una excepción y el marco termina la ejecución.

```python
# src/tire_loading/mi_algoritmo.py
import random
from .decoder import initial_sequence
from .framework import Evaluator

def mi_algoritmo(ev: Evaluator, rng: random.Random, parametro: float = 0.5) -> None:
    sol = initial_sequence(ev.instance, rng)   # solución inicial común: lista de (código, eje)
    res = ev.evaluate(sol)                 # res.utilization, res.empty_volume, res.placements
    while True:
        vecino = ...
        res_v = ev.evaluate(vecino)
        ...
```

Para ejecutarla:

```python
from tire_loading.instance import load_instance
from tire_loading.framework import run_algorithm
from tire_loading.mi_algoritmo import mi_algoritmo

rec = run_algorithm("Mi algoritmo", mi_algoritmo, load_instance(), seed=0, parametro=0.3)
print(rec.utilization, rec.evaluations, rec.time_s)
rec.save("results/prueba.json")
```

`src/tire_loading/random_search.py` es un ejemplo completo de cuatro líneas.

**Ojo con el tiempo:** cada evaluación tarda del orden de 1 s (algo menos si la lista se parece a otras evaluadas justo antes, gracias a la caché del decodificador). Para pruebas, usad un `patience` pequeño (20-50 evaluaciones).

---

## Tests

```
python -m pytest
```

`tests/test_geometry.py` comprueba los volúmenes, la contención y la fórmula de no solapamiento, comparándola con muestreo aleatorio. `tests/test_decoder.py` comprueba que las cargas son factibles y están apoyadas, que se respeta la orientación de la lista y que la caché no cambia el resultado. `tests/test_framework.py` comprueba el criterio de parada y la reproducibilidad. Lanzadlos después de tocar el código común.
