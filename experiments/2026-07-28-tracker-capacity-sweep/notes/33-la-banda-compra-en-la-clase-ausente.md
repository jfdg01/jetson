# La banda de abstención sí compra, y compra en la clase ausente

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:00Z -> 2026-08-05T08:35Z
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON ya commiteados
**Datos:** calibración `raw/asym-lt/` (33 secuencias UAV123 con hueco), evaluación `raw/tlp-presence27/` (27 de TLP)
**Código:** `analysis/abstention.py`, pre-registro [`PREREG-abstention-worth-it.md`](PREREG-abstention-worth-it.md)

## 1. Por qué existe

La nota 32 §10 dejó escrita, marcada como interpretación, la frase "si se quiere una puerta que
decida, la palanca a mover es la regla de decisión —un solo umbral, o umbrales elegidos por coste en
vez de por percentil fijo— y no la señal". Esta tanda es el primer intento de mover esa palanca, y
sirve para descubrir que la frase esconde un supuesto que nadie había medido: **que la banda de
abstención no aporta nada por sí misma**.

Una puerta que sólo juzga los fotogramas de puntuación extrema acierta más por tautología: los
extremos son los fáciles. Así que la pregunta con contenido no es "¿acierta más la banda?" sino
"¿acierta más la **colocación** asimétrica de sus dos umbrales que la colocación trivial, **cuando
las dos deciden el mismo número de fotogramas**?". Igualar la cobertura es lo que la hace
contestable.

Cero tiempo de dispositivo.

## 2. Qué se hizo

Un canal, `conf`, el desplegado. Un brazo, `asym_b`. Dos reglas, las dos ajustadas sobre las 33
secuencias de UAV123 con hueco y aplicadas **congeladas** a las 27 de TLP, que no se han usado para
ajustar nada:

- **R0**, la banda desplegada: `tau_lo` en el percentil 10 de los presentes (0.3964), `tau_hi` en el
  percentil 95 de los ausentes (0.7302), lo de en medio UNSURE.
- **R1**, umbral único a cobertura igualada: un solo `tau_j` en el punto de Youden (0.4514), que
  decide los `k` fotogramas de mayor `abs(conf − tau_j)`, con `k` igual al número que R0 decidió en
  esa misma secuencia. Empates por índice de fotograma ascendente (`argsort` estable sobre la
  distancia negada), como manda la regla 4 del pre-registro.

<!-- -->

    analysis/abstention.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

El autocomprobante exige reproducir la nota 32 §4 antes de imprimir nada nuevo (0.312 de `decidido`
y 0.668 de `acc_bal` para R0 sobre TLP) y verificar que el igualado de cobertura no falla en ninguna
secuencia. Pasa: 0 fallos de igualado, así que las exactitudes de las dos reglas son comparables sin
corregir por cobertura.

## 3. La predicción arriesgada falla, y falla fuerte

El §5 del pre-registro predijo que U1 caería dentro de la banda de indiferencia, es decir que la
colocación de los umbrales no importaría a igual cobertura. No.

| id | contraste | métrica | n | mediana pareada | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U1 | R0 − R1 | `acc_bal` | 24 | +0.090 | 17/24 | 1.9e-02 | 1.9e-02 | intermedio |
| **U2** | R0 − R1 | `acc_abs` (ausentes decididos) | 24 | **+0.522** | **23/24** | 2.7e-05 | 5.4e-05 | **la banda compra** |

**Las dos celdas están por debajo del mínimo de 25 del barrido**, en n = 24, y por la regla 3 del
pre-registro eso las convierte en **descriptivas**: los p están impresos porque el pre-registro los
pedía, pero no sostienen un veredicto inferencial. Se aplican igualmente los umbrales congelados, y
U1 sale "intermedio" mecánicamente: la mediana +0.090 supera el +0.05 exigido, pero 17 victorias no
llegan a las 19 pre-registradas y el umbral no se rebaja a posteriori.

n cae a 24 por tres secuencias sin `acc_bal`, declaradas por nombre como manda la regla 2:
**`Jet3`** en las dos reglas, y **`CarChase3`** y **`DriftCar1`** sólo en R1. En las tres, la regla
no decide ni un fotograma de alguna de las dos clases, así que no hay exactitud balanceada que
calcular; son NaN y no cero, y el pareado pierde la unión de las tres.

Que R1 pierda dos secuencias que R0 no pierde ya es parte del resultado: a igual número de llamadas,
R1 se queda sin llamar a la clase ausente.

## 4. Los niveles, y el mecanismo

| regla | n | `decidido` | `acc_bal` | `acc_abs` | sin `acc_bal` |
| --- | --- | --- | --- | --- | --- |
| **R0** banda desplegada | 27 | 0.312 | **0.668** | **0.856** | 1 |
| **R1** umbral único, cobertura igualada | 27 | 0.312 | 0.500 | **0.195** | 3 |

`acc_abs` de R1 es 0.195: cuando R1 se decide sobre un fotograma ausente, lo llama presente cuatro
de cada cinco veces. Peor que el azar, y por una razón concreta que se puede medir:

- de todo lo que R1 decide, la mediana del **99.6%** cae por encima de `tau_j`;
- R0 decide el **36.8%** de los fotogramas ausentes de una secuencia, R1 sólo el **18.2%**.

