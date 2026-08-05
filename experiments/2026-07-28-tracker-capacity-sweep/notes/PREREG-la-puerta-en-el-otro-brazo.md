# Pre-registro: ¿la puerta nueva aguanta en el otro brazo?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T09:09Z (Madrid), antes de escribir `analysis/gate_arm_s.py`.
**Estado:** CORRIDO (con la enmienda del §1b). Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 44 midió la puerta sobre `s_nuevo` y salió **intermedio**: mediana +0.092 de `acc_bal`,
19 de 26, cobertura a favor, y **q = 9.3e-02**. Falló sólo por potencia.

Antes de escribir esta tanda comprobé si la n se puede subir con datos nuevos, y **no se puede**: de
las 48 secuencias de TLP en disco, sólo las **27 ya usadas tienen fotogramas ausentes** (las otras 21
tienen `isLost` = 0 en todo el clip), y en UAV123 las 33 de `raw/asym-lt/` son **ya todas** las que
tienen ausencias. El techo de potencia del contraste Z1 es **de los conjuntos**, no del presupuesto
de dispositivo. Correr más horas de Jetson no lo mueve. Ese hecho estructural se documenta en la nota
salga lo que salga esta tanda.

Lo que sí queda sin tocar en trece notas es el **otro brazo**. Cada nota del arco ha llevado el aviso
"un brazo, `asym_b`; nada del otro", y `asym_s` está corrido, commiteado y sin mirar en los mismos
ficheros de `raw/asym-lt/` y `raw/tlp-presence27/`. Es la única réplica disponible a coste cero.

**Qué vale y qué no vale esta réplica.** `asym_s` es `asym_b` con **sólo la geometría de la ventana
cambiada** (misma red, mismos pesos, 237 claves de la misma forma — `analysis/presence_band.py`). No
es un conjunto nuevo ni un modelo nuevo: son las **mismas secuencias** vistas por un seguidor
ligeramente distinto. Un positivo aquí **no** arregla la potencia de Z1 y **no** se puede sumar a las
26 de la nota 44 como si fueran pares independientes. Lo que da es robustez: si el efecto es un
artefacto de la geometría concreta de `asym_b`, aquí desaparece.

## 1b. Enmienda 2026-08-05T09:10Z, antes de correr nada

Al escribir el código se descubre que **`asym_s` no existe en el conjunto de calibración**:
`raw/asym-lt/` lleva `asym_b` y `asym_lt` (33 y 33), y `asym_s` sólo está en `raw/tlp-presence27/`.
Los dos conjuntos no comparten segundo brazo, así que el §2 tal como se selló —calibrar `asym_s` en
UAV123— es **inejecutable**. `asym_lt` no sirve de sustituto: lleva la heurística `lt` con la banda
desplegada ya dentro (`tau_lo` 0.3920, `tau_hi` 0.7293 codificados en `device/trackers.py:1018`), así
que su `conf` está contaminado por las acciones de la propia regla que se quiere evaluar.

La enmienda, hecha **antes de ver ningún número** y por eso escrita aquí y no como fallo de proceso:
**las constantes se calibran en `asym_b` sobre UAV123 —los mismos cuatro números y las mismas dos
bandas de la nota 44, sin reajustar nada— y se aplican congeladas a `asym_s` sobre TLP.**

Esto cambia la pregunta y la endurece: ya no es "¿el efecto aparece también en el otro brazo?" sino
**"¿las constantes de un brazo transfieren a otro?"**, que es lo que pasaría al desplegar sobre un
seguidor de otra capacidad sin recalibrar. Un positivo dice más que el diseño original. **Un negativo
dice menos: sería inseparable entre "el efecto era del brazo" y "las constantes no transfieren."**
Eso se repite en el veredicto y en el título de la nota si sale negativo.

## 2. Qué se mide

Todo idéntico a la nota 44 salvo el brazo de evaluación y lo dicho en el §1b. `analysis/gate_arm_s.py` **importa** de
`analysis/deform_gate.py` y no reimplementa nada; el único cambio es `ARM = "asym_s"`.

- `s_nuevo` = `z(conf_cos) + z(deform)`, media y desviación **de `asym_b` sobre UAV123** (§1b),
  aplicadas tal cual a `asym_s` sobre TLP. Son los cuatro números de la nota 44, sin tocar.
- **R0**: la banda sobre `conf` de la nota 44, **0.3964 / 0.7302**, aplicada a `asym_s`. **RN**: la misma receta sobre
  `s_nuevo`, ajustada donde su canal existe. Es la resolución del fallo de proceso 12, adoptada aquí
  **antes** de correr y por eso ya no es un fallo: queda como regla escrita.
- Las dos reglas se evalúan sobre los fotogramas comunes (caja, `conf` y deformación definidas).
- Mínimo **5** presentes y **5** ausentes por secuencia; las que no lleguen, por nombre.

