# Modelización matemática

## 1. Hipótesis

| | Hipótesis | Justificación |
|---|---|---|
| H1 | Cada rueda es un **cilindro sólido** de diámetro $D_k$ y altura $w_k$ (anchura del neumático). | Son los únicos datos geométricos del enunciado. |
| H2 | No se aprovecha el hueco interior para anidar ruedas. | No se dispone del diámetro interior y el formato JSON no permite representarlo. |
| H3 | Solo 3 orientaciones: eje del cilindro paralelo a X, Y o Z. | Coinciden con `parallel_to_end`, `parallel_to_side` y `flat`. |
| H4 | Sólidos rígidos y posiciones continuas; tolerancia numérica $\varepsilon = 10^{-9}$ m. | Sin deformación ni compresión. La tolerancia absorbe los errores de redondeo en coma flotante (~$10^{-15}$ m) y es despreciable frente a la precisión de los datos (0,1 mm). |
| H5 | Espacio útil = prisma $[0,L]\times[0,W]\times[0,H]$ con origen en la esquina del suelo. | El enunciado deja el origen al software de visualización. |
| H6 | La estabilidad no es restricción del modelo, pero la garantiza el decodificador (colocación por gravedad). | Evita soluciones con ruedas "flotando". |

### Orientaciones

| JSON | Eje del cilindro | Flanco paralelo a | Extensión (X, Y, Z) |
|---|---|---|---|
| `flat` | Z | suelo | $(D, D, w)$ |
| `parallel_to_end` | X | pared del fondo / puertas | $(w, D, D)$ |
| `parallel_to_side` | Y | paredes laterales | $(D, w, D)$ |

## 2. Conjuntos y parámetros

- $K=\{1,\dots,12\}$ tipos de rueda, con anchura $w_k$, radio $r_k=D_k/2$, unidades $n_k=15$.
- $I=\{1,\dots,180\}$ unidades individuales; $k(i)$ es el tipo de la unidad $i$.
- $O=\{X,Y,Z\}$ orientaciones (eje del cilindro).
- $L=13{,}62$, $W=2{,}48$, $H=2{,}65$ m; $LWH = 89{,}51$ m³.
- Volumen de un tipo: $V_k=\pi r_k^2 w_k$.
- Semiextensión $e^{d}_{k,o}$: ver apartado 2.1.

| Tipo | R1 | R2 | R3 | R4 | R5 | R6 | R7 | R8 | R9 | R10 | R11 | R12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| $V_k$ (m³) | 0,045 | 0,062 | 0,064 | 0,098 | 0,094 | 0,198 | 0,254 | 0,286 | 0,347 | 1,209 | 1,866 | 2,368 |

El volumen total del inventario es **103,35 m³ (115 % del camión)**: no cabe todo, así que la selección es una decisión real. R10–R12 suponen el 79 % de ese volumen.

### 2.1. Semiextensión

Las coordenadas de una rueda se refieren a su **centro**, pero para comprobar que no se sale del camión ni choca con otra hacen falta sus **bordes**. La **semiextensión** es la distancia del centro al borde en una dirección, es decir, la mitad de lo que ocupa la rueda en esa dirección:

$$\text{borde inferior} = \text{centro} - \text{semiextensión}, \qquad \text{borde superior} = \text{centro} + \text{semiextensión}$$

Una rueda no ocupa lo mismo en todas las direcciones: **a lo largo de su eje ocupa su anchura $w_k$**, y **en las otras dos direcciones ocupa su diámetro $D_k$**. Por tanto, la semiextensión de una rueda de tipo $k$ con orientación $o$ en la dirección $d\in\{x,y,z\}$ es:

$$e^{d}_{k,o}=\begin{cases} w_k/2 & \text{si } d \text{ es la dirección del eje } (d=o)\\ r_k & \text{en otro caso}\end{cases}$$

**Ejemplo (R1: $w=0{,}165$ m, $D=0{,}5866$ m, $r=0{,}2933$ m):**

| Orientación | Eje | $e^x$ | $e^y$ | $e^z$ |
|---|---|---|---|---|
| `flat` | Z | 0,2933 | 0,2933 | **0,0825** |
| `parallel_to_end` | X | **0,0825** | 0,2933 | 0,2933 |
| `parallel_to_side` | Y | 0,2933 | **0,0825** | 0,2933 |

Si una R1 tumbada (`flat`) tiene su centro en $x=1$, en el eje X ocupa el intervalo $[1-0{,}2933,\ 1+0{,}2933]=[0{,}7067,\ 1{,}2933]$. Y para no atravesar el suelo su centro debe estar a una altura $z\ge 0{,}0825$.

La semiextensión se usa en la restricción de contención (R3): que los bordes no se salgan del camión equivale a $e \le \text{centro} \le \text{dimensión} - e$ en cada eje.

## 3. Variables de decisión

