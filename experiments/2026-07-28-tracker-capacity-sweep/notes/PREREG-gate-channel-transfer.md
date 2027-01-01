# Pre-registro: ¿qué canal sostiene una puerta que cruza el dominio?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T07:35Z (Madrid), antes de escribir `analysis/gate_transfer.py`.
**Estado:** CORRIDO. Resultados en el §10.
**Coste de dispositivo:** **cero**. Es reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 31 §7 mide que la puerta desplegada (`tau_lo` 0.3920, `tau_hi` 0.7293, `k` 3), calibrada
sobre UAV123 y aplicada tal cual a TLP, deja el **70% de los fotogramas en UNSURE**. Es decir, no
decide. El §11 de esa misma nota interpreta que el canal a desplegar es el coseno y no el pico,
porque el coseno es el único de los dos que se comporta igual en los dos conjuntos y bajo las dos
geometrías de ventana.

Esa interpretación no está medida. Lo que esta tanda pregunta es exactamente eso, y de la única
forma limpia que permiten los datos que ya existen: **calibrar sobre un conjunto y evaluar congelado
sobre otro**.

- Calibración: las 33 secuencias de UAV123 con hueco (`raw/lt-presence33`, brazo `asym_b`).
- Evaluación: las 27 secuencias de TLP (`raw/tlp-presence27`), que **no se han usado para ajustar
  nada** — ni la puerta desplegada, ni los umbrales de la nota 09, ni nada de este pre-registro.

Los dos conjuntos son disjuntos por construcción y n = 27 está por encima del mínimo de 25 del
barrido.

## 2. Qué se calibra

Tres canales, con **la receta de ajuste idéntica** a la de `presence.thresholds`, que es la que
produjo la puerta desplegada — para que la comparación sea entre canales y no entre recetas:

- `tau_lo` = percentil 10 sobre los fotogramas PRESENTES (la puerta declara pérdida sólo con
  evidencia clara).
- `tau_hi` = percentil 95 sobre los fotogramas AUSENTES (volver exige evidencia fuerte).

Canales:

| id | señal | por qué está |
| --- | --- | --- |
| `conf` | pico del mapa de respuesta | es el canal desplegado; es el brazo de control |
| `cos` | NCC contra la plantilla del fotograma 0 | es el que el §11 de la nota 31 propone |
| `combo` | `min(z(conf), z(cos))` | la conjunción de la nota 30, para que no se le atribuya al coseno una ventaja que sea de la conjunción |

Las z se calculan **por secuencia** con la media y desviación de esa secuencia, igual que en
`presence_band.score_combo`, que se importa congelado.

Un solo brazo, `asym_b`. Meter los dos brazos duplicaría los contrastes sin responder nada nuevo: la
nota 31 §5 ya midió que la ventana no mueve el coseno.

## 3. Métricas por secuencia

Sobre cada secuencia de TLP, con los umbrales congelados del paso anterior:

- **`decidido`** = fracción de fotogramas fuera de la banda UNSURE, es decir `< tau_lo` o `> tau_hi`.
- **`acc_bal`** = exactitud balanceada sobre los fotogramas decididos: media de la tasa de acierto
  sobre presentes decididos y sobre ausentes decididos. Balanceada y no cruda porque TLP tiene 279
  ausentes de mediana contra miles de presentes, y la exactitud cruda premiaría decir "presente"
  siempre.

Las dos hacen falta juntas: una puerta que no decide nada tiene `acc_bal` perfecta y es inútil, y una
que decide todo tiene `decidido` = 1 y puede ser basura. Una secuencia sin fotogramas decididos en
alguna de las dos clases no produce `acc_bal` y se declara NaN, no 0.

## 4. Hipótesis, umbrales y familia

Todo pareado por secuencia (Wilcoxon de rangos con signo sobre las diferencias por secuencia,
**nunca** diferencia de medianas — es el error que ya se cometió tres veces en este barrido).

| id | contraste | métrica | umbral para el veredicto positivo | veredicto si no |
| --- | --- | --- | --- | --- |
| **T1** | `cos` − `conf` | `decidido` | mediana pareada **>= +0.10** y gana **>= 19/27** y q < 0.05 -> "el coseno decide más" | si `abs(mediana) <= 0.03` -> "sin diferencia"; en medio -> "intermedio" |
| **T2** | `cos` − `conf` | `acc_bal` | mediana pareada **>= −0.05** (nulo acotado por abajo) -> "sin coste de acierto" | si mediana < −0.05 -> "el coseno decide más pero peor" |
| **T3** | `combo` − `cos` | `decidido` y `acc_bal` | descriptivo, sin umbral: sólo para ver si la conjunción aporta algo sobre el coseno solo | — |

