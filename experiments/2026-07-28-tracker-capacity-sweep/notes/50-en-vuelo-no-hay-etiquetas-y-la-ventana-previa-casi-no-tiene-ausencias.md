# En vuelo no hay etiquetas, y la ventana previa casi no tiene ausencias

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T09:40Z -> 2026-08-05T09:43Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de JSON ya commiteados.
**Datos:** `raw/asym-lt/` (calibración, 33 de UAV123), `raw/tlp-presence27/` (evaluación, 27 de TLP).
**Código:** `analysis/warm_band.py`, pre-registro en
[`PREREG-la-banda-sin-etiquetas.md`](PREREG-la-banda-sin-etiquetas.md) (sellado 09:40Z).

## 1. Por qué existe esta tanda

La nota 49 recentró el canal bajo una banda global y perdió. Su §7 dejó pendiente la otra mitad:
**fijar la banda entera por secuencia**. Ésta es esa tanda y cierra la familia "otra forma de puerta"
que abrió la nota 48.

Y trae una restricción que el arco no había escrito nunca, y que manda sobre el diseño: **en vuelo no
hay etiquetas.** La receta global 10/95 se puede ajustar porque UAV123 trae verdad de presencia. Una
banda calibrada en la ventana previa de cada clip **no puede mirar qué fotogramas son ausentes**,
porque nadie se lo dice. Cualquier variante supervisada por secuencia sería un oráculo. Eso deja una
sola forma honesta: percentiles de la ventana previa **sin clases**.

## 2. Qué se midió y con qué comando

Mismos K = 100 fotogramas de calibración, mismos fotogramas de evaluación (los posteriores) y mismas
secuencias que la nota 49.

- **RCq**: `z(conf_cos)` con `tau_lo` = percentil **10** y `tau_hi` = percentil **90** del propio
  canal sobre los 100 primeros fotogramas **de esa secuencia**, sin etiquetas.
- **RDq**: lo mismo sobre `z(deform)`.
- **RC**, **RD**, **R0**: la banda global de siempre, reimpresas sin tocar.

Los percentiles 10 y 90 se fijaron en el pre-registro y **no se barrieron** (regla 2). El 10 es el
mismo que usa la receta global sobre los presentes; el 90 sustituye al 95-sobre-ausentes, que no es
calculable sin etiquetas — y ése es justo el punto de la tanda.

```
.venv-ft/bin/python analysis/warm_band.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check
```

El autocomprobante del §5 pasa: banda de `conf` 0.3964 / 0.7302, RC 0.753/0.335 y RD 0.741/0.253
reproducen la nota 49, con la banda global sustituida las reglas por secuencia coinciden con las
suyas en las 27, y los percentiles de un canal uniforme salen 0.1 y 0.9.

## 3. La tabla

| brazo | conjunto | regla | n | decidido | `acc_bal` | `acc_abs` | sin `acc_bal` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `asym_b` | TLP | R0 | 27 | 0.313 | 0.672 | 0.861 | 1 |
| `asym_b` | TLP | RC | 27 | 0.335 | **0.753** | 1.000 | 1 |
| `asym_b` | TLP | RD | 27 | 0.253 | 0.741 | 0.947 | 0 |
| `asym_b` | TLP | **RCq** | 27 | **0.780** | **0.506** | 1.000 | 0 |
| `asym_b` | TLP | **RDq** | 27 | **0.392** | **0.595** | 1.000 | 0 |
| `asym_s` | TLP | RCq | 27 | 0.764 | 0.502 | 1.000 | 0 |
| `asym_s` | TLP | RDq | 27 | 0.389 | 0.570 | 0.990 | 0 |
| `asym_b` | UAV123 | RCq | 30 | 0.645 | 0.509 | 1.000 | 0 |
| `asym_b` | UAV123 | RDq | 30 | 0.422 | 0.573 | 0.949 | 1 |

Familia Holm de 2, pareada por secuencia, TLP `asym_b`:

| id | contraste | n | gana | mediana | p | p Holm | `decidido` | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **W1** | `acc_bal(RCq)` − `acc_bal(RC)` | 26 | 5/26 | **−0.079** | 3.3e-04 | 6.6e-04 | 0.770 vs 0.332 | **la banda por secuencia sin etiquetas pierde contra la global en el coseno** |
| **W2** | `acc_bal(RDq)` − `acc_bal(RD)` | 27 | 7/27 | **−0.088** | 1.3e-02 | 1.3e-02 | 0.392 vs 0.253 | **la banda por secuencia sin etiquetas pierde contra la global en la geometría** |

**El descriptivo que más vale de toda la tanda:** sólo **2 de 27** secuencias (`Jet5` y `Sam`, las
mismas en los dos brazos) tienen 5 o más fotogramas ausentes entre los 100 primeros. En las otras 25,
una banda por secuencia **supervisada** no sería construible **ni siquiera con etiquetas**: no hay
ausencias que calibrar en la ventana previa.

Dispersión de los umbrales por secuencia (TLP `asym_b`):

| regla | `tau_lo` mín / mediana / máx | `tau_hi` mín / mediana / máx | banda global |
| --- | --- | --- | --- |
| RCq | −1.125 / **+0.325** / +2.283 | −0.186 / +1.327 / +2.363 | −1.114 / +0.600 |
| RDq | −0.981 / −0.058 / +0.436 | +0.246 / +0.444 / +0.460 | −0.288 / +0.433 |

## 4. El mecanismo: decide mucho más y acierta como una moneda

