# Pre-registro: ¿se puede calibrar la banda entera en la ventana previa, sin etiquetas?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T09:40Z (Madrid), antes de escribir `analysis/warm_band.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 49 probó **recentrar el canal** con una banda global y salió negativo (Y2 −0.241, q 2.6e-06).
Su §7 deja escrito lo que no tocó: **fijar la banda entera por secuencia**, que es otra cosa. Ésta es
esa tanda, y cierra la familia "otra forma de puerta" que abrió la nota 48.

Hay una restricción que el arco no ha escrito nunca y que manda sobre el diseño: **en vuelo no hay
etiquetas.** La receta global 10/95 se puede ajustar porque UAV123 trae verdad de presencia; una
banda por secuencia calibrada en la ventana previa **no puede mirar qué fotogramas son ausentes**,
porque nadie se lo dice. Cualquier variante supervisada por secuencia sería un oráculo y no cuenta.

Eso deja una sola forma honesta: **percentiles de la ventana previa sin clases.** Y encaja con lo que
la nota 49 midió de paso — los primeros 100 fotogramas contestados son casi todos presentes en las 27
secuencias, así que su distribución **es** la distribución de presentes de esa secuencia, que es
justo la que la receta global usa para `tau_lo`.

## 2. Qué se mide

`analysis/warm_band.py` **importa** `warm`, `contrast`, `score`, `K` de `warm_offset.py`,
`split_channels`/`bands` de `gate_ablation.py`, `load_arm` de `gate_arm_s.py`, y no toca ningún
módulo anterior. Mismos K = 100 fotogramas de calibración, mismos fotogramas de evaluación (los
posteriores a los 100), mismas secuencias.

Dos reglas nuevas, **calibradas por secuencia y sin etiquetas**:

- **RCq**: `z(conf_cos)` con `tau_lo` = percentil **10** y `tau_hi` = percentil **90** del propio
  canal sobre los 100 primeros fotogramas contestados **de esa secuencia**.
- **RDq**: lo mismo sobre `z(deform)`.

Los dos percentiles se fijan aquí y **no se barren** (barrerlos sería ajustar sobre el conjunto de
evaluación, regla 2). El 10 es el mismo que usa la receta global sobre los presentes; el 90 sustituye
al 95-sobre-ausentes, que **no es calculable sin etiquetas** y es exactamente el punto de la tanda.

Referencias reimpresas sin tocar: **RC** y **RD** con la banda global de la nota 49, y **R0**.

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: W1 y W2.** Pareado por secuencia, Wilcoxon, sobre TLP `asym_b`.

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **W1** | `acc_bal(RCq)` − `acc_bal(RC)` | mediana **>= +0.05** con q < 0.05 y `decidido` mediano no más de 0.02 por debajo -> **"la banda por secuencia sin etiquetas gana a la global en el coseno"**; mediana **<= −0.05** con q < 0.05 -> **"la banda por secuencia sin etiquetas pierde contra la global en el coseno"**; `abs(mediana) < 0.02` -> **"da igual la banda por secuencia en el coseno"**; en medio -> "intermedio" |
| **W2** | `acc_bal(RDq)` − `acc_bal(RD)` | mismos umbrales y mismas etiquetas, con "la geometría" en lugar de "el coseno" |

Las dos direcciones llevan etiqueta propia y **concordancia gramatical revisada**, que es lo que
falló en las notas 47 (fallo de proceso 13) y 49 (glitch de concordancia sin consecuencia).

Descriptivo y sin p:

- La tabla de las cinco reglas en las tres celdas (TLP `asym_b`, TLP `asym_s`, UAV123 `asym_b`).
- **Cuántas secuencias tienen 5 o más fotogramas ausentes entre los 100 primeros.** Ése es el número
  que dice si una banda por secuencia **supervisada** sería siquiera construible en despliegue. Va
  sin p y es, para mí, el resultado más transferible de la tanda.
- Dispersión entre secuencias de los `tau_lo`/`tau_hi` por secuencia (mínimo, mediana, máximo),
  contra los globales. Si salen casi iguales, la banda por secuencia no está haciendo nada.
