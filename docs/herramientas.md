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

Decodifica las mismas listas de ruedas con los decodificadores A, B y C y compara aprovechamiento, ruedas cargadas y tiempo, con tests estadísticos (Friedman y Wilcoxon). Hay dos escenarios: listas en orden aleatorio y listas ordenadas por volumen decreciente.

```
python scripts/compare_decoders.py              # 30 listas por escenario (tarda unos minutos)
python scripts/compare_decoders.py --seeds 3    # prueba rápida
```

| Opción | Por defecto | Significado |
|---|---|---|
| `--seeds` | 30 | Listas por escenario (semillas 0, 1, …) |
| `--workers` | 2 | Procesos en paralelo |

Escribe en `results/decoders/`: `runs.csv` (datos brutos), `summary.md` (tablas y tests), `utilization.png`, `time.png` y `best_A.json`, `best_B.json` y `best_C.json` (la mejor carga de cada uno, para abrir en el visor). El análisis está en `docs/02_decodificador.md`.

---

## Módulos (`src/tire_loading/`)

Para importarlos desde un script de `scripts/`, añade antes `src` al path, como hacen los scripts existentes.

| Módulo | Qué ofrece |
|---|---|
| `instance.py` | `load_instance()` lee `data/tires.json` y devuelve el camión y los 12 tipos (`width`, `diameter`, `radius`, `volume`, `units`). `type_by_code("R7")` busca un tipo por su código. |
| `geometry.py` | `Placement(tire, axis, center)` es una rueda colocada (`axis`: 0 = X, 1 = Y, 2 = Z). `half_extents()` devuelve las semiextensiones, `inside_truck()` comprueba la contención (R3), `overlap()` el no solapamiento exacto (R4) e `is_feasible()` la solución completa. `empty_volume()` y `utilization()` calculan la función objetivo. |
| `decoder.py` | `decode(instancia, secuencia, method="C")` convierte una lista de pares `(código, eje)` en una carga factible y apoyada; `method` puede ser `"A"`, `"B"` o `"C"`. `random_sequence(instancia, rng)` genera una lista aleatoria con todo el inventario. `support_gap()` comprueba que ninguna rueda flote. |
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

## Tests

```
python -m pytest
```

`tests/test_geometry.py` comprueba los volúmenes, la contención y la fórmula de no solapamiento, comparándola con muestreo aleatorio. Lanzadlos después de tocar `geometry.py`.
