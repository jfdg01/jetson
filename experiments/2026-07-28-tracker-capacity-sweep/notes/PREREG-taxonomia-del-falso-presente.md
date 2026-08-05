# Pre-registro: taxonomía del falso "presente"

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:14Z (Madrid), antes de escribir `analysis/false_present.py`. Sello
corregido: ver la nota 36 §2.
**Estado:** CORRIDO. Resultados en el §9.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 35 intentó separar anclaje de deriva con el desplazamiento del centro de la caja y falló por
un motivo que su §5 dejó documentado con una imagen: **el desplazamiento es ciego al tamaño**. Una
caja que se traga la escena tiene el centro clavado, así que puntúa como "anclada" siendo un tercer
fallo distinto. En `Billiards2` esa caja llegaba a 286 veces el área inicial.

El §8 de esa nota nombra el instrumento que sí lo separaría —IoU contra la última caja presente, que
penaliza a la vez el desplazamiento y el reventón— y explícitamente no lo calculó por no estar
pre-registrado. Esto lo pre-registra.

Cambia además el diseño en un punto que la nota 35 demostró que estaba mal: **no habrá contraste
pareado entre dos grupos**. Exigir 3 fotogramas por encima de `tau_hi` y 3 por debajo de `tau_lo` en
la misma secuencia dejó n en 15 y en 10. Aquí sólo hace falta el grupo que interesa, el de los falsos
"presente", así que n se recupera.

## 2. Qué se clasifica

Un brazo, `asym_b`; los umbrales **desplegados** (`tau_lo` 0.3920, `tau_hi` 0.7293). Las 27
secuencias de TLP y las 33 de UAV123 con hueco.

Población: los **fotogramas ausentes con `conf > tau_hi`** — exactamente los que engañan a la puerta,
que es lo que hay que explicar. Como en la nota 35, hace falta un fotograma presente anterior del que
colgar la referencia; los que no lo tienen se descartan.

Para cada uno, dos medidas contra la última caja presente:

- **`iou`** = intersección sobre unión de la caja actual con la última caja presente.
- **`ratio`** = área de la caja actual dividida por el área de la caja del **fotograma 0**, que es la
  caja de inicialización y por tanto la única referencia de tamaño que no se ha degradado.

Y una clasificación en tres clases **excluyentes y evaluadas en este orden**, que se fija aquí:

| clase | condición | qué significa |
| --- | --- | --- |
| **REVENTÓN** | `ratio > 4` | la caja se ha comido la escena; ni está anclada ni ha derivado |
| **ANCLAJE** | `iou >= 0.5` | sigue solapando donde estaba el objetivo |
| **DERIVA** | resto (`iou < 0.5`, tamaño sano) | se ha ido a otro sitio |

El orden importa y por eso se fija: una caja reventada puede tener IoU alto con la última presente
por pura inclusión, así que REVENTÓN se evalúa primero o la clase se contamina.

Los dos cortes, `ratio > 4` y `iou >= 0.5`, no se mueven después. El 4 viene de la tabla post-hoc de
la nota 35 §6, que ya lo usó para contar secuencias; el 0.5 es el corte de solapamiento habitual del
barrido.

## 3. Métricas

Por secuencia: la **proporción** de sus fotogramas falsos-presentes en cada una de las tres clases.
Una secuencia necesita al menos **5** de esos fotogramas para entrar; con menos, una proporción sobre
tres clases no significa nada. Las que no lleguen se declaran por nombre.

Descriptivo, sin p: las tres proporciones agregadas sobre todos los fotogramas de cada conjunto, y la
mediana de `iou` y de `ratio`.

## 4. Hipótesis, umbrales y familia

| id | pregunta | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **X1** | ¿es ANCLAJE la clase mayoritaria de la secuencia (proporción > 0.5)? | TLP | sí en **>= 19** de las que entren y binomial contra p = 0.5 con q < 0.05 -> **"anclaje domina"**; sí en <= 8 -> **"anclaje no domina"**; en medio -> "intermedio" |
| **X2** | lo mismo | UAV123 | mismo umbral |

**Familia Holm de 2: X1 y X2.** Todo lo demás es descriptivo y va sin p.

