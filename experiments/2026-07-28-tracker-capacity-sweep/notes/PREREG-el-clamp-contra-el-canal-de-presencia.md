# Pre-registro: al cortar la cola, ¿el clamp se lleva por delante el canal de presencia?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T10:27Z (Madrid), antes de escribir `analysis/clamp_channel.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de los JSON de la nota 51, ya commiteados.

## 1. Por qué existe

La nota 51 mide que el clamp **corta la cola de `g_sig` en fotogramas ausentes** (máximo global de
+7.522 a +2.796) y que eso no se cobra en acierto de caja. Su §8 deja escrito lo que no tocó: **si
esa cola era señal de presencia, cortarla debería empeorar el canal.** La nota 47 midió que la
hinchazón es justo el modo de fallo que empuja `tau_hi` de RG a +4.615; el clamp la acota por
construcción a `log(4) = 1.386`.

O sea, hay una hipótesis de coste oculto: **el clamp compra un tope de seguridad para el control y lo
paga en capacidad de detectar que el objetivo se fue.** Si es así, hay que decirlo antes de
recomendar el brazo en lazo cerrado, porque la Parte VI usa las dos cosas.

## 2. Qué se mide

`analysis/clamp_channel.py` sobre `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias
pareadas de la nota 51. **Sin bandas y sin ajuste**: la medida es `auc_pres`, o sea el área bajo la
ROC del canal contra la verdad de presencia, por secuencia. Es la misma función
(`deform_presence.auc_pres`) y el mismo mínimo de 5 presentes y 5 ausentes que usa el arco desde la
nota 31, y **no requiere partir el conjunto** porque no hay nada que calibrar — que es justo por lo
que se elige aquí: `asym_clamp` sólo existe en UAV123, y cualquier banda ajustada sobre UAV123
favorecería al brazo sobre el que se ajustó.

Dos canales, los de siempre:

- **`g_sig`** = `log(area / mediana de las 30 anteriores)`, con signo. El que la nota 51 midió.
- **`deform`** = `abs(g_sig)`, el canal del arco desde la nota 31.

El signo se orienta como en la nota 31 (más deformación = más ausencia), así que un `auc_pres` por
encima de 0.5 significa que el canal informa.

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: G1 y G2.** Pareado por secuencia, Wilcoxon.

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **G1** | `auc_pres(g_sig)` de `asym_clamp` − el de `asym_b` | mediana **<= −0.03** con q < 0.05 -> **"el clamp cuesta canal en la deformación con signo"**; mediana **>= +0.03** con q < 0.05 -> **"el clamp compra canal en la deformación con signo"**; `abs(mediana) < 0.015` -> **"el clamp no cambia el canal con signo"**; en medio -> "intermedio" |
| **G2** | `auc_pres(deform)` de `asym_clamp` − el de `asym_b` | mismos umbrales y mismas etiquetas, con "la deformación absoluta" en lugar de "la deformación con signo" |

Descriptivo y sin p:

- Nivel absoluto de `auc_pres` en los dos brazos y los dos canales, con la n de cada celda.
- Las tres secuencias que la nota 51 mide hundidas en AUC de caja (`person19_3`, `group3_2`, `uav2`):
  ¿su canal también se hunde, o el daño es sólo de caja?
- Secuencias que se quedan sin `auc_pres` por no llegar al mínimo 5+5, en cada brazo.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: G1 sale negativo, entre −0.03 y −0.12, y G2 sale más negativo que G1.**
  Razón: la cola alta de `g_sig` en ausentes es precisamente lo que el clamp acota, y `deform` al ser
  valor absoluto concentra ahí aún más de su separación.
- Nivel absoluto de `auc_pres(deform)` en `asym_b` sobre UAV123: **0.60 a 0.70** (la nota 31 midió
  0.663 mediano en el arco).
- Si G1 y G2 salen nulos, la lectura es que la separación del canal **no vive en la cola** sino en el
  cuerpo de la distribución, y entonces el clamp es más barato de lo que la nota 51 sugiere.

## 5. Autocomprobante

`analysis/clamp_channel.py --self-check` debe reproducir antes de imprimir nada nuevo:

- `auc_pres` de un canal perfectamente separador = 1.0 y de uno constante = 0.5.
- El mismo brazo contra sí mismo da diferencia exactamente 0 en las 33 secuencias.
- `mean_iou` mediano de `asym_b` = **0.645**, el ancla de la nota 51.

## 6. Verificación visual

**No aplica y se dirá en la nota:** no hay píxeles nuevos, son ROC sobre cajas ya medidas y ya
inspeccionadas en el §5 de la nota 51.

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van trece en el barrido.
2. **Nada se ajusta.** No hay bandas en esta tanda, por diseño (§2).
3. Ninguna secuencia se retira después de ver su número, salvo por el mínimo 5+5 ya declarado.
4. Si n cae por debajo de 25, la celda es **descriptiva** y se dice.
5. Los ledgers del proyecto y `proof/` no se tocan.
6. Si no cierra antes de las 11:00 de Madrid, se documenta el estado real y no se rellena ninguna
   tabla con números a medias.

## 8. Resultados (TBD)

| id | contraste | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- |
| G1 | `auc_pres(g_sig)` clamp − base | 33 | **+0.001** | 3.2e-01 | el clamp no cambia el canal en la deformación con signo |
| G2 | `auc_pres(deform)` clamp − base | 33 | **−0.001** | 2.8e-01 | el clamp no cambia el canal en la deformación absoluta |

Los dos nulos: la separación no vivía en la cola, porque `auc_pres` es orden y la cola es valor. La
predicción arriesgada del §4 (G1 negativo entre −0.03 y −0.12) falló. Lectura completa en
[`52-cortar-la-cola-no-cuesta-canal-la-separacion-no-vivia-alli.md`](52-cortar-la-cola-no-cuesta-canal-la-separacion-no-vivia-alli.md).
