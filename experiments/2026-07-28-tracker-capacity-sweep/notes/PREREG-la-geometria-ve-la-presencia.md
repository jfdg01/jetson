# Pre-registro: ¿la deformación de la caja ve también la presencia, y le añade algo al coseno?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:55Z (Madrid), antes de escribir `analysis/deform_presence.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

Las notas 41 y 42 midieron los canales contra la **identidad** (caja sobre el objetivo o no, dentro de
los fotogramas presentes). La deformación de la caja salió la mejor de las tres, `auc_id` 0.727 en TLP.
Pero la banda desplegada no decide identidad: decide **presencia**, y ahí el ranking ya está medido y
es otro. La nota 31 §6 dejó los niveles de presencia sobre TLP `asym_b`: `conf` 0.663 y **`conf_cos`
0.781**. El coseno es, con diferencia, el mejor sustituto de presencia conocido.

Lo que **no** está medido en ninguna nota es la deformación como canal de **presencia**. La pregunta
importa porque es geométrica y barata, y porque la nota 42 mostró que los dos canales solapan poco
(Spearman +0.135): si la deformación viera algo de presencia que el coseno no ve, la conjunción sería
la primera mejora real sobre el 0.781, que es el techo del barrido desde la nota 31.

Contra el riesgo obvio de estar repitiendo trabajo: la nota 31 midió `conf` y `conf_cos` como
sustitutos de presencia y la nota 32 midió que una puerta sobre el coseno no decide más. Ninguna de
las dos tocó la geometría de la caja. La nota 42 midió la combinación de los dos canales, pero contra
**identidad**, no contra presencia, y con el mejor-por-secuencia como listón.

## 2. Qué se mide

Un brazo, `asym_b`; los dos conjuntos, TLP con p y UAV123 descriptivo.

Un fotograma es **presente** si la verdad fundamental existe, **ausente** si no, y en los dos casos
entra sólo si el seguidor devolvió caja con `conf` finita. Es la definición de presencia de las notas
30, 31 y 40, no la de identidad de las notas 41 y 42.

- **`deform`** = **menos** el valor absoluto de `log(bloat)`, con `bloat` = área de la caja entre la
  mediana de las **30 áreas anteriores** sobre el índice de fotograma en bruto, la definición sellada
  en el pre-registro de la nota 41. Orientado para que alto = presente. Sin 30 previas no está
  definido y ese fotograma no entra.
- **`auc_pres(canal)`** = AUC del canal separando presentes de ausentes por secuencia.
- **`combo`** = media de los **rangos normalizados** de `conf_cos` y `deform` dentro de la secuencia,
  la misma construcción sellada en el pre-registro de la nota 42. **No se ajusta ningún peso.**

Mínimo **5** presentes y **5** ausentes por secuencia con las dos definidas; las que no lleguen se
declaran por nombre.

## 3. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo sobre las diferencias por secuencia.

| id | contraste | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **Y1** | `auc_pres(deform)` − `auc_pres(conf_cos)` | TLP | mediana **>= +0.05** y gana en **>= 19** de 27 con q < 0.05 -> **"la geometría es mejor sustituto de presencia que el coseno"**; mediana **<= −0.05** -> **"la geometría es peor"**; `abs(mediana) < 0.05` -> "empatan" |
| **Y2** | `auc_pres(combo)` − `auc_pres(conf_cos)` | TLP | mediana **>= +0.03** y gana en **>= 19** de 27 con q < 0.05 -> **"la geometría le añade algo al coseno"**; `abs(mediana) < 0.01` -> **"no le añade nada"**; en medio -> "intermedio" |

**Familia Holm de 2: Y1 e Y2.** UAV123 va con las mismas columnas y **sin p**.

Y2 es el contraste que decide, y va contra el **coseno solo**, no contra el mejor de los dos: el coseno
es lo que se desplegaría hoy y es el listón que hay que batir. Y1 existe para saber si un eventual
positivo de Y2 viene de que la geometría es buena por sí sola o de que aporta algo distinto.

