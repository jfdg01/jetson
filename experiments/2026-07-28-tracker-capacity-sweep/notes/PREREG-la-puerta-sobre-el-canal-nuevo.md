# Pre-registro: ¿una puerta sobre el canal nuevo decide mejor que la banda desplegada?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:59Z (Madrid), antes de escribir `analysis/deform_gate.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 43 subió el `auc_pres` de 0.781 a **0.862** sobre TLP no visto combinando el coseno con la
deformación de la caja, y su §2 dejó el aviso repetido tres veces: **eso es un AUC de canal, no una
puerta**, y la nota 32 ya midió que la traducción no es automática. Ésta es la traducción.

Es la pregunta que cierra el arco: si el canal nuevo tampoco decide mejor, el barrido termina con doce
notas de canales y ninguna mejora operativa, y eso también es un resultado. Si decide mejor, hay algo
que desplegar.

## 2. Qué se mide

Un brazo, `asym_b`. **División limpia**: todo lo que se ajusta se ajusta sobre `raw/asym-lt/` (33 de
UAV123) y se evalúa **congelado** sobre `raw/tlp-presence27/` (27 de TLP). Es la receta de las notas
33 y 34, sin cambios.

El canal nuevo tiene que ser **desplegable**, así que no se usa la media de rangos de las notas 42 y
43: los rangos se calculan sobre la secuencia entera y eso es un oráculo del futuro. En su lugar:

- **`z(canal)`** = `(x − media) / desviación`, con media y desviación **de UAV123**, fijadas al
  calibrar y aplicadas tal cual a TLP. Se declaran los cuatro números en la nota.
- **`s_nuevo`** = `z(conf_cos) + z(deform)`, con `deform` = menos el valor absoluto de `log(bloat)` y
  `bloat` = área entre la mediana de las 30 anteriores, la definición sellada en la nota 41.
- Un fotograma entra si el seguidor contestó con caja y las dos señales están definidas. Sin 30 cajas
  previas no hay canal y el fotograma **no entra en ninguna de las dos reglas**, para que las dos se
  midan sobre exactamente los mismos fotogramas.

Las dos reglas, las dos con la **misma receta de percentiles** de la banda desplegada:

- **R0**, la de referencia: `tau_lo` en el percentil 10 de los presentes y `tau_hi` en el percentil 95
  de los ausentes de **`conf` sobre UAV123**; sobre TLP, `conf < tau_lo` -> ausente, `conf > tau_hi` ->
  presente, en medio no decide.
- **RN**, la nueva: idéntica, sobre `s_nuevo` y con sus percentiles ajustados en UAV123.

Métricas, las de la nota 33 y con su código (`analysis/abstention.py:bal`): **`decidido`** (fracción de
fotogramas decididos), **`acc_bal`** (exactitud balanceada sobre los decididos) y **`acc_abs`**
(exactitud sobre los ausentes decididos, que es lo que la asimetría existe para proteger).

Mínimo **5** presentes y **5** ausentes por secuencia; las que no lleguen se declaran por nombre.
`acc_bal` es NaN cuando una clase no se decidió nunca, como en la nota 33.

## 3. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo. **Familia Holm de 2: Z1 y Z2.**

| id | contraste | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **Z1** | `acc_bal(RN)` − `acc_bal(R0)` | TLP | mediana **>= +0.05**, gana en **>= 19** de las que entren, q < 0.05 **y** `decidido(RN)` mediano **no más de 0.02 por debajo** del de R0 -> **"la puerta nueva compra"**; mediana **<= −0.05** -> **"la puerta nueva es peor"**; `abs(mediana) < 0.02` -> **"deciden igual de bien"**; en medio -> "intermedio" |
| **Z2** | `decidido(RN)` − `decidido(R0)` | TLP | descriptivo con p: dice **a qué cobertura** se ha comprado o no la exactitud. Sin veredicto propio |

La condición de cobertura va **dentro** de Z1 a propósito: una regla que decide menos puede subir la
exactitud sin comprar nada, y ese fue justo el error que la nota 33 tuvo que corregir igualando
cobertura. Aquí no se iguala —las dos reglas usan la misma receta y salen a la cobertura que salgan—
pero el veredicto positivo exige que RN **no** decida menos.

