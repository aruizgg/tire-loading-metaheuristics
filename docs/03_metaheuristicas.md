# Metaheurísticas

## Representación común y decodificador

Las metaheurísticas no trabajan sobre $(s,u,x,y,z)$, sino sobre una **representación indirecta**:

- **Solución:** secuencia de pares (tipo, orientación) que respeta $n_k\le 15$.
- **Decodificador:** coloca cada rueda en la posición factible más profunda (mín. $x$, luego $z$, luego $y$) entre puntos candidatos; si no cabe, se descarta, lo que decide la **selección**.
- (R1)–(R4) se cumplen **por construcción** y la colocación por gravedad garantiza H6.