Descriptivo y sin p: el nivel absoluto de `auc_pres(combo)` sobre TLP contra el **0.781** del coseno
en la nota 31 §6.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: Y1 sale "la geometría es peor" con mediana entre −0.05 y −0.15, e Y2 sale
  "intermedio" con mediana entre +0.01 y +0.03.** Razón: la deformación detecta que la caja se ha ido,
  que es un fallo de identidad; cuando el objeto sale de plano el seguidor puede seguir devolviendo
  una caja perfectamente estable sobre lo que sea, y entonces la geometría no dice nada. Pero solapa
  poco con el coseno (nota 42), así que algo debería añadir.
- **`auc_pres(deform)` mediano en TLP: 0.58 a 0.68.** Por debajo del coseno y por encima de la moneda.
- **`auc_pres(combo)` mediano en TLP: 0.77 a 0.82**, o sea rozando el 0.781 por los dos lados.
- Secuencias fuera por los mínimos: **0 a 3** de las 27; en UAV123, **1 a 6** de 33. La restricción
  binding es el número de **ausentes**, como en la nota 40 (`uav6`), no el de presentes.
- Si Y1 sale "peor" e Y2 "no le añade nada", el techo de 0.781 de la nota 31 sigue en pie sin haber
  encontrado nada que lo mueva, y el arco de los canales gratis se cierra del todo.

## 5. Autocomprobante

`analysis/deform_presence.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- **`auc_pres(conf_cos)` mediano en TLP `asym_b` = 0.781**, el número de la nota 31 §6, y
  **`auc_pres(conf)` = 0.663**, el de las notas 31 y 40. Si no salen los dos, el cargador no es el
  mismo y la tanda no se reporta.
- `deform` = 0.0 exacto para área constante (caso sintético).
- AUC sintético 1.0 y 0.5.

## 6. Verificación visual

**Obligatoria.** De la secuencia de TLP donde `deform` tenga su `auc_pres` **más alto**, un fotograma
**ausente** de `deform` extremo (caja muy deformada) y un fotograma **presente** de `deform` 0, en la
misma imagen. Si la geometría ve presencia, el ausente debe enseñar una caja disparatada sobre el
fondo.

Si la imagen contradice lo que dice la tabla, manda la imagen y la nota lo dice. Si no se puede
producir, la nota dirá "no se pudo verificar, sin fotograma".

## 7. Reglas de veredicto

1. La ventana de 30, los mínimos de 5, la media de rangos y las definiciones del §2 son los del
   código, y el código se sella con este documento. Prosa contra código discrepante es **fallo de
   proceso: se anota, no se resuelve a posteriori**. Van once en el barrido; la duodécima también.
2. Ninguna secuencia se retira después de ver su número. Las que no lleguen a los mínimos se declaran
   **por nombre**.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
4. **No se ajusta ningún peso** ni se prueba ninguna otra combinación ni ningún otro canal.
5. No se toca ningún módulo anterior de `analysis/`; este script importa lo que necesite.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| Y1 | `auc_pres(deform)` − `auc_pres(conf_cos)` | TLP | 27 | +0.001 (gana 14/27) | 5.6e-01 | empatan |
| Y2 | `auc_pres(combo)` − `auc_pres(conf_cos)` | TLP | 27 | +0.043 (gana 20/27) | 2.8e-03 | la geometría le añade algo al coseno |

Nivel absoluto: `auc_pres(combo)` mediano en TLP **0.862**, que **supera** el 0.781 del coseno en la
nota 31 §6. UAV123 replica la dirección (0.709 a 0.758, sin p). Ninguna secuencia fuera de los mínimos
en ninguno de los dos conjuntos. La verificación visual del §6 se hizo sobre `MotorcycleChase` (f106
contra f1887) y confirma el mecanismo. Sigue siendo un AUC de canal y no una puerta. Lectura completa
en [`43-la-geometria-si-le-anade-algo-al-coseno-y-rompe-el-techo-de-la-nota-31.md`](43-la-geometria-si-le-anade-algo-al-coseno-y-rompe-el-techo-de-la-nota-31.md).
