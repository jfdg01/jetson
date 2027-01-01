# El falso "presente" es deriva a otro objeto, no anclaje al fondo

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:14Z -> 2026-08-05T08:20Z
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON ya commiteados
**Datos:** `raw/tlp-presence27/` (27 de TLP) y `raw/asym-lt/` (33 de UAV123 con hueco)
**Código:** `analysis/false_present.py`, `analysis/peek.py`, pre-registro [`PREREG-taxonomia-del-falso-presente.md`](PREREG-taxonomia-del-falso-presente.md)

## 1. Por qué existe la tanda

La nota 35 quiso separar **anclaje** (la caja se queda donde se vio el objetivo) de **deriva a
distractor** (la caja se va a otro objeto) con el desplazamiento del centro, y su §5 demostró con una
imagen que ese instrumento es **ciego al tamaño de la caja**: una caja que se traga la escena tiene el
centro clavado y puntúa como anclada. Su §8 nombró el instrumento que sí lo separaría —IoU contra la
última caja presente, que penaliza a la vez desplazamiento y reventón— y no lo calculó por no estar
pre-registrado. Esto lo pre-registra y lo corre, con una tercera clase explícita para el reventón.

El diseño cambia además en el punto que hundió la n de la nota 35: **no hay contraste pareado entre
dos grupos**. Sólo entra la población que interesa, los fotogramas ausentes que engañan a la puerta.

Cero tiempo de dispositivo.

## 2. Corrección de los sellos de hora de las notas 34 y 35

Antes de los números, una corrección que no va en silencio. Los encabezados de las notas 34 y 35
declaraban ventanas que **terminaban por delante del reloj real**: la 34 decía terminar a las 08:25Z
cuando su commit `b35cc16` es de las 08:08Z, y la 35 decía 08:45Z con su commit `a312fa3` a las
08:14Z. Los pre-registros de esas dos tandas llevaban el mismo desfase. Corregidos los cuatro
encabezados a la hora real de commit, con un puntero a esta sección en cada uno.

El origen es mío y es sistemático: estimaba la hora de cierre al escribir la cabecera en vez de
leerla del reloj al cerrar. No afecta a ningún número —las tandas son reanálisis de JSON ya
commiteados— pero la regla de este repositorio es que un sello de hora es un dato, y un dato inventado
es un dato inventado aunque no cambie ninguna tabla.

## 3. Qué se hizo

Un brazo, `asym_b`; los umbrales **desplegados** (`tau_hi` 0.7293). Población: fotogramas **ausentes**
con `conf > tau_hi` que tengan un fotograma presente anterior del que colgar la referencia. Tres
clases excluyentes evaluadas en orden fijo —REVENTÓN (`ratio > 4` contra la caja del fotograma 0),
ANCLAJE (`iou >= 0.5` contra la última caja presente), DERIVA (el resto)—, con el orden fijado de
antemano porque una caja reventada puede solapar la última presente por pura inclusión.

    analysis/false_present.py --dirs raw/tlp-presence27 raw/asym-lt --self-check

El autocomprobante exige, antes de imprimir nada: los dos n al cargar, IoU 1.0/0.0 sobre un caso
sintético, y que `Billiards2` —la secuencia que la nota 35 abrió y miró— salga REVENTÓN en más del
90% de sus falsos-presentes. Sale en el **91.7%**, así que el clasificador reproduce lo que ya se vio
en la imagen.

**Fallo de proceso, el séptimo del barrido, anotado y no resuelto a posteriori.** El §6 del
pre-registro ancla "n = 27 en TLP y n = 33 en UAV123 al cargar"; la primera versión del cargador
devolvía 24 y 16 porque descartaba las secuencias sin ningún falso-presente. Arreglado el cargador,
que es donde estaba el error —"la puerta no se deja engañar nunca aquí" es un hecho sobre esa
secuencia, no un motivo para borrarla—, y no el pre-registro. Las secuencias afectadas caen igual por
el mínimo de 5 fotogramas del §3, así que ninguna tabla cambia; lo que cambia es que ahora se
declaran por nombre en vez de desaparecer.

## 4. La taxonomía

