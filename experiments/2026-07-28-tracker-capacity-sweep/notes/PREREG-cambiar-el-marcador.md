# Pre-registro: cambiar el marcador — ¿acierta la puerta sobre cajas que están en el objetivo?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:27Z (Madrid), antes de escribir `analysis/on_target.py`.
**Estado:** CORRIDO. Resultados en el §9.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

El §7 de la nota 37 deja una sospecha concreta y la marca como interpretación:

> "la métrica con la que se han puntuado siete notas es ciega a la mitad del fallo que interesa, y
> cualquier regla que ataque la deriva va a parecer neutra o dañina bajo ella."

Viene de una imagen: en `KinBall1` f2803 el fotograma está etiquetado PRESENTE, la puerta lo llama
presente y la métrica lo cuenta como acierto, pero la caja del seguidor está sobre **otro jugador** y
el balón está en otro sitio. La nota 36 ya había medido que ese cambio de objeto —DERIVA— es el 61.3%
de los falsos-presentes.

Esta tanda contesta si la sospecha es cierta, y lo hace sin volver al dispositivo: la verdad
fundamental de TLP y UAV123 ya está en el repositorio, así que el IoU caja-contra-verdad se puede
calcular fotograma a fotograma.

Es la primera tanda del arco que **audita el marcador** en vez de proponer una regla.

## 2. Qué se mide

Un brazo, `asym_b`; un canal, `conf`; la banda reajustada sobre UAV123 (0.3964 / 0.7302), la misma
que usó la nota 33 y que la nota 37 §2 dejó documentada como la referencia real. Los dos conjuntos.

Sólo entran **fotogramas presentes con caja**, que son los que la métrica actual puede contar como
acierto. Para cada uno:

- **`iou_gt`** = IoU de la caja del seguidor con la caja de la verdad fundamental de ese fotograma.
- **`en_objetivo`** = `iou_gt >= 0.5`. El 0.5 es el corte de solapamiento habitual del barrido y el
  mismo que usó la nota 36 para ANCLAJE.

Y dos poblaciones dentro de esos fotogramas presentes:

- **ACIERTO-HOY**: los que R0 **decide** y llama PRESENTE. Son los que la métrica actual apunta como
  acierto.
- El resto de presentes decididos (los que R0 llama AUSENTE), que hoy cuentan como fallo.

## 3. Métricas

Por secuencia:

- **`en_objetivo_hoy`** = proporción de los fotogramas ACIERTO-HOY que tienen `iou_gt >= 0.5`. Si esto
  es alto, la métrica de presencia está bien y la nota 37 exageró. Si es bajo, buena parte de lo que
  el barrido lleva siete notas contando como acierto es el seguidor mirando otra cosa.
- **`auc_id`** = AUC de `conf` separando, **sólo dentro de los fotogramas presentes**, los que están
  en el objetivo de los que no. Mide si la señal que alimenta la puerta sabe algo sobre identidad.
  0.5 = no sabe nada.

Una secuencia necesita al menos **5** fotogramas ACIERTO-HOY para `en_objetivo_hoy`, y al menos 5 de
cada clase (en objetivo / fuera) para `auc_id`. Las que no lleguen se declaran por nombre.

Descriptivo, sin p: `iou_gt` mediano agregado sobre los fotogramas ACIERTO-HOY de cada conjunto, y la
proporción agregada de `en_objetivo`.

## 4. Hipótesis, umbrales y familia

| id | pregunta | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **Z1** | ¿es `en_objetivo_hoy` mayor que 0.5 en la secuencia? | TLP | sí en **>= 19** de las que entren y binomial de dos colas contra p = 0.5 con q < 0.05 -> **"el marcador aguanta"**; sí en <= 8 -> **"el marcador es ciego"**; en medio -> "intermedio" |
| **Z2** | `auc_id` − 0.5 | TLP | Wilcoxon de una muestra sobre las diferencias por secuencia. Mediana **>= +0.10** con **>= 19** y q < 0.05 -> **"`conf` sabe de identidad"**; `abs(mediana) < 0.05` -> **"`conf` es ciega a la identidad"**; en medio -> "intermedio" |

**Familia Holm de 2: Z1 y Z2.** UAV123 se reporta con las mismas columnas pero **sin p**: es
descriptivo y sirve para ver si el patrón es el mismo, no para replicar.

Z1 y Z2 son preguntas distintas y las dos hacen falta. Z1 dice cuánto del marcador actual es humo. Z2
dice si hay arreglo barato: si `conf` separase en-objetivo de fuera-de-objetivo, bastaría con subir el
umbral; si no, no hay umbral que valga y la vía es apariencia contra la última caja presente.

