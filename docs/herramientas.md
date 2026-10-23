# Herramientas del proyecto

Guía rápida de los scripts y módulos que ya están listos para usar. Si añades uno nuevo, apúntalo aquí con un ejemplo.

Todos los comandos se lanzan desde la raíz del repositorio, con el entorno virtual activado.

---

## Scripts

### `scripts/make_test_json.py`: comprobar origen y orientaciones

Genera `results/test_orientation.json` con tres ruedas R12, una en cada orientación, colocadas en posiciones conocidas.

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
| `--out` | `results/<modo>_seed<semilla>.json` | Fichero de salida |

**Para qué sirve:** validar en el visor la geometría (contención, no solapamiento, orientaciones y formato JSON). **No es un algoritmo de optimización:** las ruedas flotan y el aprovechamiento ronda el 15 %.

### `scripts/compare_decoders.py`: comparar los decodificadores

Decodifica las mismas listas de ruedas con varios decodificadores (por defecto A, B y C; se eligen con `--methods`, y `--out` indica la carpeta de resultados) y compara aprovechamiento, ruedas cargadas y tiempo, con tests estadísticos (Friedman y Wilcoxon). Hay dos escenarios: listas en orden aleatorio y listas ordenadas por volumen decreciente.

```
python scripts/compare_decoders.py              # 30 listas por escenario (tarda unos minutos)
python scripts/compare_decoders.py --seeds 3    # prueba rápida
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--seeds` | 30 | Listas por escenario (semillas 0, 1, …) |
| `--workers` | 2 | Procesos en paralelo |

Escribe en `results/decoders/`: `runs.csv` (datos brutos), `summary.md` (tablas y tests), `utilization.png`, `time.png` y `best_A.json`, `best_B.json` y `best_C.json` (la mejor carga de cada uno, para abrir en el visor). El análisis está en `docs/02_decodificador.md`.

### `scripts/tune.py`: ajuste de parámetros

Ejecuta una configuración de un algoritmo con las semillas de ajuste (100–119) y el criterio de parada común (500 evaluaciones seguidas sin mejora, con tope de 5 000), y guarda los resultados en `results/tuning/<algoritmo>/<nombre>.csv` y la mejor carga en `<nombre>_best.json`. **Ojo con los nombres**: Windows no distingue mayúsculas de minúsculas, así que `K10` y `k10` serían el mismo archivo.

```
python scripts/tune.py run ils base                                # parámetros por defecto
python scripts/tune.py run ils k20 --set strength=20               # cambiando un parámetro
python scripts/tune.py summary ils --ref base                      # tabla comparativa (y summary.md)
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--set` | — | Parámetros del algoritmo, como `nombre=valor` |
| `--seeds` | 100 … 119 | Semillas |
| `--patience` | 500 | X: evaluaciones seguidas sin mejora para parar |
| `--workers` | 2 | Procesos en paralelo |

Cada configuración tarda entre 30 y 60 minutos con 2 procesos (depende de cuándo se estanque cada ejecución); el script muestra una línea por semilla al terminar. **Si el proceso se corta**, las semillas terminadas no se pierden: se guardan al momento en `<nombre>.partial.jsonl` y, al relanzar el mismo comando, se reutilizan y solo se ejecutan las que faltan. Para añadir un algoritmo (SA, VND), regístralo en el diccionario `ALGORITHMS` del script.

---

## Módulos (`src/tire_loading/`)

Para importarlos desde un script de `scripts/`, añade antes `src` al path, como hacen los scripts existentes.