Prueba binomial de dos colas contra p = 0.5, y no Wilcoxon, porque aquí no hay dos condiciones que
parear: es una proporción por secuencia contra un valor de referencia.

## 5. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: X1 sale "anclaje domina"**, con ANCLAJE entre el 50% y el 70% de los
  fotogramas agregados de TLP, REVENTÓN entre el 15% y el 30%, y DERIVA por debajo del 20%.
- Secuencias que no lleguen a 5 fotogramas falsos-presentes: **entre 4 y 10** de las 27. Esta
  estimación se hace **después** de haber fallado la equivalente en la nota 35 por un factor de dos,
  así que se ensancha a propósito; si vuelve a fallar, es que sigo sin entender la distribución y hay
  que decirlo.
- `iou` mediano: **0.3-0.6**. `ratio` mediano: **1.2-2.0**, coherente con la tabla post-hoc de la
  nota 35 §6.
- Si DERIVA resulta ser la clase mayoritaria, todo el arco de notas 32 a 35 ha estado buscando en el
  sitio equivocado: el problema no sería que el pico sobrevive a la ausencia sino que el seguidor
  cambia de objeto, que es un fallo de seguimiento y no de puerta.

## 6. Autocomprobante

`analysis/false_present.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- `iou` = 1.0 para dos cajas idénticas y 0.0 para dos disjuntas (caso sintético, no datos).
- Sobre `Billiards2`, la secuencia que la nota 35 §5 abrió y miró: **más del 90%** de sus
  falsos-presentes clasificados REVENTÓN. Si eso no sale, el clasificador no reproduce lo que ya se
  vio en la imagen y la tanda no se reporta.

## 7. Verificación visual

**Obligatoria, y de dos casos, no de uno.** La nota 35 §5 demostró que elegir un solo fotograma por
un criterio extremo sesga hacia el fallo que ese criterio favorece. Así que se abren con
`analysis/peek.py`, y se fija aquí:

- el fotograma de `conf` más alta de la secuencia con **mayor** proporción de ANCLAJE;
- el fotograma de `conf` más alta de la secuencia con **mayor** proporción de DERIVA.

Uno por clase, y ninguno de REVENTÓN, que ya se miró en la nota 35. Si la imagen contradice la clase
que le asigna la tabla, manda la imagen y la nota lo dice. Si no se puede producir, la nota dirá "no
se pudo verificar, sin fotograma" y la clase queda como hipótesis.

## 8. Reglas de veredicto

1. Los cortes del §2 y los umbrales del §4 son los del código, y el código se sella con este
   documento. Prosa contra código discrepante es **fallo de proceso: se anota, no se resuelve a
   posteriori**. Van seis en el barrido; la séptima también.
2. Ninguna secuencia se retira después de ver su número. Las que no lleguen a 5 fotogramas se
   declaran **por nombre**.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice, como en las
   notas 33, 34 y 35.
4. Los cortes `ratio > 4`, `iou >= 0.5` y el mínimo de 5 fotogramas no se mueven.
5. No se tocan `presence.py`, `presence_band.py`, `gate_transfer.py`, `abstention.py`,
   `tau_hi_sweep.py` ni `absent_high.py`.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 9. Resultados

| id | pregunta | conjunto | n | secuencias con ANCLAJE > 0.5 | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| X1 | ¿domina ANCLAJE? | TLP | 14 | 4/14 | 1.8e-01 | anclaje no domina |
| X2 | ¿domina ANCLAJE? | UAV123 | 8 | 1/8 | 1.4e-01 | anclaje no domina |

Las dos celdas caen por debajo del mínimo de 25 y por la regla 3 del §8 son **descriptivas**. La
clase mayoritaria es **DERIVA** (61.3% de los fotogramas de TLP, 79.6% de los de UAV123), que es el
caso que el §5 marcó como "todo el arco de notas 32 a 35 ha estado buscando en el sitio equivocado".
Las dos verificaciones visuales del §7 **confirman** la clase que les asigna la tabla, al revés que
en la nota 35. Lectura completa en
[`36-el-falso-presente-es-deriva-no-anclaje.md`](36-el-falso-presente-es-deriva-no-anclaje.md).