## 5. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: Z1 sale "intermedio" y Z2 sale "`conf` es ciega a la identidad"**, con
  `en_objetivo_hoy` mediano entre 0.45 y 0.75 y `auc_id` mediano entre 0.48 y 0.56.
- `iou_gt` mediano agregado sobre ACIERTO-HOY: **0.4 a 0.7**.
- Secuencias que no lleguen a los mínimos: **3 a 8** de las 27 para Z1, y **más, 8 a 15**, para Z2,
  que exige 5 de cada clase. Esta estimación se ensancha a propósito por tercera vez: se falló en la
  nota 35 (12 contra 2-6) y en la 36 (13 contra 4-10), siempre baja.
- Si Z1 sale "el marcador aguanta", la interpretación del §7 de la nota 37 estaba equivocada y la nota
  lo dirá con esas palabras.

## 6. Autocomprobante

`analysis/on_target.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- `iou_gt` = 1.0 para una caja idéntica a la verdad fundamental y 0.0 para una disjunta (caso
  sintético, no datos).
- Sobre TLP, la fracción de fotogramas que R0 decide: **0.312** de mediana por secuencia, el ancla de
  las notas 33 y 37.
- Sobre `KinBall1`, la secuencia que la nota 37 §4 abrió y miró: el fotograma **2803** debe salir como
  ACIERTO-HOY y **fuera de objetivo**. Si no sale, el cálculo no reproduce lo que ya se vio en la
  imagen y la tanda no se reporta.

## 7. Verificación visual

**Obligatoria, y de dos casos**, uno de cada signo, por la lección de la nota 35 §5:

- el fotograma ACIERTO-HOY **fuera de objetivo** de `conf` más alta de todo TLP. Debe verse la caja
  lejos de la verdad fundamental;
- el fotograma ACIERTO-HOY **en objetivo** de `conf` más alta de todo TLP. Debe verse la caja encima.

`analysis/peek.py` ya dibuja la verdad fundamental en verde y la caja del seguidor en magenta, así que
la comprobación es directa. Si la imagen contradice la clase que le asigna la tabla, manda la imagen y
la nota lo dice. Si no se puede producir, la nota dirá "no se pudo verificar, sin fotograma".

## 8. Reglas de veredicto

1. El corte `iou_gt >= 0.5`, los mínimos de 5 y la banda del §2 son los del código, y el código se
   sella con este documento. Prosa contra código discrepante es **fallo de proceso: se anota, no se
   resuelve a posteriori**. Van ocho en el barrido; la novena también.
2. Ninguna secuencia se retira después de ver su número. Las que no lleguen a los mínimos se declaran
   **por nombre**.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice, como en las
   notas 33 a 36.
4. Los cortes no se mueven, y no se prueba ningún otro umbral de IoU.
5. No se tocan `presence.py`, `presence_band.py`, `gate_transfer.py`, `abstention.py`,
   `tau_hi_sweep.py`, `absent_high.py`, `false_present.py` ni `jump_veto.py`.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 9. Resultados

| id | pregunta | conjunto | n | resultado | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| Z1 | ¿`en_objetivo_hoy` > 0.5? | TLP | 27 | 18/27, mediana 0.756 | 2.4e-01 | intermedio |
| Z2 | `auc_id` − 0.5 | TLP | 27 | 16/27, mediana +0.049 | 3.4e-01 | `conf` es ciega a la identidad |

Las dos celdas con n = 27, por encima del mínimo de 25. Agregado y descriptivo: de los 27594
fotogramas ACIERTO-HOY de TLP el **75.0%** está en objetivo (`iou_gt` mediano 0.781), y de los 3627 de
UAV123 el **89.5%** (0.799). Ninguna secuencia se quedó fuera por los mínimos de 5. Las dos
verificaciones visuales del §7 se hicieron; la primera matiza el 25%. La interpretación del §7 de la
nota 37 queda corregida en el §2 de la nota. Novena discrepancia prosa-código, anotada allí: el cuarto
autocomprobante del §6 (`decidido` 0.312) no es aplicable a este código y no se implementó. Lectura
completa en
[`38-el-marcador-aguanta-mejor-de-lo-que-dije-y-conf-sigue-siendo-ciega.md`](38-el-marcador-aguanta-mejor-de-lo-que-dije-y-conf-sigue-siendo-ciega.md).
