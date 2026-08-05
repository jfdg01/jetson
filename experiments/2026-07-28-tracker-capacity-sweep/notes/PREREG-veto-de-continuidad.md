# Pre-registro: un veto de continuidad de movimiento sobre la puerta desplegada

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:22Z (Madrid), antes de escribir `analysis/jump_veto.py`.
**Estado:** CORRIDO. Resultados en el §10.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 36 midió que el 61.3% de los falsos "presente" de TLP y el 79.6% de los de UAV123 son
**DERIVA**: el seguidor está mirando otro objeto, con la caja de tamaño sano y `iou` mediano contra la
última caja presente de 0.228 y 0.000. Su §9 saca la consecuencia y la marca como interpretación: la
palanca siguiente no es un umbral —las notas 33 y 34 ya midieron que la banda está en su óptimo y que
`tau_hi` está al borde de un acantilado— sino **identidad o continuidad**.

De las dos vías que nombra el §9, la de identidad (comparar apariencia contra la última caja presente)
necesita volver a los píxeles de todos los fotogramas. La de **continuidad** no: el salto del centro
entre fotogramas consecutivos sale de los `box` que ya están en los JSON. Esto la pre-registra.

Es la primera tanda del arco que propone **cambiar la decisión**, no describirla. Por eso lleva un
conjunto de ajuste y otro de evaluación congelado, como en la nota 33.

## 2. La regla que se propone

Sobre cada fotograma con caja, y con `W = 5` fijado aquí:

    salto(t) = max sobre los ultimos W fotogramas de  ||centro_i - centro_{i-1}|| / diagonal(box_{i-1})

Un máximo sobre una ventana corta y no el salto de un solo fotograma, porque el cambio de objeto puede
repartirse en dos o tres fotogramas y un salto instantáneo se lo perdería. Los fotogramas sin `W`
cajas previas no tienen `salto` definido y **no se vetan** (la regla sólo puede quitar "presente", así
que un `salto` ausente deja la decisión como estaba).

Dos reglas de decisión sobre el mismo canal `conf` y el mismo brazo `asym_b`:

| regla | qué hace |
| --- | --- |
| **R0** | la banda desplegada: `conf < tau_lo` -> AUSENTE, `conf > tau_hi` -> PRESENTE, en medio -> se abstiene. Es la referencia de la nota 33 |
| **R4** | R0, y además un fotograma que R0 llamaría PRESENTE se llama **AUSENTE** si `salto > J` |

R4 es un **veto**, no un umbral nuevo: no cambia qué fotogramas se deciden, sólo puede convertir
"presente" en "ausente". Por construcción `decidido` es idéntico en las dos y `acc_abs` sólo puede
subir; lo que puede empeorar es `acc_bal`, si el veto se come presentes de verdad.

## 3. De dónde sale `J`, y por qué no se busca

`J` = **percentil 95** de `salto` sobre los fotogramas **PRESENTES que R0 decide** de `raw/asym-lt/`
(UAV123 con hueco). Un solo número, sin rejilla y sin búsqueda: por construcción veta como mucho el 5%
de los presentes verdaderos en el conjunto de ajuste, que es el mismo criterio de coste con el que se
calibró `tau_hi` en su día.

TLP (`raw/tlp-presence27/`) **no se toca para nada** hasta que `J` esté fijado. La separación es la
misma de la nota 33 y por el mismo motivo: la nota 34 §4 enseñó lo fácil que es elegir un percentil
mirando el conjunto de evaluación.

## 4. Métricas

Por secuencia, sobre los fotogramas decididos, las de la nota 33:

- **`acc_abs`** = de los fotogramas ausentes decididos, cuántos se llaman AUSENTE.
- **`acc_bal`** = media de la tasa de acierto en presentes y en ausentes. Es la que castiga el veto si
  se pasa de frenada.
- **`decidido`** = fracción de fotogramas decididos. Debe salir **idéntica** en R0 y R4; que no lo sea
  es un error de implementación y aborta la tanda.

Una secuencia sin fotogramas decididos de alguna de las dos clases da `acc_bal` NaN y se declara por
nombre, como en la nota 33.

## 5. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo sobre las diferencias por secuencia. Nunca
diferencia de medianas.

| id | contraste | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **Y1** | `acc_abs` R4 − R0 | TLP | mediana pareada **>= +0.02** y gana en **>= 19** de las que entren y q < 0.05 -> **"el veto compra"**; si no -> "el veto no compra" |
| **Y2** | `acc_bal` R4 − R0 | TLP | mediana pareada **> −0.02** -> **"no cuesta"** (nulo acotado, nunca equivalencia); mediana **<= −0.02** con q < 0.05 -> **"el veto cuesta"** |