- $s_i\in\{0,1\}$: 1 si se carga la unidad $i$ (**selección**).
- $u_{io}\in\{0,1\}$: 1 si la unidad $i$ tiene orientación $o$ (**orientación**).
- $(x_i,y_i,z_i)\in\mathbb{R}^3$: centro geométrico del cilindro (**posicionamiento**).

**Semiextensión efectiva.** Para la rueda concreta $i$, su semiextensión depende de la orientación elegida:

$$E^{d}_i=\sum_{o\in O}u_{io}\,e^{d}_{k(i),o}$$

Como exactamente una $u_{io}$ vale 1 (restricción R1), el sumatorio se queda solo con el término de la orientación elegida: es una forma de "escoger la fila" de la tabla del apartado 2.1. Por ejemplo, si la rueda $i$ es una R1 tumbada ($u_{i,Z}=1$), entonces $E^z_i = 0{,}0825$.

## 4. Función objetivo

Espacio vacío = volumen del camión no ocupado por los cilindros cargados:

$$\min\; V_{\text{vacío}} = LWH-\sum_{i\in I}s_i V_{k(i)} \quad\Longleftrightarrow\quad \max\; U=\frac{\sum_i s_iV_{k(i)}}{LWH}$$

Importa el volumen, no el número de ruedas: una R12 equivale a 53 R1.

## 5. Restricciones

**(R1) Orientación única:** $\sum_{o}u_{io}=s_i \quad \forall i$.

Si la rueda se carga (sᵢ = 1), exactamente una orientación vale 1. Si no se carga (sᵢ = 0), las tres valen 0. Así evitamos dos absurdos: una rueda cargada sin orientación y una rueda con dos orientaciones a la vez.

**(R2) Inventario y ruptura de simetrías:** una variable por unidad física; dentro de cada tipo, $s_{k,j}\ge s_{k,j+1}$.

El límite de 15 unidades por tipo ya se cumple solo, porque hemos creado exactamente 15 variables por tipo.

**(R3) Contención** (para $s_i=1$):
$E^x_i\le x_i\le L-E^x_i,\quad E^y_i\le y_i\le W-E^y_i,\quad E^z_i\le z_i\le H-E^z_i$.

**(R4) No solapamiento.** Dos ruedas cargadas no pueden ocupar el mismo espacio (tocarse sí está permitido). Llamamos $\Delta x, \Delta y, \Delta z$ a la distancia entre los centros de las ruedas $i$ y $j$ en cada eje. La condición depende de si las dos ruedas tienen la misma orientación o no.

**Caso 1: misma orientación.** Por ejemplo, dos ruedas tumbadas (`flat`). Como dos monedas sobre una mesa, no se solapan si están **una encima de la otra** o **una al lado de la otra**:

$$\underbrace{|\Delta z| \ge \frac{w_i}{2}+\frac{w_j}{2}}_{\text{una encima de la otra}} \quad\text{o}\quad \underbrace{\sqrt{\Delta x^2+\Delta y^2} \ge r_i+r_j}_{\text{una al lado de la otra}}$$

La primera condición compara alturas; la segunda es la de dos círculos que no se cortan. Para las otras dos orientaciones es igual, cambiando $z$ por el eje de las ruedas.

**Caso 2: orientaciones distintas.** Por ejemplo, $i$ tumbada (eje Z) y $j$ de pie mirando a las puertas (eje X). No se solapan si se cumple alguna de estas tres condiciones:

1. **Separadas en Z:** $|\Delta z| \ge \dfrac{w_i}{2} + r_j$ (una queda por encima de la otra).
2. **Separadas en X:** $|\Delta x| \ge r_i + \dfrac{w_j}{2}$ (una queda por delante de la otra).
3. **Separadas en Y, el eje en que las dos son redondas.** Aquí no basta con sumar radios: una rueda es más estrecha cuanto más lejos de su centro se la corta. Si llamamos $h_i$ a lo que el centro de $j$ se sale de la rueda $i$ en Z, y $h_j$ a lo que el centro de $i$ se sale de la rueda $j$ en X,
$$h_i=\max\left(0,\ |\Delta z|-\tfrac{w_i}{2}\right),\qquad h_j=\max\left(0,\ |\Delta x|-\tfrac{w_j}{2}\right),$$
la condición es:
$$|\Delta y| \ \ge\ \sqrt{r_i^2-h_j^2}\ +\ \sqrt{r_j^2-h_i^2}$$
Cada raíz es la **semianchura de la rueda a esa altura**, por Pitágoras: un círculo de radio $r$ cortado a distancia $h$ del centro mide $2\sqrt{r^2-h^2}$. Si las dos ruedas están a la misma altura ($h=0$), la condición se reduce a $|\Delta y|\ge r_i+r_j$.

Las demás combinaciones de orientaciones se tratan igual, cambiando los ejes.