- Secuencias que se quedan sin `acc_bal` por regla.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: W1 y W2 salen los dos negativos, entre −0.05 y −0.20, y `decidido` sube
  en vez de bajar** (al revés que en la nota 49: aquí la banda se estrecha alrededor de la
  distribución de la propia secuencia, así que debería decidir **más** y acertar **menos**, porque
  `tau_hi` = P90 de una ventana casi toda presente deja el 10% alto como "presente" y todo lo demás
  por debajo, incluida buena parte de los presentes de después.
- **Secuencias con 5 o más ausentes entre los 100 primeros: 0 a 4 de 27.** Si sale bajo, la
  conclusión desplegable de toda la familia "otra forma de puerta" es que **una banda por secuencia
  supervisada no es construible en vuelo**, y eso vale más que los dos contrastes.
- Los `tau_hi` por secuencia salen **muy dispersos** (rango de más de 2 unidades z), porque el nivel
  del coseno por secuencia es justo lo que la nota 49 identificó como señal.
- Si W1 y W2 salen los dos negativos, la familia "otra forma de puerta" cierra con **tres negativos**
  (49 y estos dos brazos) y la recomendación desplegable se queda como está desde la nota 46.

## 5. Autocomprobante

`analysis/warm_band.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- La banda global de `conf`: **0.3964 / 0.7302**.
- Las filas sin centrar de la nota 49 en TLP `asym_b`: `acc_bal` de **RC 0.753** y **RD 0.741**,
  `decidido` **0.335** y **0.253**, hasta 5e-4.
- Con los percentiles por secuencia **sustituidos por los globales**, `acc_bal` de RCq coincide con
  la de RC en todas las secuencias hasta 1e-12. Si no, hay algo más que la banda que cambia.
- Percentiles de un canal sintético uniforme 0..1 sobre los K primeros: P10 y P90 dentro de 0.02 de
  0.1 y 0.9.

## 6. Verificación visual

**No aplica y se dirá en la nota:** no hay píxeles nuevos, sólo percentiles sobre canales ya medidos.
La nota llevará "Sin verificación visual de esta tanda".

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van trece en el barrido.
2. **Nada se ajusta sobre TLP.** Los percentiles 10 y 90 están fijados aquí y no se prueba ningún
   otro par en esta tanda.
3. Los brazos no se juntan para ganar n.
4. Ninguna secuencia se retira después de ver su número, salvo por el mínimo de 5+5 ya declarado.
5. Si n cae por debajo de 25 en la celda que lleva la p, esa celda es **descriptiva** y se dice —
   como le pasó a Y1 en la nota 49.
6. No se toca ningún módulo anterior de `analysis/`.
7. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | `acc_bal(RCq)` − `acc_bal(RC)` | TLP `asym_b` | 26 | **−0.079** | 6.6e-04 | la banda por secuencia sin etiquetas pierde contra la global en el coseno |
| W2 | `acc_bal(RDq)` − `acc_bal(RD)` | TLP `asym_b` | 27 | **−0.088** | 1.3e-02 | la banda por secuencia sin etiquetas pierde contra la global en la geometría |

Las dos pierden, y aquí `acc_bal` 0.506 **no** viene de no decidir: RCq decide **0.780** contra 0.335
de RC. El `tau_lo` mediano por secuencia sale **+0.325** contra −1.114 del global, porque la ventana
previa es casi toda presente y su percentil 10 es el borde bajo de los **presentes**, no el corte
entre clases. El descriptivo es lo más transferible: sólo **2 de 27** secuencias (`Jet5`, `Sam`)
tienen 5 o más ausentes entre los 100 primeros, o sea que en las otras 25 una banda por secuencia
**supervisada** no sería construible ni con etiquetas. La predicción arriesgada del §4 salió entera
salvo la dispersión de `tau_hi` en RDq. Lectura completa en
[`50-en-vuelo-no-hay-etiquetas-y-la-ventana-previa-casi-no-tiene-ausencias.md`](50-en-vuelo-no-hay-etiquetas-y-la-ventana-previa-casi-no-tiene-ausencias.md).
