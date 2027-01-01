# El corte de identidad falla su propio ancla, y la puerta tira cajas buenas

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:34Z -> 2026-08-05T08:37Z (reloj leído, no estimado)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON y verdad fundamental ya commiteados
**Datos:** ajuste `raw/asym-lt/` (33 de UAV123 con hueco), evaluación `raw/tlp-presence27/` (27 de TLP)
**Código:** `analysis/miss_kind.py`, `analysis/peek.py`, pre-registro [`PREREG-identidad-o-encuadre.md`](PREREG-identidad-o-encuadre.md)

## 1. Por qué existe la tanda

La nota 38 §7 dejó dos agujeros nombrados: descomponer el 25% de aciertos fuera de objetivo en deriva
de identidad contra fallo de encuadre (W1), y auditar la otra mitad del marcador, los fotogramas
presentes que la puerta llama AUSENTE y que hoy cuentan como fallo (W2).

    analysis/miss_kind.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

## 2. W1 no se reporta: el criterio falla su propio ancla visual

El §6 del pre-registro exigía que el corte clasificara `Sam` f2178 como ENCUADRE y `KinBall1` f2803
como IDENTIDAD, que es lo que se vio en las imágenes de las notas 38 §5 y 37 §4. El autocomprobante
aborta:

    AssertionError: Sam f2178: iou 0.138 d 0.693 -> IDENTIDAD

`d` = 0.693 diagonales sobre un corte de 0.5. La regla del §8 del pre-registro es explícita —"si la
clasificación contradice las dos imágenes, el corte no sirve y la tanda se reporta como fallida, sin
retocarlo"— así que **el corte no se toca y W1 no tiene veredicto**. Los números salen (23 secuencias,
16/23 con `identidad` > 0.5, mediana 0.872) y **no se leen**: miden un criterio que ya se sabe roto en
la dirección que importa. Aparte, n = 23 queda por debajo del mínimo de 25, así que la celda sería
descriptiva de todos modos.

Por qué falla, y es el hallazgo útil del intento: la distancia entre centros normalizada por la
diagonal de la verdad fundamental **no separa las dos clases cuando la caja del seguidor es mucho más
grande que el objeto**. La escala mediana de los fuera-de-objetivo con centro cercano es 2.24, y una
caja de doble tamaño anclada por un lado desplaza su centro medio objeto sin haberse movido de
persona. Un criterio que sirva tiene que mirar **contención** —qué fracción de la verdad fundamental
cae dentro de la caja del seguidor— y no distancia entre centros. No se ha probado aquí: sería elegir
el criterio después de ver el resultado, que es justo lo que la nota 34 §4 midió que sesga.

**Décimo fallo de proceso del barrido, anotado y no resuelto a posteriori.** El §6 del pre-registro
dice "la tanda se reporta como fallida" sin aclarar si eso alcanza a W2, que no depende del corte `d`
para nada. Se ha resuelto reportando W2 y no W1, y la familia Holm se mantiene de 2 —la corrección más
conservadora, no la que favorece a W2— pero la ambigüedad estaba en la prosa del pre-registro.

## 3. W2: la puerta descarta cajas que están sobre el objetivo

FALLO-HOY = fotograma presente que la banda decide y llama AUSENTE (`conf < tau_lo`). Hoy es un fallo
en el marcador del arco. Agregado sobre fotogramas, descriptivo y sin p:

| conjunto | FALLO-HOY | en objetivo (`iou_gt` >= 0.5) |
| --- | --- | --- |
| TLP | 28145 | **0.697** |
| UAV123 | 2803 | 0.457 |

| id | pregunta | conjunto | n | resultado | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| W2 | ¿`en_objetivo_fallo` > 0.5? | TLP | **27** | 15/27, mediana 0.804 | 7.0e-01 | 7.0e-01 | **intermedio** |

**Siete de cada diez fotogramas que la puerta tira en TLP llevaban la caja encima del objetivo.** En
UAV123, cuatro y medio de cada diez.

**Cómo no sobreleer esto.** La mediana por secuencia es 0.804 pero sólo 15 de 27 secuencias pasan de
0.5: la distribución es bimodal —secuencias donde casi todo lo descartado era bueno y secuencias donde
casi nada— y el veredicto pre-registrado va por el recuento, no por la mediana, así que sale
**"intermedio"** con p Holm 0.70. La mediana grande y el recuento mediocre dicen cosas distintas y las
dos están arriba a propósito. Ninguna secuencia se quedó fuera del mínimo de 5 en W2.

## 4. Las dos verificaciones visuales

    analysis/peek.py raw/tlp-presence27/asym_b__PolarBear2.json 4622 4632 4642 --out /tmp/polarbear2.png
    analysis/peek.py raw/tlp-presence27/asym_b__Sam.json 2178 --out /tmp/sam2178.png