| conjunto | secuencias | fotogramas falsos-presentes | REVENTÓN | ANCLAJE | DERIVA | `iou` mediano | `ratio` mediano |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TLP | 27 | 416 | 0.096 | 0.291 | **0.613** | 0.228 | 1.32 |
| UAV123 | 33 | 137 | 0.051 | 0.153 | **0.796** | 0.000 | 1.44 |

Descriptivo y sin p: son proporciones agregadas sobre fotogramas, no sobre secuencias, y una
secuencia larga pesa más que una corta.

**La clase mayoritaria es DERIVA en los dos conjuntos**, y en UAV123 el `iou` mediano es exactamente
**0.000**: la caja no solapa nada de donde estaba. El reventón que la nota 35 encontró existe pero es
la clase minoritaria, un 9.6% de los fotogramas de TLP.

## 5. Los contrastes, y por qué informan poco

| id | pregunta | conjunto | n | ANCLAJE > 0.5 | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| X1 | ¿domina ANCLAJE? | TLP | **14** | 4/14 | 1.8e-01 | 1.8e-01 | anclaje no domina |
| X2 | ¿domina ANCLAJE? | UAV123 | **8** | 1/8 | 7.0e-02 | 1.4e-01 | anclaje no domina |

**Las dos celdas están por debajo del mínimo de 25 del barrido** y por la regla 3 del pre-registro son
**descriptivas**. El veredicto "anclaje no domina" se aplica por su rama de conteo (<= 8 secuencias),
que no depende de la p; ninguna de las dos p es significativa y ninguna se lee como hallazgo.

Trece secuencias de TLP y veinticinco de UAV123 no llegan a 5 falsos-presentes y se declaran por
nombre en la salida del comando. En TLP: `Aquarium1`, `Bike`, `Billiards1`, `Boxing1`, `Boxing2`,
`CarChase3`, `DriftCar1`, `IceSkating`, `Jet1`, `Jet2`, `Jet3`, `KinBall1`, `MotorcycleChase`.

Contando qué clase es mayoritaria en cada secuencia que sí entra —descriptivo, sin p—:

| conjunto | n | DERIVA mayoritaria | ANCLAJE mayoritaria | REVENTÓN mayoritaria |
| --- | --- | --- | --- | --- |
| TLP | 14 | **7** | 4 | 2 |
| UAV123 | 8 | **6** | 1 | 1 |

## 6. Las dos verificaciones visuales confirman la tabla

El §7 del pre-registro fijó **dos** casos, no uno, precisamente porque la nota 35 demostró que elegir
un solo fotograma por un criterio extremo sesga hacia el fallo que ese criterio favorece.

    analysis/peek.py raw/tlp-presence27/asym_b__PolarBear2.json 663 683 703 --out /tmp/polarbear2.png
    analysis/peek.py raw/tlp-presence27/asym_b__CarChase1.json 2422 2442 2462 --out /tmp/carchase1.png

**ANCLAJE — `PolarBear2`, fotograma 683, `conf` 0.866, `iou` 0.917, `ratio` 0.1.** Abierta la imagen:
en el f663 PRESENTE la caja está sobre el oso, arriba a la izquierda. En el f683 AUSENTE la caja sigue
**exactamente en ese sitio**, sobre la roca y la vegetación del fondo, sin oso. La clase es correcta y
el mecanismo es el que el §8 de la nota 34 conjeturaba. Con un detalle que no estaba previsto: la caja
no sólo se queda, **se encoge a la décima parte del área inicial**. Sobre todos los fotogramas
ANCLAJE, el `ratio` mediano es 1.07 en TLP y **0.01** en UAV123; el anclaje viene con colapso de la
caja, no con reventón.

**DERIVA — `CarChase1`, fotograma 2442, `conf` 0.780, `iou` 0.000, `ratio` 1.0.** En el f2422 PRESENTE
el objetivo es un sedán plateado. En el f2442 AUSENTE la caja está sobre un **todoterreno negro
distinto**, dos carriles más abajo, y en el f2462 sigue con él. Tamaño de caja sano, cero solape con
la última posición del objetivo, y `conf_cos` +0.390 —el más alto de los tres fotogramas—: el
seguidor ha cambiado de coche y la plantilla lo aprueba. Deriva a distractor de manual.

Las dos imágenes confirman la clase que les asigna la tabla. Es lo contrario de lo que pasó en la nota
35, y no es mérito del clasificador: es que ahora hay tres clases y el criterio de selección no está
sesgado hacia ninguna.