`tau_j` = 0.4514 queda bajo en el rango de `conf`, que tiene una cola larga hacia arriba. "Lo más
lejos del umbral" es entonces casi siempre "muy por encima del umbral", así que R1 gasta su
presupuesto de llamadas en fotogramas presentes fáciles y las pocas veces que toca un ausente lo
toca por el lado equivocado. La distancia en puntuación no es distancia en evidencia.

## 5. Un control post-hoc, sin p, que corrige la lectura fácil

El §4 invita a leer "el umbral único es malo", y esa lectura sería un artefacto de cómo se igualó la
cobertura. El umbral único **no tiene** abstención: su forma natural es decidir todos los
fotogramas. Medido así, sobre las mismas 27 secuencias y sin ningún NaN porque decide todo:

| regla | `decidido` | `acc_bal` | `acc_abs` |
| --- | --- | --- | --- |
| R0 banda desplegada | 0.312 | 0.668 | 0.856 |
| **R2** umbral único en `tau_j`, cobertura 1.0 | **1.000** | 0.604 | 0.424 |

**Esto es post-hoc y no lleva p**: no está en el pre-registro, se calculó después de ver el §4 y se
reporta como descriptivo por eso.

Lo que dice es el intercambio real: la banda cambia dos tercios de los fotogramas por seis puntos de
exactitud balanceada y **cuarenta y tres puntos** de exactitud sobre la clase ausente. Si lo que
importa es no declarar presente un objetivo que se ha perdido —que es para lo que existe la
asimetría de la nota 09— la banda es cara pero no es decorativa.

## 6. Corrección al §10 de la nota 32

Donde la nota 32 §10 dice "la palanca a mover es la regla de decisión y no la señal", hay que añadir:
**mover esa palanca hacia un umbral único cuesta la clase ausente**. La frase de aquella nota es
correcta en que la banda ancha viene de la receta de percentiles, y sigue en pie; lo que no dice, y
esta tanda mide, es que la anchura no es gratuita en el otro sentido — la receta 10/95 está anchando
la banda **y** colocándola donde protege la declaración de pérdida, y las dos cosas van juntas.

Mi propia predicción del §5 del pre-registro heredaba el error: di por hecho que la colocación no
importaba. Importa, y es la única de las dos celdas con un efecto grande.

## 7. Sin verificación visual de esta tanda

No renderiza, no simula y no dibuja nada. Son umbrales sobre columnas de JSON cuyos píxeles ya se
miraron en la nota 31 §8. Ninguna afirmación de esta nota es sobre píxeles.

## 8. Estimación contra realidad

| | estimado (§5 del pre-registro) | real |
| --- | --- | --- |
| `acc_bal` de R0 sobre TLP | 0.668 (medido, no estimado) | 0.668 |
| `acc_bal` de R1 | 0.62-0.70 | **0.500** |
| U1 dentro de la banda de indiferencia | sí | **no, +0.090** |
| U2 a favor de R0 si algo lo está | sí | **sí, +0.522** |

La única acertada es la que era una corazonada de mecanismo ("si compra algo, compra en los
ausentes"). Las dos de nivel fallaron por lo mismo: estimé el nivel de R1 pensando en un umbral que
decide todo, y R1 no es eso.

## 9. Qué no se midió

- **Recetas de umbral elegidas por coste.** Sigue sin medirse, que era la otra mitad de lo que
  proponía la nota 32 §10. R2 es un umbral por Youden, que es un criterio simétrico, no un criterio
  de coste asimétrico.
- **Otra forma de igualar cobertura.** Se igualó por número de llamadas y por distancia a `tau_j`.
  Igualar por cuantil de cada cola, o por coste esperado, daría otra R1 y quizá otra respuesta. Lo
  que esta tanda mide es esta R1.
- **`k`, la histéresis.** Igual que en la nota 32: aquí se puntúa fotograma a fotograma.
- **El otro brazo y los otros canales.** Sólo `asym_b` y `conf`, por el §2 del pre-registro.
- **Cualquier cosa sobre IoU o seguimiento.** Todo esto es presencia.

## 10. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

La banda no es un accidente de la receta, aunque su **anchura** sí lo sea. Son dos propiedades
distintas y la nota 32 sólo midió la primera. La receta 10/95 abstiene demasiado, eso está medido dos
veces; pero cuando decide, decide donde importa, y el precio de sustituirla por algo que decida más
no es cero: R2 decide tres veces más fotogramas y se deja la mitad de la exactitud sobre los
ausentes.

Si hay una puerta mejor, no es "un umbral en vez de dos". Sería una que mantenga la asimetría —dos
umbrales, con el bajo protegido— y sólo mueva el alto hacia dentro, es decir la que gaste la anchura
sólo del lado presente. Eso no se ha medido y es la palanca siguiente si alguien la quiere.

## 11. Qué responde

**RQ:** ¿compra algo la banda de abstención a igual cobertura? — **Sí, y toda la compra está en la
clase ausente: +0.522 de exactitud sobre los ausentes decididos (23 de 24 secuencias), contra +0.090
en exactitud balanceada (17 de 24), las dos celdas descriptivas por caer a n = 24. El mecanismo es
que un umbral único a cobertura igualada gasta el 99.6% de sus llamadas por encima del umbral y sólo
alcanza al 18.2% de los fotogramas ausentes, contra el 36.8% de la banda. Un umbral único sin
abstención decide todo pero baja la exactitud sobre ausentes de 0.856 a 0.424.**