| Módulo | Qué ofrece |
|---|---|
| `instance.py` | `load_instance()` lee `data/tires.json` y devuelve el camión y los 12 tipos (`width`, `diameter`, `radius`, `volume`, `units`). `type_by_code("R7")` busca un tipo por su código. |
| `geometry.py` | `Placement(tire, axis, center)` es una rueda colocada (`axis`: 0 = X, 1 = Y, 2 = Z). `half_extents()` devuelve las semiextensiones, `inside_truck()` comprueba la contención (R3), `overlap()` el no solapamiento exacto (R4) e `is_feasible()` la solución completa. `empty_volume()` y `utilization()` calculan la función objetivo. |
| `decoder.py` | `decode(instancia, secuencia, method="B")` convierte una lista de pares `(código, eje)` en una carga factible y apoyada; `method` puede ser `"A"`, `"B"`, `"C"`, `"T"` (B con posiciones tangentes; apartado 8 de `02_decodificador.md`), `"TC"` (T con compactación horizontal; apartado 9) o `"T2"` (T con segunda pasada de relleno al construir la carga; apartado 10). `"T2K"`, `"T2L"`, `"T2A"`, `"T2G"` y `"T2H"` son T2 con otras reglas de elección de la posición (contactos, lo más bajo en la zona ocupada, capas, menor crecimiento y menor hueco), descartadas en el apartado 11. `Decoder(instancia, method="B")` hace lo mismo con `.decode(secuencia)`, pero reutiliza el principio de listas ya decodificadas: mismo resultado y mucho más rápido cuando se decodifican listas parecidas (es el que usa el `Evaluator`). `random_sequence(instancia, rng)` genera una lista aleatoria con todo el inventario. `support_gap()` comprueba que ninguna rueda flote. `placed_flags(secuencia, carga)` indica qué ruedas de la lista se cargaron. **Posiciones fijadas:** una rueda puede escribirse como `(código, eje, (x, y, z))` y entonces se queda en esa posición; `Decoder.decode_detailed()` devuelve también el centro de cada rueda de la lista y `anchor_sequence()` fija las posiciones de una carga (ver apartado 7 de `02_decodificador.md`). |
| `framework.py` | Marco común de las metaheurísticas. `Evaluator(instancia, patience=500, max_evaluations=5000, anchor=False)` (con `anchor=True` cada solución evaluada se devuelve con las posiciones de sus ruedas fijadas) evalúa soluciones con `evaluate(secuencia)`, cuenta las evaluaciones, lanza `StopSearch` cuando pasan `patience` evaluaciones seguidas sin mejora (o al llegar al tope) y guarda la mejor solución (`best`), la evaluación y el tiempo en que se encontró (`last_improvement`, `time_to_best`) y la curva de convergencia (`history`: evaluación, aprovechamiento y segundos de cada mejora). `run_algorithm(nombre, algoritmo, instancia, seed, patience=500, **parámetros)` ejecuta un algoritmo y devuelve un `RunRecord` con los datos del apartado 10 (`to_row()` para el CSV, `save()` para guardar la ejecución completa). `full_inventory()` lista las 180 unidades. |
| `moves.py` | Movimientos de sacar y rellenar sobre soluciones con posiciones fijadas: `remove_one(secuencia, rng)` saca una rueda cargada; `remove_zone(secuencia, rng, size)` saca una zona de `size` ruedas vecinas. Requieren `Evaluator(..., anchor=True)`. |
| `ils.py` | Iterated Local Search con sacar y rellenar: `ils(ev, rng, max_fails=100, strength=5)`; necesita `Evaluator(..., anchor=True)`. Anota en `ev.stats` las perturbaciones realizadas y aceptadas. Diseño en `04_metaheuristicas.md`. |
| `random_search.py` | Búsqueda aleatoria: ejemplo mínimo de algoritmo para el marco y línea base de comparación. |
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
from .framework import Evaluator

def mi_algoritmo(ev: Evaluator, rng: random.Random, parametro: float = 0.5) -> None:
    sol = ...                              # lista de (código, eje)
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

**Ojo con el tiempo:** cada evaluación tarda del orden de 0,1-0,2 s (menos si la lista se parece a otras evaluadas justo antes, gracias a la caché del decodificador). Para pruebas, usad un `patience` pequeño (20-50 evaluaciones).

---

## Tests

```
python -m pytest
```

`tests/test_geometry.py` comprueba los volúmenes, la contención y la fórmula de no solapamiento, comparándola con muestreo aleatorio. Lanzadlos después de tocar `geometry.py`.