## 7. Estimación contra realidad

| | estimado (§5 del pre-registro) | real |
| --- | --- | --- |
| X1 | **"anclaje domina"** | **"anclaje no domina"**, 4/14 |
| ANCLAJE agregado en TLP | 50-70% | **29.1%** |
| REVENTÓN agregado en TLP | 15-30% | 9.6% |
| DERIVA agregado en TLP | por debajo del 20% | **61.3%** |
| `iou` mediano | 0.3-0.6 | 0.228 |
| `ratio` mediano | 1.2-2.0 | 1.32 |
| secuencias cortas de 27 | 4-10 | **13** |

La predicción arriesgada del §5 falla, y falla en la dirección que ese mismo párrafo marcó como la
cara: *"Si DERIVA resulta ser la clase mayoritaria, todo el arco de notas 32 a 35 ha estado buscando
en el sitio equivocado"*. La estimación del número de secuencias cortas vuelve a quedarse baja pese a
haberla ensanchado a propósito tras fallarla en la nota 35, que es el segundo fallo seguido sobre la
misma distribución.

## 8. Qué no se midió

- **Por qué deriva.** Que la caja se vaya a otro objeto no dice si el culpable es la plantilla del
  fotograma 0, la ventana de búsqueda o la falta de un término de movimiento. Esto clasifica el
  fallo, no lo explica.
- **Si el objeto al que deriva es siempre de la misma clase que el objetivo.** En `CarChase1` lo es
  (coche a coche), pero no se ha contado.
- **Los otros canales y el otro brazo.** Todo es `conf` sobre `asym_b`.
- **`k`, la histéresis.** Igual que en las notas 32 a 35.
- La verificación visual cubre **dos fotogramas de dos secuencias de TLP**. Nada de UAV123 se ha
  mirado en esta tanda.

## 9. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

El arco de las notas 32 a 35 buscaba dónde cortar una señal de presencia, y la respuesta es que el
corte no es el problema. En seis de cada diez fotogramas que engañan a la puerta el seguidor **está
mirando otro objeto**, con la caja de tamaño sano y la plantilla contenta. Eso no es un fallo de la
regla de decisión sobre `conf`: `conf` está informando correctamente de que hay algo que casa muy
bien en la ventana. Lo que falla es que nada comprueba que ese algo sea el mismo algo de antes.

Si esto es así, la palanca siguiente no es un umbral ni una histéresis, sino **identidad**: comparar
la caja actual contra la última caja presente —no contra la plantilla del fotograma 0, que es lo que
mide `conf_cos` y que en `CarChase1` sube al derivar— o restringir el desplazamiento entre fotogramas
consecutivos. Las notas 33 y 34 midieron que la banda de abstención ya está en su óptimo y que el
umbral alto está al borde de un acantilado; esta explica por qué ninguna de las dos podía ir más
lejos.

Queda una advertencia sobre el propio resultado: n = 14 y n = 8. La taxonomía agregada sobre 416 y 137
fotogramas es sólida como descripción, pero "DERIVA domina" como afirmación **por secuencia** está
sostenida por catorce y ocho secuencias, y no se debe citar como si fuera inferencial.

## 10. Qué responde

**RQ:** ¿qué clase de fallo es un falso "presente"? — **Deriva a otro objeto, no anclaje al fondo.
DERIVA es el 61.3% de los 416 falsos-presentes de TLP y el 79.6% de los 137 de UAV123, con `iou`
mediano contra la última caja presente de 0.228 y 0.000; ANCLAJE es el 29.1% y el 15.3%, y el
reventón que encontró la nota 35 es sólo el 9.6% y el 5.1%. Los dos contrastes pre-registrados salen
"anclaje no domina" (4/14 y 1/8) y son descriptivos por caer a n = 14 y n = 8. Las dos verificaciones
visuales obligatorias confirman la clase de la tabla: en `PolarBear2` la caja se queda aparcada sobre
la roca donde estuvo el oso, encogida a la décima parte; en `CarChase1` se va a un todoterreno negro
distinto y se queda con él, con `conf_cos` subiendo a +0.390. El problema no es dónde cortar la señal
de presencia sino que nada comprueba la identidad del objeto seguido.**
