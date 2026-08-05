# Pre-registro: ¿alguna señal que el seguidor ya registra ve la identidad?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:44Z (Madrid), antes de escribir `analysis/id_channels.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 38 midió que `conf` es ciega a la identidad: `auc_id` mediano 0.549 sobre 27 secuencias,
donde `auc_id` es el AUC del canal separando, **dentro de los fotogramas presentes**, los que tienen
la caja sobre el objetivo de los que no. La nota 40 cerró que el canal tampoco mejora al controlar la
caja ni codifica tamaño, y dejó un cabo suelto: en los dos fotogramas de `BreakfastClub` que se
miraron, `conf_cos` iba **al revés** que `conf`.

La pregunta que queda antes de gastar píxeles en un descriptor de apariencia nuevo es si alguna señal
que el seguidor **ya escribe en el JSON** ve la identidad. Hay dos candidatas y ninguna se ha medido
contra el objetivo de identidad:

- **`conf_cos`**, el coseno contra la plantilla del fotograma 0. La nota 31 lo midió como sustituto de
  presencia (cruza de dominio mejor que el pico) y la nota 32 midió que una puerta construida sobre él
  no decide más. Como detector de **identidad** no se ha probado nunca, y es justo lo que un coseno
  contra la plantilla inicial debería saber hacer.
- **`bloat`**, el área de la caja dividida por la mediana de las últimas 30, que la nota 36 usó para
  la clase REVENTON de su taxonomía. Si la caja se hincha o se encoge al cambiar de objeto, la
  geometría ya lleva la señal y sale gratis.

Es la primera tanda del arco que busca **otro canal** en vez de otra regla sobre `conf`.

## 2. Qué se mide

Un brazo, `asym_b`; los dos conjuntos, TLP con p y UAV123 descriptivo. La banda no interviene: se
comparan canales, no reglas.

Sólo entran fotogramas **presentes con caja** y `conf` finita, como en la nota 38. Sobre ellos:

- **`en_objetivo`** = `iou_gt >= 0.5`, el corte de las notas 38 y 39.
- **`bloat`** = área de la caja entre la **mediana de las áreas de las 30 cajas anteriores**, sobre el
  índice de fotograma en bruto. Sin 30 previas no está definido y ese fotograma no entra en `bloat`.
  La ventana de 30 y la definición son las de `analysis/false_present.py`, que ya está sellado.
- **`auc_id(canal)`** = AUC del canal separando en-objetivo de fuera-de-objetivo dentro de esos
  fotogramas. Para `bloat` se toma el AUC del **valor absoluto de `log(bloat)`**, invertido, porque
  hinchar y encoger son las dos anómalas y un AUC crudo las cancelaría: el canal es "cuánto se ha
  deformado", no "cuánto ha crecido".

Mínimo **5** fotogramas de cada clase por secuencia, como en la nota 38; las que no lleguen se
declaran por nombre.

## 3. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo sobre las diferencias por secuencia. Nunca
diferencia de medianas.

| id | contraste | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **U1** | `auc_id(conf_cos)` − `auc_id(conf)` | TLP | mediana **>= +0.05** y gana en **>= 19** con q < 0.05 -> **"el coseno ve algo de identidad"**; `abs(mediana) < 0.02` -> **"el coseno tampoco la ve"**; en medio -> "intermedio" |
| **U2** | `auc_id(bloat)` − `auc_id(conf)` | TLP | mismos umbrales -> **"la geometría ve algo de identidad"** / **"la geometría tampoco la ve"** / "intermedio" |

**Familia Holm de 2: U1 y U2.** UAV123 va con las mismas columnas y **sin p**.

Descriptivo y sin p, porque es el número que decide si merece la pena seguir: el `auc_id` **absoluto**
de los tres canales sobre TLP. Un canal por debajo de 0.60 no sirve para construir nada aunque gane el
contraste pareado.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: U1 sale "intermedio" con mediana entre +0.02 y +0.06, y U2 sale "la
  geometría ve algo de identidad" con mediana entre +0.05 y +0.12.** Es decir: el coseno algo mejor
  que el pico pero no lo bastante, y la deformación de la caja como la mejor de las tres. `auc_id`
  absoluto: `conf` 0.549 (ya medido), `conf_cos` 0.55 a 0.62, `bloat` 0.58 a 0.68.
