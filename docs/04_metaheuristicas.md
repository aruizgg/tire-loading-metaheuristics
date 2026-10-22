# Metaheurísticas

Las tres metaheurísticas comparten la representación de las soluciones y el decodificador (ver `02_decodificador.md`), y se ejecutan dentro del marco común (ver `03_marco_experimental.md`). Una solución es una **lista con las 180 unidades del inventario**, cada una con su orientación; el decodificador B la convierte en una carga factible y decide qué ruedas caben. Por eso **no existen soluciones no factibles**: cualquier lista da una carga válida.