Al revés que en las notas 47 y 49, aquí `acc_bal` 0.506 **no** viene de no decidir: RCq decide
**0.780** de los fotogramas, más del doble que RC (0.335). Decide mucho y decide mal.

La causa está en la primera columna de la tabla de umbrales: el `tau_lo` mediano por secuencia sale
**+0.325**, mientras el global es **−1.114** — casi un punto y medio de z más arriba. Es aritmética
del diseño: la ventana previa es casi toda presente (§3), así que su percentil 10 es el **borde bajo
de los presentes de esa secuencia**, no el punto que separa presentes de ausentes. Poner ahí el
umbral de "ausente" hace que la regla llame ausente a todo lo que baje un poco, y como `acc_abs` sale
1.000, el error se lo come entero la clase presente: aciertos casi perfectos en ausentes, casi nulos
en presentes, y `acc_bal` colapsa al 0.5 por el otro lado.

Con RDq el efecto es más suave (`decidido` 0.392, `acc_bal` 0.595) y la razón también está en la
tabla: los `tau_hi` de RDq van de +0.246 a +0.460, un rango de 0.21, mientras los de RCq van de
−0.186 a +2.363, un rango de **2.55**. La geometría, por ser una razón de áreas, ya está normalizada
por secuencia; el coseno no, y ahí es donde la calibración por secuencia se desvía más de la global.

O sea, las dos notas dicen lo mismo desde lados opuestos. La 49 quitó el nivel por secuencia y perdió
información; la 50 lo usa para poner los umbrales y también pierde, porque **el nivel de los
presentes no es el punto de corte**. Lo que la banda global tiene y ninguna calibración en la ventana
previa puede tener es **una muestra de ausencias**.

## 5. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| W1 y W2 los dos negativos, entre **−0.05 y −0.20** | **−0.079** y **−0.088**: los dos dentro |
| `decidido` **sube** en vez de bajar | **0.770 contra 0.332** y **0.392 contra 0.253**: sube |
| secuencias con 5+ ausentes en la ventana previa: **0 a 4** de 27 | **2** (`Jet5`, `Sam`) |
| `tau_hi` por secuencia **muy dispersos**, rango > 2 z | **2.55 en RCq**, acertado; **0.21 en RDq**, fallado |

Es la primera vez en el arco que la predicción arriesgada sale entera salvo un detalle, y no por
suerte: la escribí **después** de que la nota 49 midiera que la ventana previa está casi limpia de
ausencias, que es el hecho del que se sigue todo lo demás. La parte que fallé (la dispersión de RDq)
es la que no se seguía de ahí.

## 6. Cómo no sobreleer esta tabla

1. **Esto mide percentiles 10/90 sobre 100 fotogramas, no "las bandas por secuencia".** Otro par de
   percentiles, otra K, o una banda mixta (`tau_lo` por secuencia y `tau_hi` global) no están
   medidos. La tanda no autoriza "calibrar por secuencia no sirve".
2. **El 2 de 27 no lleva intervalo** y depende de K y de qué es "contestado". Dice que la ventana
   previa está casi limpia de ausencias en este corpus, no cuánto de limpia estaría en vuelo real —
   donde además el operador puede dar la orden en cualquier momento, no siempre tras 100 fotogramas
   con el objetivo a la vista.
3. **`acc_abs` 1.000 en RCq no es una virtud**: es la firma de una regla que llama ausente casi a
   todo. Leerla sola invierte el signo del resultado.
4. **Las 27 secuencias son las de siempre**, y `asym_s` son las mismas otra vez (regla 3): van sin p.
5. **Las filas de RC, RD y R0 son las de la nota 49**, copiadas, no medidas de nuevo.
6. W2 cruza q por poco (1.3e-02) con 7 de 27 secuencias a favor. Es un efecto claro pero no del
   tamaño de los de las notas 47 y 49.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.** No hay píxeles nuevos: percentiles sobre canales ya
  medidos, sobre fotogramas ya inspeccionados en las notas 46 y 47.
- La banda mixta (`tau_lo` global, `tau_hi` por secuencia, o al revés), que es lo único de esta
  familia que queda sin tocar.
- Nada con etiquetas por secuencia, por decisión de diseño: sería un oráculo.
- Nada sobre acierto de caja; todo sigue siendo presencia. Ningún coste en milisegundos.

## 8. Interpretación, marcada como interpretación

Lectura mía: la familia "otra forma de puerta" cierra con **tres negativos** (nota 49 y los dos
brazos de ésta) y con una razón que ya no es estadística sino de datos disponibles. **La banda global
no gana por ser global: gana porque es lo único calibrado sobre ausencias.** UAV123 aporta las
ausencias que la ventana previa de cada clip no tiene, y por eso una constante ajustada fuera bate a
cualquier ajuste dentro, aunque el ajuste de dentro sea el que "debería" adaptarse a la secuencia.

Eso convierte el `2 de 27` en el número más transferible del barrido: **cualquier propuesta futura de
auto-calibración en vuelo tropieza con que el sistema casi nunca ve al objetivo ausente antes de
recibir la orden.** Es una restricción del problema, no de esta receta.

Lo desplegable, tras cinco tandas seguidas sin moverse: **puerta sobre `z(conf_cos)` con banda
global**, con el caveado de la nota 47 (RC se queda sin `acc_bal` en 9 de 87 secuencias contra 1 de
RN). Yo daría el residuo por agotado en reanálisis: lo que queda abierto ya no se contesta con estos
JSON.

**Sin corrección a notas anteriores.** Completa la nota 49 —las dos mitades de "umbral relativo",
recentrar el canal y fijar la banda— sin contradecir ninguna medida previa.