**Familia Holm de 2: Y1 e Y2.** Todo lo demás es descriptivo y va sin p.

Y1 e Y2 juntos son la pregunta real: un veto que suba `acc_abs` hundiendo `acc_bal` no sirve de nada,
y es exactamente lo que le pasó a la R1 de la nota 33 (`acc_abs` 0.195 contra 0.856).

## 6. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: Y1 sale "el veto compra" e Y2 "no cuesta"**, con `acc_abs` subiendo entre
  +0.02 y +0.08 y `acc_bal` moviéndose menos de 0.02 en cualquier dirección.
- `J` caerá entre **0.5 y 2.0** diagonales. Por debajo de media diagonal las cajas se solapan y el
  veto sería indistinguible del ruido de seguimiento.
- Fotogramas falsos-presentes vetados en TLP: entre el **20% y el 50%**. La nota 36 midió que el 61.3%
  son DERIVA, pero no todas las derivas dan un salto grande: un objeto que pasa cerca del objetivo se
  captura sin apenas desplazamiento.
- Secuencias con `acc_bal` NaN: **1 a 3** de las 27, como en la nota 33 (`Jet3`).
- Si Y1 sale "no compra", la continuidad de movimiento queda descartada como palanca y la única vía
  que deja la nota 36 §9 es la de apariencia contra la última caja presente, que sí cuesta píxeles.

## 7. Autocomprobante

`analysis/jump_veto.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- Los tres niveles de R0 sobre TLP de la nota 33: `decidido` 0.312, `acc_bal` 0.668, `acc_abs` 0.856.
- `decidido` idéntico en R0 y R4 sobre los dos conjuntos (el veto no puede cambiar la cobertura).
- `salto` = 0 exactamente para una caja que no se mueve, y 1.0 para una caja de 30x40 desplazada 50
  píxeles (caso sintético, no datos; es el mismo caso que la nota 35 §2).

## 8. Verificación visual

**Obligatoria.** Una regla que cambia decisiones se mira. Después de la tabla y sin cambiar nada de
ella, se abren con `analysis/peek.py` **dos** casos, fijados aquí:

- el fotograma **vetado con acierto** de `conf` más alta de todo TLP: ausente, R0 lo llamaba presente,
  R4 lo llama ausente. Debe verse la caja sobre otro objeto;
- el fotograma **vetado por error** de `conf` más alta de todo TLP: presente, R0 acertaba, R4 falla.
  Debe verse la caja sobre el objetivo de verdad.

Dos casos y no uno, y uno de cada signo, porque la nota 35 §5 demostró que elegir por un solo criterio
extremo sesga hacia el fallo que ese criterio favorece. Si no hay ningún fotograma de alguna de las
dos categorías, se dice y esa mitad de la verificación no existe. Si no se puede producir la imagen,
la nota dirá "no se pudo verificar, sin fotograma".

## 9. Reglas de veredicto

1. `W = 5`, el percentil 95 y el conjunto de ajuste del §3 son los del código, y el código se sella
   con este documento. Prosa contra código discrepante es **fallo de proceso: se anota, no se
   resuelve a posteriori**. Van siete en el barrido; la octava también.
2. `J` se fija **antes** de mirar TLP y no se mueve después. Si el veredicto sale malo, sale malo.
3. Ninguna secuencia se retira después de ver su número. Las de `acc_bal` NaN se declaran **por
   nombre**.
4. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice, como en las
   notas 33 a 36.
5. No se tocan `presence.py`, `presence_band.py`, `gate_transfer.py`, `abstention.py`,
   `tau_hi_sweep.py`, `absent_high.py` ni `false_present.py`.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 10. Resultados

| id | contraste | conjunto | n | mediana pareada | gana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Y1 | `acc_abs` R4 − R0 | TLP | 26 | +0.000 | 10/26 | 1.0e-02 | el veto no compra |
| Y2 | `acc_bal` R4 − R0 | TLP | 26 | +0.000 | 10/26 | 1.6e-01 | no cuesta (nulo acotado) |

`J` = 0.6510 diagonales. El veto dispara sobre 171 fotogramas decididos de TLP y sólo 25 son
ausentes: el 6.0% de los 416 falsos-presentes que contó la nota 36. La p de Y1 es degenerada por
construcción y no se lee. Las dos verificaciones visuales del §8 se hicieron; la segunda reinterpreta
la tabla. Lectura completa en
[`37-el-veto-de-continuidad-no-compra-y-la-metrica-no-lo-sabe.md`](37-el-veto-de-continuidad-no-compra-y-la-metrica-no-lo-sabe.md).