**Familia Holm de 2: T1 y T2.** T3 queda fuera y se reporta sin p, igual que O2 y O4 en la nota 31.

T2 está escrito como nulo acotado a propósito. Un "no es peor" con n = 27 no es una prueba de
equivalencia y la nota lo dirá con esas palabras.

## 5. Control en el conjunto de calibración

Las mismas dos métricas sobre las 33 secuencias de UAV123, **dentro de muestra**. No lleva veredicto
ni p. Está para una sola cosa: si el coseno también decide más dentro de muestra, la ventaja no es
"cruza mejor el dominio", es "es mejor canal en general". Distinguir las dos lecturas sin este
control no se puede.

## 6. Estimaciones, etiquetadas como estimaciones

- `decidido` con la puerta desplegada sobre TLP: **0.257** — esto no es estimación, está medido en la
  nota 31 §7 (0.114 + 0.143). Sirve de ancla del autocomprobante.
- `decidido` del `conf` recalibrado sobre las 33: algo mayor que 0.257, quizá **0.30**, porque ajustar
  con 33 secuencias en vez de la mitad par mueve poco los percentiles.
- `decidido` del `cos`: **0.35-0.45**. El coseno tiene AUC 0.781 sobre TLP contra 0.663 del pico
  (nota 31 §6), así que separa mejor las dos poblaciones y sus percentiles 10 y 95 deberían quedar
  más juntos.
- `acc_bal` de los dos: **0.65-0.80**, con el coseno igual o algo mejor.
- Predicción arriesgada, que es la que da información si falla: **T1 sale positivo y T3 sale plano**,
  o sea que la conjunción no añade nada sobre el coseno solo. Si T3 sale a favor de `combo`, la
  lectura del §11 de la nota 31 estaba incompleta.

## 7. Autocomprobante

`analysis/gate_transfer.py --self-check` debe reproducir, sobre `asym_b`:

- Con los umbrales **desplegados** (0.3920 / 0.7293) sobre TLP: `< tau_lo` 0.114, UNSURE 0.703,
  `> tau_hi` 0.143, las tres a tres decimales. Son las de la nota 31 §7.
- n = 27 en TLP y n = 33 en UAV123.

Si el autocomprobante falla, la tanda no se reporta: significa que el marcador nuevo no reproduce el
viejo y el problema está en el marcador, no en los datos.

## 8. Verificación visual

**Ninguna.** Esta tanda no renderiza, no simula y no dibuja nada: son umbrales sobre columnas de
JSON ya verificados visualmente en la nota 31 §8. La nota resultante llevará la frase obligatoria
"sin verificación visual de esta tanda" y no hará ninguna afirmación sobre píxeles.

## 9. Reglas de veredicto

1. Los umbrales del §4 son los del código, y el código se sella con este documento. Si la prosa y el
   código discrepan, **es un fallo de proceso: se anota en la nota, no se resuelve a posteriori**.
   Ha pasado tres veces en este barrido (notas 29, 30, 31) y la cuarta también se anotará.
2. Ninguna secuencia se retira después de ver su número. Las que salgan NaN en `acc_bal` se declaran
   con su nombre y su motivo, y n baja para esa celda y sólo para esa.
3. Si n cae por debajo de 25 en alguna celda, esa celda es descriptiva y se dice.
4. No se toca `presence.py` ni `presence_band.py`. `score_combo`, `roc_auc` y la receta de percentiles
   se importan; si algo hace falta y no está, se escribe en `gate_transfer.py`.
5. Los ledgers del proyecto y `proof/` no se tocan.

## 10. Resultados (TBD)

| id | contraste | métrica | n | mediana pareada | gana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | `cos` − `conf` | `decidido` | 27 | −0.006 | 12/27 | 7.7e-01 | sin diferencia |
| T2 | `cos` − `conf` | `acc_bal` | 25 | +0.075 | 14/25 | 3.8e-01 | sin coste de acierto |
| T3 | `combo` − `cos` | `decidido` / `acc_bal` | 27 / 25 | −0.047 / −0.028 | 12/27 y 11/25 | — | descriptivo |

Lectura completa en [`32-la-banda-de-indecision-es-de-la-receta.md`](32-la-banda-de-indecision-es-de-la-receta.md).
La predicción arriesgada del §6 falla: T1 sale plano. Dos fallos de proceso de este documento
(el directorio del §1 y el "se importa congelado" del §2) están anotados en el §6 de esa nota.