- Ninguno de los tres llegará a 0.75, que sería el mínimo para construir una regla útil encima.
- Secuencias fuera por los mínimos: **0 a 3** de las 27. Cuarta corrección seguida de esta estimación
  (notas 35, 36, 38 y 40 fallaron, las dos últimas por sobradas), y ahora ya con el motivo entendido:
  los mínimos de 5 no filtran casi nada en estos conjuntos.
- Si U2 sale positivo y `auc_id(bloat)` pasa de 0.60, la tanda siguiente es una regla de deformación,
  no un descriptor de apariencia. Si los tres se quedan por debajo, el arco de la puerta se cierra y
  lo que queda cuesta píxeles.

## 5. Autocomprobante

`analysis/id_channels.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- `auc_id(conf)` mediano en TLP = **0.549**, el número de la nota 38. Si no sale, el cargador no es el
  mismo y la tanda no se reporta.
- `bloat` = 1.0 exacto para una caja de área constante (caso sintético).
- AUC sintético 1.0 y 0.5.

## 6. Verificación visual

**Obligatoria.** Del canal que salga **mejor** en el `auc_id` absoluto del §3, la secuencia con su
`auc_id` más alto, y en ella los dos fotogramas presentes que ese canal separa mejor: el de valor más
alto entre los **fuera de objetivo** y el de valor más extremo entre los **en objetivo**, en la misma
imagen. Si el canal ve identidad, la diferencia debe ser visible.

Si la imagen contradice lo que dice la tabla, manda la imagen y la nota lo dice. Si no se puede
producir, la nota dirá "no se pudo verificar, sin fotograma".

## 7. Reglas de veredicto

1. La ventana de 30, el corte `iou_gt >= 0.5`, los mínimos de 5 y las definiciones del §2 son los del
   código, y el código se sella con este documento. Prosa contra código discrepante es **fallo de
   proceso: se anota, no se resuelve a posteriori**. Van diez en el barrido; la undécima también.
2. Ninguna secuencia se retira después de ver su número. Las que no lleguen a los mínimos se declaran
   **por nombre**.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
4. Los cortes no se mueven y no se prueba ningún otro canal derivado.
5. No se toca ningún módulo anterior de `analysis/`; este script importa lo que necesite.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| U1 | `auc_id(conf_cos)` − `auc_id(conf)` | TLP | 27 | +0.114 (gana 22/27) | 1.2e-03 | el coseno ve algo de identidad |
| U2 | `auc_id(bloat)` − `auc_id(conf)` | TLP | 27 | +0.125 (gana 21/27) | 1.2e-03 | la geometría ve algo de identidad |

Niveles absolutos de `auc_id` (el número que decide, §3): en TLP `conf` 0.549, `conf_cos` **0.693**,
deformación **0.727**; en UAV123 0.593, 0.709 y 0.669 — ahí el orden entre los dos canales se invierte.
Ninguno llega a 0.75. Ninguna secuencia de TLP fuera de los mínimos; en UAV123 quedan fuera cinco
(`person10`, `person19_1`, `person19_2`, `person7_1`, `person8_1`) por menos de 5 fotogramas fuera de
objetivo, y una sexta en la columna de deformación. La verificación visual del §6 se hizo sobre
`PolarBear2` (f1034 contra f1582) y confirma el mecanismo. El §2 de este documento atribuye la ventana
de 30 a `analysis/false_present.py`, que no la usa: **fallo de proceso 11**, anotado en la nota y no
corregido aquí, según la regla 1 del §7. Lectura completa en
[`41-dos-canales-gratis-si-ven-la-identidad-y-conf-no.md`](41-dos-canales-gratis-si-ven-la-identidad-y-conf-no.md).
