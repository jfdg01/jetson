# Pre-registro: ¿los dos canales que ven la identidad son el mismo, y juntos cruzan el 0.75?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:51Z (Madrid), antes de escribir `analysis/id_combo.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 41 encontró dos canales gratis que ven la identidad mejor que `conf`: `conf_cos` (`auc_id`
mediano 0.693 en TLP) y la deformación de la caja (0.727). Su §6 dejó explícito lo que no midió:

> **Si los dos canales son redundantes entre sí.** `conf_cos` y la deformación pueden estar viendo el
> mismo fallo. No hay ni una correlación entre ellos ni un canal combinado; no estaba pre-registrado.

Importa por dos motivos y los dos son operativos. Si son redundantes, sólo hay **un** hallazgo en la
nota 41 y sobra implementar dos. Si son independientes, combinarlos es la única vía barata que queda
para cruzar el **0.75** que el pre-registro de la nota 41 fijó como mínimo para construir una regla
encima, y que ninguno de los dos alcanzó por separado.

Es la última pregunta que se puede responder sin gastar píxeles nuevos.

## 2. Qué se mide

Un brazo, `asym_b`; los dos conjuntos, TLP con p y UAV123 descriptivo. Mismo cargador que la nota 41:
sólo fotogramas **presentes con caja** y `conf` finita, `en_objetivo` = `iou_gt >= 0.5`, mínimo **5**
de cada clase por secuencia. `analysis/id_combo.py` importa de `analysis/id_channels.py` y no lo toca.

Los dos canales de la nota 41, con su orientación ya fijada allí: `cos` = `conf_cos` tal cual, `def` =
**menos** el valor absoluto de `log(bloat)` (más deformación = más probable fuera de objetivo).

- **`rho_canales`** = Spearman entre `cos` y `def` **por secuencia**, sobre los fotogramas presentes
  donde los dos están definidos. Mide redundancia. Se declara el **valor con signo**, no su absoluto:
  los dos están orientados para que "alto" signifique "en objetivo", así que redundante = positivo.
- **`combo`** = media de los **rangos normalizados** de `cos` y `def` dentro de la secuencia
  (`scipy.stats.rankdata` sobre los presentes con las dos definidas, cada uno a [0, 1], y la media).
  Rangos y no valores porque las escalas no son comparables y no se va a ajustar ningún peso — un peso
  ajustado sobre estas mismas secuencias sería elegir el clasificador después de ver el resultado.
- **`auc_id(combo)`**, con la misma definición de la nota 41.

`auc_id(cos)` y `auc_id(def)` se recalculan **sobre el subconjunto común** de fotogramas donde las dos
están definidas, para que la comparación con `combo` sea sobre los mismos fotogramas. Los números de
la nota 41 (0.693 y 0.727) están sobre poblaciones ligeramente distintas y **no** son la referencia
del contraste; se imprimen al lado para que se vea cuánto cambia.

## 3. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo sobre las diferencias por secuencia.

| id | contraste | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **X1** | `rho_canales` | TLP | mediana **>= +0.30** con q < 0.05 -> **"los dos canales son en buena parte el mismo"**; `abs(mediana) < 0.10` -> **"son independientes"**; en medio -> "solapan en parte" |
| **X2** | `auc_id(combo)` − `max(auc_id(cos), auc_id(def))` por secuencia | TLP | mediana **>= +0.03** y gana en **>= 19** de 27 con q < 0.05 -> **"combinar compra algo"**; `abs(mediana) < 0.01` -> **"combinar no compra nada"**; en medio -> "intermedio" |

**Familia Holm de 2: X1 y X2.** UAV123 va con las mismas columnas y **sin p**.

X2 se compara contra el **mejor de los dos por secuencia**, no contra la media ni contra un canal
fijo: es el listón exigente y el honesto, porque en producción se elegiría el mejor canal.