`acc_abs` va en la tabla, descriptivo y sin p: la nota 33 midió que ahí es donde la banda compra
(+0.522 sobre la regla de umbral único), y hay que ver si RN lo mantiene.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: Z1 sale "la puerta nueva compra" con mediana entre +0.05 y +0.12, y Z2 sale
  positivo entre +0.02 y +0.10** (RN decide algo más, porque la distribución de una suma de dos z es
  más ancha en las colas que la de `conf`).
- `acc_bal` de R0 sobre este subconjunto de fotogramas: **0.62 a 0.70**, alrededor del 0.668 de la nota
  33; no exactamente ése, porque los fotogramas sin 30 previas quedan fuera de las dos reglas.
- `acc_abs` de RN: **0.80 a 0.92**, o sea manteniendo el 0.856 de R0 en la nota 33.
- Secuencias fuera por los mínimos o sin `acc_bal`: **0 a 4** de las 27.
- Si Z1 sale negativo o "deciden igual de bien", el arco se cierra: canal mejor, decisión igual, y la
  nota 32 tenía razón por segunda vez. Es un desenlace perfectamente posible y la nota lo dirá sin
  adornos.

## 5. Autocomprobante

`analysis/deform_gate.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- Los `tau_lo` / `tau_hi` de `conf` ajustados en UAV123 deben salir **0.3964 y 0.7302**, los de la
  nota 33. Si no, el ajuste no es el mismo y la tanda no se reporta.
- `z` de la propia muestra de calibración tiene media 0 y desviación 1 (caso sintético).
- `bal()` sobre un caso sintético con todo decidido y todo acertado da `decidido` 1.0 y `acc_bal` 1.0.

## 6. Verificación visual

**Obligatoria.** Un fotograma **ausente** que RN decide bien y R0 no decide o decide mal, y un
fotograma **presente** que RN decide bien, de la secuencia donde RN más le gana a R0 en `acc_bal`, en
la misma imagen. Es el caso que la puerta nueva compra, mirado.

Si la imagen contradice lo que dice la tabla, manda la imagen y la nota lo dice. Si no se puede
producir, la nota dirá "no se pudo verificar, sin fotograma".

## 7. Reglas de veredicto

1. La ventana de 30, los percentiles 10 y 95, los mínimos de 5, la suma de z sin pesos y las
   definiciones del §2 son los del código, y el código se sella con este documento. Prosa contra
   código discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van once en el
   barrido; la duodécima también.
2. **Nada se ajusta sobre TLP.** Ni los z, ni los percentiles, ni un peso entre los dos canales.
3. Ninguna secuencia se retira después de ver su número; las que no lleguen se declaran por nombre.
4. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
5. No se toca ningún módulo anterior de `analysis/`; este script importa `bal` de `abstention.py` y lo
   que necesite de `deform_presence.py`.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| Z1 | `acc_bal(RN)` − `acc_bal(R0)` | TLP | 26 | +0.092 (gana 19/26) | 9.3e-02 | intermedio |
| Z2 | `decidido(RN)` − `decidido(R0)` | TLP | 27 | +0.000 (gana 14/27) | 7.7e-01 | descriptivo |

Por columnas en TLP, `acc_bal` sube de 0.668 a 0.720 y `acc_abs` de 0.856 a 1.000; la condición de
cobertura del §3 se cumple (`decidido` +0.050). El veredicto falla sólo por q. `Jet3` se queda sin
`acc_bal` en R0 y no entra en Z1. **El §2 y el §5 de este documento resultaron incompatibles: es el
fallo de proceso 12 y está en el §2 de la nota.** Verificación visual sobre `KinBall3` (f2233 contra
f5228), hecha y confirmando el mecanismo. Lectura completa en
[`44-la-puerta-nueva-decide-mejor-pero-no-lo-bastante-para-el-liston.md`](44-la-puerta-nueva-decide-mejor-pero-no-lo-bastante-para-el-liston.md).