**FALLO-HOY en objetivo — `PolarBear2`, fotograma 4632, `conf` 0.379, `iou_gt` 0.992.** Abierta la
imagen: la caja magenta del seguidor y la verde de verdad fundamental son **la misma caja** sobre el
oso, que camina por la orilla. En el f4622 y el f4642 igual de bien, con `conf` 0.378 y 0.489. El
seguidor está haciendo su trabajo perfectamente y la puerta lo llama AUSENTE porque `conf` está por
debajo de `tau_lo` = 0.3964. Es W2 en una imagen.

**IDENTIDAD de `conf` más alta excluyendo `KinBall1` f2803 — sale `Sam` f2178**, el mismo fotograma
que la nota 38 §5 abrió y clasificó a ojo como fallo de encuadre. Abierta otra vez: la verdad
fundamental es el torso del bailarín, la caja del seguidor **empieza en el bailarín** y se extiende a
la derecha sobre los invitados sentados y hasta el suelo, con el hombre correcto dentro. El criterio
del §2 lo llama IDENTIDAD; la imagen dice que no lo es. La verificación visual invalida la
clasificación, que es exactamente el papel que el pre-registro le dio.

## 5. Estimación contra realidad

| | estimado (§5 del pre-registro) | real |
| --- | --- | --- |
| W1 | "intermedio", `identidad` 0.45-0.75 | **sin veredicto: el corte falla su ancla visual** |
| W2 | "lo que la puerta descarta estaba mal de todos modos", 0.10-0.35 | **"intermedio", mediana 0.804** |
| `escala` mediana de ENCUADRE | 1.5 a 4 | 2.24 |
| secuencias cortas W1 / W2 | 4-12 / 0-4 | 4 / 0 |

La predicción de W2 falla **en la dirección contraria a la esperada**: se predijo que la puerta
descartaba basura y descarta sobre todo cajas buenas. Y no se pre-registró la posibilidad de que el
autocomprobante tumbara W1: la estimación del §5 daba por hecho que el corte funcionaba.

## 6. Qué no se midió

- **La descomposición del 25% de la nota 38.** Sigue abierta, y ahora con un criterio descartado.
- **Un criterio de contención** en vez de distancia entre centros. No se prueba aquí, a propósito.
- **Qué hace `conf` baja sobre una caja buena.** `PolarBear2` sugiere que `conf` mide dificultad de
  apariencia y no pérdida, pero eso es una hipótesis de una imagen.
- **El efecto conjunto de las notas 38 y 39 sobre las notas 31 a 37.** Ninguna se ha vuelto a puntuar.
- **Los otros canales y el otro brazo.** Todo es `conf` sobre `asym_b`.
- La verificación visual cubre **cuatro fotogramas de dos secuencias de TLP**. Nada de UAV123.

## 7. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

El marcador del arco se equivoca en las **dos** direcciones, y la segunda es mayor que la primera. La
nota 38 midió que el 25% de sus aciertos no lo son; ésta mide que el 69.7% de sus fallos tampoco. Un
número de `acc_bal` de este barrido mezcla, en proporciones que ahora están acotadas por los dos
lados, decisiones de presencia con calidad de seguimiento.

Y con `PolarBear2` delante, la pregunta cambia de sitio otra vez. `conf` por debajo de `tau_lo` sobre
una caja perfecta no es la puerta fallando: es la puerta contestando la pregunta para la que se
calibró —"¿se parece esto al patrón inicial?"— sobre un oso blanco pequeño y lejano. El canal mide
dificultad de apariencia. La nota 38 midió que no sabe de identidad; ésta sugiere que tampoco sabe de
presencia cuando el objeto es difícil, y que las dos cosas son la misma limitación vista desde dos
lados. Si eso es así, ninguna regla sobre `conf` —y van cinco notas de reglas— podía haber salido bien,
y el arco 31-39 es la demostración larga de que el canal es el techo.

## 8. Qué responde

**RQ:** ¿el fuera-de-objetivo de la nota 38 es deriva o encuadre, y qué tira la puerta cuando dice
AUSENTE? — **La primera mitad no se contesta: el corte pre-registrado (centro a más de 0.5 diagonales)
clasifica `Sam` f2178 como deriva cuando la imagen dice que es encuadre, el autocomprobante aborta y
la regla del §8 prohíbe retocarlo, así que W1 se reporta como fallida y sus números no se leen. Falla
porque una caja del doble de tamaño (escala mediana 2.24) desplaza su centro medio objeto sin cambiar
de objeto. La segunda mitad sí: de los 28145 fotogramas presentes que la puerta descarta en TLP, el
69.7% llevaba la caja sobre el objetivo (UAV123, 45.7%); W2 sale "intermedio" porque sólo 15 de 27
secuencias pasan de la mitad, con mediana 0.804. La verificación visual lo enseña: `PolarBear2` f4632,
`iou_gt` 0.992 y `conf` 0.379, descartado. Décimo fallo de proceso anotado en el §2.**