Descriptivo y sin p, el número que decide si el arco sigue: el `auc_id(combo)` **mediano absoluto**
sobre TLP contra el **0.75** del pre-registro de la nota 41. Se declara si lo cruza o no, y no se mueve
el listón.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: X1 sale "solapan en parte" con `rho_canales` mediano entre +0.10 y +0.25, y
  X2 sale "combinar compra algo" con mediana entre +0.03 y +0.07.** Razón: miden cosas distintas
  —apariencia contra geometría— pero fallan a la vez en el mismo evento (la caja se va y se hincha en
  el mismo fotograma), así que algo de correlación tiene que haber.
- **`auc_id(combo)` mediano en TLP: 0.74 a 0.79.** O sea, en el borde del 0.75; con la información
  disponible no me atrevo a decir de qué lado cae.
- Secuencias fuera por los mínimos: **0 a 2** de las 27, por el motivo entendido en la nota 41 (los
  mínimos de 5 no filtran donde las poblaciones son grandes); en UAV123, **5 o 6** de 33, las mismas
  que allí.
- Si X1 sale "son en buena parte el mismo", la nota 41 tiene **un** hallazgo y no dos, y la nota lo
  dirá con esas palabras.
- Si `auc_id(combo)` no cruza 0.75, el arco de canales gratis se cierra con dos candidatos mediocres y
  lo siguiente cuesta píxeles. Si lo cruza, la tanda siguiente es una puerta construida sobre `combo`,
  con el aviso de la nota 32 por delante: un canal mejor no garantiza una regla mejor.

## 5. Autocomprobante

`analysis/id_combo.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- `auc_id(conf)` mediano en TLP = **0.549** (nota 38 y nota 41): mismo cargador.
- Spearman = 1.0 exacto para dos vectores monótonos sintéticos, y `combo` de un canal consigo mismo
  reproduce su propio `auc_id` exacto (caso sintético: si `cos` == `def`, `auc_id(combo)` = `auc_id(cos)`).
- AUC sintético 1.0 y 0.5.

## 6. Verificación visual

**Obligatoria.** De la secuencia de TLP donde `combo` **más gana** al mejor de los dos canales
sueltos, los dos fotogramas presentes que `combo` ordena bien y el canal perdedor ordena mal: el de
`combo` más alto entre los **en objetivo** y el de `combo` más bajo entre los **fuera de objetivo**,
en la misma imagen, con los dos canales impresos.

Si la imagen contradice lo que dice la tabla, manda la imagen y la nota lo dice. Si no se puede
producir, la nota dirá "no se pudo verificar, sin fotograma".

## 7. Reglas de veredicto

1. La ventana de 30, el corte `iou_gt >= 0.5`, los mínimos de 5, la media de rangos y las definiciones
   del §2 son los del código, y el código se sella con este documento. Prosa contra código discrepante
   es **fallo de proceso: se anota, no se resuelve a posteriori**. Van once en el barrido; la
   duodécima también.
2. Ninguna secuencia se retira después de ver su número. Las que no lleguen a los mínimos se declaran
   **por nombre**.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
4. **No se ajusta ningún peso** entre los dos canales, ni se prueba ninguna otra combinación. Media de
   rangos o nada.
5. No se toca ningún módulo anterior de `analysis/`; este script importa lo que necesite.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| X1 | `rho_canales` | TLP | 27 | +0.135 (positivo 24/27) | 2.9e-04 | solapan en parte |
| X2 | `auc_id(combo)` − mejor suelto | TLP | 27 | −0.017 (gana 12/27) | 9.5e-02 | intermedio |

Nivel absoluto: `auc_id(combo)` mediano en TLP **0.712**, que **no cruza** el listón de 0.75. En
UAV123, 0.743 por columna, pero esa comparación no es la del contraste (X2 va contra el mejor canal de
cada secuencia). Ninguna de las 27 de TLP fuera de los mínimos; en UAV123 seis (`car11`, `person10`,
`person19_1`, `person19_2`, `person7_1`, `person8_1`). La verificación visual del §6 se hizo sobre
`KinBall1` (f67 contra f3226) y confirma el mecanismo. Lectura completa en
[`42-los-dos-canales-solapan-poco-y-aun-asi-juntarlos-no-sube.md`](42-los-dos-canales-solapan-poco-y-aun-asi-juntarlos-no-sube.md).
