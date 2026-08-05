# Pre-registro: ¿la banda de abstención compra algo a igual cobertura?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:00Z (Madrid), antes de escribir `analysis/abstention.py`.
**Estado:** CORRIDO. Resultados en el §9.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 32 midió que los tres canales dejan entre el 65% y el 75% de los fotogramas en UNSURE, y que
eso pasa igual dentro y fuera del dominio de calibración. Su §10 concluye —marcado como
interpretación— que la palanca a mover es la regla de decisión y no la señal.

La regla desplegada abstiene: dos umbrales, `tau_lo` en el percentil 10 de los presentes y `tau_hi`
en el percentil 95 de los ausentes, y todo lo de en medio se declara UNSURE. La justificación
original de esa asimetría (nota 09) es que declarar pérdida y volver son decisiones con costes
distintos.

**Lo que nunca se ha comprobado es si la banda compra algo.** Una puerta que sólo decide sobre los
fotogramas de puntuación extrema acierta más, pero eso es una tautología: los extremos son los
fáciles. La pregunta con contenido es si la **colocación** asimétrica de los dos umbrales bate a la
colocación trivial —un umbral único y simétrico en distancia— **cuando las dos deciden el mismo
número de fotogramas**. Si no la bate, la maquinaria de histéresis no está justificada por los datos
y sobra.

Igualar cobertura es lo que convierte esto en una pregunta contestable en vez de una comparación
entre una regla que decide un tercio y otra que decide todo.

## 2. Diseño

Un solo canal, `conf`, que es el desplegado. La nota 32 midió que cambiar de canal mueve unos pocos
puntos, así que fijarlo aísla la regla, que es lo que se pregunta.

Un solo brazo, `asym_b`.

Calibración sobre las 33 secuencias de UAV123 con hueco (`raw/asym-lt`), evaluación **congelada**
sobre las 27 de TLP (`raw/tlp-presence27`). Los dos conjuntos son disjuntos y TLP no se ha usado para
ajustar nada.

Dos reglas, las dos ajustadas sobre UAV123 y aplicadas congeladas a TLP:

| id | regla | cómo se ajusta |
| --- | --- | --- |
| **R0** | banda asimétrica desplegada | `tau_lo` = percentil 10 de los presentes, `tau_hi` = percentil 95 de los ausentes. Decide `< tau_lo` (AUSENTE) y `> tau_hi` (PRESENTE) |
| **R1** | umbral único, cobertura igualada | un solo `tau_j` en el punto de Youden (máximo de TPR − FPR) sobre UAV123. Decide los fotogramas con `abs(conf − tau_j)` mayor, **tantos como haya decidido R0 en esa misma secuencia**, y llama PRESENTE a los de arriba y AUSENTE a los de abajo |

R1 no tiene banda: su abstención es puramente "los que quedan más cerca del umbral". Por construcción
decide exactamente los mismos fotogramas **en número** que R0, secuencia por secuencia, así que las
exactitudes son comparables sin corregir por cobertura.

## 3. Métricas

Por secuencia de TLP:

- **`acc_bal`** = exactitud balanceada sobre los fotogramas decididos (media de la tasa de acierto
  sobre presentes decididos y sobre ausentes decididos). Es la métrica del contraste.
- **`decidido`** = fracción decidida. Descriptiva: sirve para **verificar** que el igualado funcionó,
  no para comparar. Si R0 y R1 no coinciden en `decidido` en alguna secuencia, esa secuencia es un
  fallo del igualado y se declara.

## 4. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo sobre las diferencias por secuencia. Nunca
diferencia de medianas.

| id | contraste | métrica | umbral del veredicto |
| --- | --- | --- | --- |
| **U1** | R0 − R1 | `acc_bal` | mediana pareada **>= +0.05** y gana **>= 19/27** y q < 0.05 -> "la banda compra"; si `abs(mediana) <= 0.02` -> **"la banda no compra nada"**; en medio -> "intermedio" |
| **U2** | R0 − R1 | `acc_bal` sobre AUSENTES decididos | mismo umbral. Está separado porque la asimetría de R0 existe **para** proteger la declaración de pérdida: si compra algo, es aquí |

**Familia Holm de 2: U1 y U2.** Nada más lleva p.

**Control de igualado, sin p:** número de secuencias donde `abs(decidido_R0 − decidido_R1) > 0.01`.
Debe ser 0. Si no lo es, la tanda no se reporta como contraste.

## 5. Estimaciones, etiquetadas como estimaciones

- `acc_bal` de R0 sobre TLP: **0.668**. No es estimación, está medido en la nota 32 §4.
- `acc_bal` de R1: **0.62-0.70**. Un umbral en Youden colocado sobre el conjunto equivocado debería
  perder algo, pero poco.
- **Predicción arriesgada:** U1 sale dentro de la banda de indiferencia, es decir **la banda no
  compra nada**. Razón: si la nota 32 tiene razón en que el problema es la receta y no la señal, la
  colocación concreta de los dos umbrales no puede importar mucho a igual cobertura.
- U2, en cambio, es donde espero que R0 gane si gana en algún sitio, porque `tau_lo` está ajustado
  específicamente sobre la cola de los presentes.

Si U1 sale claramente a favor de R0, la interpretación del §10 de la nota 32 estaba equivocada y hay
que decirlo.

## 6. Autocomprobante

`analysis/abstention.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123.
- `decidido` mediano de R0 sobre TLP = **0.312** y `acc_bal` mediano = **0.668**, las dos a tres
  decimales. Son las de la nota 32 §4.
- El control de igualado del §4 en 0.

## 7. Verificación visual

**Ninguna.** No renderiza, no simula y no dibuja nada. La nota llevará la frase obligatoria "sin
verificación visual de esta tanda".

## 8. Reglas de veredicto

1. Los umbrales del §4 son los del código, y el código se sella con este documento. Prosa contra
   código discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van cinco en
   este barrido (notas 29, 30, 31 y dos en la 32); la sexta también se anotará.
2. Ninguna secuencia se retira después de ver su número. Las de `acc_bal` NaN se declaran **por
   nombre** y n baja sólo para esa celda.
3. Si n cae por debajo de 25 en alguna celda, esa celda es descriptiva y se dice.
4. Empates en `abs(conf − tau_j)` al cortar por cobertura se resuelven por índice de fotograma
   ascendente, de forma determinista, y se dice en la nota.
5. No se tocan `presence.py`, `presence_band.py` ni `gate_transfer.py`.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 9. Resultados (TBD)

| id | contraste | métrica | n | mediana pareada | gana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| U1 | R0 − R1 | `acc_bal` | 24 | +0.090 | 17/24 | 1.9e-02 | intermedio |
| U2 | R0 − R1 | `acc_abs` | 24 | +0.522 | 23/24 | 5.4e-05 | la banda compra |

Las dos celdas caen a n = 24 y por la regla 3 del §8 son **descriptivas**. La predicción arriesgada
del §5 falla: la banda sí compra, y mucho, en la clase ausente. Lectura completa en
[`33-la-banda-compra-en-la-clase-ausente.md`](33-la-banda-compra-en-la-clase-ausente.md).