Por el §1b, los umbrales son exactamente los de la nota 44. Que `asym_s` tenga otra distribución de
`conf` **es parte de lo que se mide**, no un problema a corregir.

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: W1 y W2.** Pareado por secuencia, Wilcoxon.

| id | contraste | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **W1** | `acc_bal(RN)` − `acc_bal(R0)` en `asym_s`, constantes de `asym_b` | TLP | mediana **>= +0.05**, gana en **>= 19** de las que entren, q < 0.05 **y** `decidido(RN)` mediano no más de 0.02 por debajo del de R0 -> **"la puerta nueva aguanta en el otro brazo"**; mediana **<= −0.05** -> **"no aguanta"**; `abs(mediana) < 0.02` -> **"el brazo la anula"**; en medio -> "intermedio, igual que en `asym_b`" |
| **W2** | Spearman entre la ganancia por secuencia de W1 y la **fracción de ausentes** de esa secuencia | TLP | **descriptivo con p**. Es la lectura mecánica del §7 de la nota 44 ("el efecto debería crecer con la proporción de ausentes") puesta a prueba. Sin veredicto propio |

W2 va también sobre `asym_b` en la tabla, sin p adicional y sin entrar en la familia: la predicción
del §7 se hizo mirando `asym_b`, así que su contraste ahí es **post hoc por construcción** y sólo
`asym_s` lo pone a prueba de verdad. Se dirá así en la nota.

Descriptivos y sin p: `decidido`, `acc_abs` y los niveles por columna en los dos conjuntos y los dos
brazos, para poder comparar la tabla con la del §3 de la nota 44.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: W1 sale "intermedio" con mediana entre +0.02 y +0.09, y W2 sale positivo
  con rho entre +0.3 y +0.6 en `asym_s`.** Razón para la primera: la nota 29 midió que `asym_s` es
  prácticamente un no-op frente a `asym_b` (−0.037 de nivel, veredicto "no-op"), así que espero el
  mismo efecto con el mismo ruido y el mismo fallo de q; el rango baja un poco respecto al diseño
  original porque ahora las constantes están congeladas de otro brazo y eso sólo puede restar.
- `acc_bal` de R0 en `asym_s` sobre TLP: **0.62 a 0.72**.
- Secuencias fuera de los mínimos o sin `acc_bal`: **0 a 4** de 27.
- Si W1 sale "el brazo la anula", la nota 44 queda tocada: el efecto sería de la geometría de
  ventana concreta y no del canal. Es un desenlace posible y la nota lo diría en el título.

## 5. Autocomprobante

`analysis/gate_arm_s.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP para `asym_s` y n = 33 en UAV123 para `asym_b`.
- La banda de `conf` sale **0.3964 / 0.7302** y, evaluada sobre `asym_b`, la mediana de W1 sale
  **+0.092** con 19 victorias, o sea reproduce la nota 44 exactamente. Si no, el módulo no es el
  mismo y la tanda no se reporta.
- Spearman sintético +1.0 y −1.0.

## 6. Verificación visual

**Obligatoria.** De la secuencia donde W1 más le gana a R0 **en `asym_s`**, un fotograma ausente que
RN decide bien y R0 no, y un presente que RN decide bien. Si sale la misma secuencia que la nota 44
(`KinBall3`), se dice y se elige además la segunda mejor, para no verificar dos veces la misma
imagen.

Si la imagen contradice la tabla, manda la imagen. Si no se puede producir, la nota dirá "no se pudo
verificar, sin fotograma".

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código y el código se sella con este documento. Prosa contra
   código discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van doce en el
   barrido; la decimotercera también.
2. **Nada se ajusta sobre TLP**, ni los z, ni los percentiles, ni un peso.
3. Ningún resultado de `asym_s` se junta con los de `asym_b` para ganar n. Son las mismas secuencias.
4. Ninguna secuencia se retira después de ver su número.
5. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
6. No se toca ningún módulo anterior de `analysis/`; este script importa de `deform_gate.py`.
7. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana / rho | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | `acc_bal(RN)` − `acc_bal(R0)`, `asym_s` | TLP | 27 | +0.120 (gana 19/27) | 2.2e-02 | la puerta nueva aguanta en el otro brazo |
| W2 | rho(ganancia, fracción de ausentes), `asym_s` | TLP | 27 | −0.056 | 7.8e-01 | descriptivo |

Las cuatro condiciones de W1 se cumplen, incluida la cobertura (+0.031): **primer veredicto positivo
del arco**. Por columnas, `acc_bal` de R0 0.598 y de RN 0.766 en `asym_s`. Ninguna secuencia fuera.
W2 **desmiente** el mecanismo propuesto en el §7 de la nota 44 (el +0.339 de `asym_b` era post hoc).
Verificación visual sobre `CarChase1` (f47 contra f5722), hecha. Lectura completa en
[`45-las-constantes-transfieren-al-otro-brazo-y-el-mecanismo-que-propuse-no-era.md`](45-las-constantes-transfieren-al-otro-brazo-y-el-mecanismo-que-propuse-no-era.md).
