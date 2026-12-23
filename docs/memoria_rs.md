# Estado del trabajo de RS

- Parte asignada: Recocido simulado (RS) dentro de la práctica en grupo (A: ILS, T: VND, Mynor: RS).
- Calibración con `notebooks/rs_resultados.ipynb` (semillas 100 a 105).
- Las 30 semillas finales se ejecutaron con `python scripts/tiempos.py --workers 6`, en el mismo ordenador que ILS y VND.
- Resultados en `docs/resultados_rs.md`.
- Presentación en `presentacion/` (carga_ruedas_v25, PDF y PPTX).
- Código subido al repositorio. Resultados de RS en `results/rs/`:
  - `ajuste_rs/`: calibración, incompleta (faltan T005_a925_L50 y T005_a856_L25).
  - `tiempos/`: ejecuciones finales, mismo ordenador que ILS y VND. Son las que usa la memoria.
  - `comparacion_v2/`: ejecuciones finales en otro ordenador (referencia).
  - `comparacion/`: ejecución antigua, superada.
- Pendiente de notebook: la celda del boxplot por grupos todavía usa `labels=`; en matplotlib ≥ 3.9 debe ser `tick_labels=`.
