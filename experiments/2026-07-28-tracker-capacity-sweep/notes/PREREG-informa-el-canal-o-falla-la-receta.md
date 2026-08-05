# Pre-registro: ¿el canal geométrico no informa, o es la receta la que no le vale?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T09:29Z (Madrid), antes de escribir `analysis/geom_auc.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

Las notas 46 y 47 miden lo mismo dos veces con distinto envoltorio y las dos dan negativo: sin signo
el canal geométrico no aporta nada sobre el coseno (+0.002), y con signo lo empeora (−0.250, −0.281).
Pero el §5 de la nota 47 enseña, en dos fotogramas concretos de `Billiards2`, que **el signo separa
el ausente del presente con margen enorme** (+5.042 contra −5.880). Las dos cosas no encajan si la
pregunta es una sola, y es que son dos:

1. **¿informa el canal?** — pregunta de canal, se contesta con AUC, sin umbrales.
2. **¿sabe usarlo la receta de percentiles 10/95?** — pregunta de regla, ya contestada dos veces: no.

Todo el arco desde la nota 43 mezcla las dos. Esta tanda las separa y cuesta cero. Es el residuo que
el §8 de la nota 47 deja escrito como "el experimento siguiente evidente".

Importa para el despliegue: si el canal informa y sólo falla el umbral, el residuo abierto del arco
es **probar otra forma de puerta**; si el canal no informa, el arco cierra y la recomendación
—una puerta sobre `z(conf_cos)`— queda sin competencia.

## 2. Qué se mide

`analysis/geom_auc.py` **importa** `split_channels` de `gate_ablation.py`, `signed`/`add_signed`/
`load_signed` de `signed_geom.py`, `load_arm` de `gate_arm_s.py` y `roc_auc` de `presence.py`, y no
toca ningún módulo anterior.

Por secuencia, sobre **exactamente los mismos fotogramas** de las notas 46 y 47 (caja, `conf`,
`conf_cos` y deformación definidas), el AUC de presencia (`roc_auc(pres, canal)`) de:

- `conf` — el listón desplegado.
- `conf_cos` — el canal que la nota 46 recomienda.
- `deform` = `−|log(area/mediana de 30)|` — el canal sin signo.
- `g_sig` = `log(area/mediana de 30)` — el canal con signo.

**Sin umbrales, sin bandas, sin abstención.** El AUC no depende de la calibración, que es justo la
variable que las notas 46 y 47 tenían dentro.

**Aviso de dirección, sellado antes de correr.** El AUC es sensible al signo: 0.5 es no informar, y
**0.3 informa exactamente igual que 0.7, con la orientación invertida**. Por eso el contraste X2 se
define sobre `abs(auc − 0.5)` y no sobre `auc`. Un `g_sig` con AUC bajo y estable sería un canal
informativo mal orientado, no un canal sordo, y se diría así.

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: X1 y X2.** Pareado por secuencia, Wilcoxon, sobre TLP `asym_b` (n 27).

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **X1** | `abs(auc(g_sig) − 0.5)` − `abs(auc(deform) − 0.5)` | mediana **>= +0.03** con q < 0.05 -> **"el signo sí informa más que el valor absoluto"**; mediana **<= −0.03** con q < 0.05 -> **"el valor absoluto informa más"**; `abs(mediana) < 0.015` -> **"da igual el signo"**; en medio -> "intermedio" |
| **X2** | `abs(auc(g_sig) − 0.5)` contra **0**, o sea Wilcoxon de una muestra | mediana **>= +0.05** con q < 0.05 -> **"el canal con signo informa"**; `< 0.05` o q >= 0.05 -> **"no se puede afirmar que informe"** |

X2 es la pregunta que decide el residuo del arco. X1 dice si el signo, a nivel de canal, aporta.

Descriptivo y sin p: la tabla de los cuatro AUC por brazo y conjunto (TLP `asym_b`, TLP `asym_s`,
UAV123 `asym_b`), y el **conteo de secuencias con `auc(g_sig) < 0.5`**, que es la medida directa de
si la orientación del canal es estable o cambia de secuencia a secuencia. Ese conteo es la
explicación candidata del fracaso de la regla y va sin p.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: X2 sale positivo con mediana entre +0.08 y +0.18, y X1 sale "intermedio"
  o "da igual el signo".** O sea: espero que el canal **sí informe** y que el signo apenas cambie
  cuánto, porque el AUC del canal sin signo ya se midió alto en la nota 43.
- **El conteo de `auc(g_sig) < 0.5` sale entre 8 y 16 de 27**, o sea cerca de la mitad. Ésa es mi
  hipótesis del mecanismo: la orientación del canal con signo **no es estable entre secuencias**
  (depende de si el modo de fallo típico de esa secuencia es hincharse o colapsar), y por eso una
  banda global no puede funcionar aunque cada secuencia por separado lleve señal.
- `auc(conf_cos)` mediano en TLP `asym_b`: **0.78 ± 0.02**, porque la nota 31 §6 midió 0.781 sobre una
  población de fotogramas parecida. Si sale muy lejos, la población no es la misma y se dice.

## 5. Autocomprobante

`analysis/geom_auc.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- `auc_pres(conf)` mediano en TLP `asym_b` dentro de **0.02** de **0.663** (nota 31 §6) y
  `auc_pres(conf_cos)` dentro de **0.02** de **0.781**. Los fotogramas no son idénticos a los de
  aquella nota, así que la tolerancia es de 0.02 y **se declara aquí**, no después.
- `roc_auc` con un canal sintético perfectamente separable da **1.0**, e invertido **0.0**.
- `abs(auc(g_sig) − 0.5)` y `abs(auc(deform) − 0.5)` calculados sobre las mismas 27 secuencias.

## 6. Verificación visual

**No aplica y se dice en la nota:** esta tanda no produce ni consume píxeles nuevos, sólo reordena
números ya medidos sobre fotogramas ya inspeccionados en las notas 46 y 47. La nota llevará la frase
"Sin verificación visual de esta tanda".

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van trece en el
   barrido (la decimotercera, en el §2 de la nota 47).
2. **Nada se ajusta sobre TLP.** El AUC no tiene constantes que ajustar; si aparece una, es fallo.
3. Los brazos no se juntan para ganar n.
4. Ninguna secuencia se retira después de ver su número.
5. n = 27 en la celda que lleva la p: por encima del mínimo de 25, pero **una sola celda**, y las
   demás son las mismas secuencias.
6. No se toca ningún módulo anterior de `analysis/`.
7. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| X1 | `abs(auc(g_sig) − 0.5)` − `abs(auc(deform) − 0.5)` | TLP `asym_b` | 27 | **−0.149** | 3.0e-05 | el valor absoluto informa más |
| X2 | `abs(auc(g_sig) − 0.5)` contra 0 | TLP `asym_b` | 27 | **+0.096** | 3.0e-08 | el canal con signo informa |

Las dos a la vez: el canal con signo **informa** pero **el triple menos** que el mismo canal sin
signo (0.096 contra 0.306 de `abs(auc−0.5)`). El descriptivo da el porqué: en **17 de 27** secuencias
`auc(g_sig)` cae por debajo de 0.5, o sea la orientación se invierte de una secuencia a otra, y por
eso ninguna constante global puede usarla. La estimación del §4 sobre ese conteo (8 a 16) es la que
más se acercó; la de X1 falló. Lectura completa en
[`48-el-canal-informa-la-receta-no-le-vale-y-la-orientacion-cambia-de-secuencia.md`](48-el-canal-informa-la-receta-no-le-vale-y-la-orientacion-cambia-de-secuencia.md).
