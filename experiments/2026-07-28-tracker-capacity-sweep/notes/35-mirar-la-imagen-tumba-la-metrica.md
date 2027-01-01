# Mirar la imagen tumba la métrica: el desplazamiento es ciego al tamaño de la caja

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:09Z -> 2026-08-05T08:14Z (corregido; ver la nota 36 §2)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON ya commiteados
**Datos:** `raw/tlp-presence27/` (27 de TLP) y `raw/asym-lt/` (33 de UAV123 con hueco)
**Código:** `analysis/absent_high.py`, `analysis/peek.py`, pre-registro [`PREREG-que-mira-la-caja-cuando-acierta-mal.md`](PREREG-que-mira-la-caja-cuando-acierta-mal.md)

## 1. Por qué existe

El §8 de la nota 34 cerró el arco de la puerta con una afirmación marcada como interpretación y sin
medir: que el pico de respuesta sigue alto con el objetivo ausente porque casa el fondo donde el
objetivo se perdió. Esta tanda intenta medirla separando dos mecanismos con la misma consecuencia y
arreglos opuestos: **anclaje** (la caja se queda donde estaba) contra **deriva a distractor** (la caja
se va a otro objeto). El instrumento pre-registrado es el desplazamiento del centro de la caja
respecto a la última caja presente, en diagonales de esa caja.

El resultado es que el instrumento no sirve, y quien lo dice es la imagen, no la tabla.

Cero tiempo de dispositivo.

## 2. Qué se hizo

Un brazo, `asym_b`; los umbrales **desplegados** (`tau_lo` 0.3920, `tau_hi` 0.7293), que son los que
definen los dos grupos; sólo fotogramas ausentes, y sólo los que tienen un fotograma presente
anterior del que colgar la referencia.

    analysis/absent_high.py --dirs raw/tlp-presence27 raw/asym-lt --self-check

El autocomprobante verifica los dos n al cargar (27 y 33) y la aritmética del desplazamiento sobre un
caso sintético: una caja de 30x40 tiene diagonal 50, así que un desplazamiento de 50 píxeles es
exactamente una diagonal.

## 3. Los contrastes, y por qué casi no informan

| id | contraste | conjunto | n | mediana pareada | ALTA<BAJA | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| W1 | `d` ALTA − BAJA | TLP | **15** | −0.210 | 12/15 | 2.2e-02 | 4.3e-02 | el desplazamiento no distingue |
| W2 | `d` ALTA − BAJA | UAV123 | **10** | −0.013 | 5/10 | 1.0e+00 | 1.0e+00 | el desplazamiento no distingue |

**Las dos celdas están muy por debajo del mínimo de 25 del barrido** y por la regla 3 del
pre-registro son **descriptivas**. n = 15 y n = 10 no sostienen nada inferencial, y el p Holm de 0.043
de W1 no debe leerse como un hallazgo: el veredicto pre-registrado se aplica sobre el tamaño del
efecto, que es −0.21 diagonales contra un umbral de media diagonal, y sale "no distingue" en los dos
conjuntos.

La caída de n es el primer fallo de estimación: el §5 del pre-registro esperaba entre 2 y 6
secuencias cortas de 27. Son **12 en TLP y 23 en UAV123**, declaradas por nombre en la salida del
comando (`Aquarium1`, `Bike`, `Billiards1`, `Boxing1`, `Boxing2`, `CarChase3`, `DriftCar1`,
`IceSkating`, `Jet1`, `Jet3`, `KinBall1`, `MotorcycleChase` en TLP). El motivo es estructural y
debería haberse previsto: para entrar hacen falta 3 fotogramas ausentes por encima de `tau_hi` **y**
3 por debajo de `tau_lo`, y la nota 32 §4 ya había medido que la puerta sólo decide un tercio de los
fotogramas.

## 4. La trampa de siempre, otra vez

Los niveles por grupo invitan a una lectura que el contraste no sostiene:

| conjunto | n | `d` ALTA | `d` BAJA |
| --- | --- | --- | --- |
| TLP | 15 | **0.326** | **1.309** |
| UAV123 | 10 | 1.368 | 2.263 |

Cuatro veces menos desplazamiento en el grupo que engaña a la puerta, en TLP. Parece anclaje puro. Y
sin embargo la mediana de las diferencias **pareadas** es −0.21, no −0.98. Es la **diferencia de
medianas contra mediana de las diferencias pareadas** — el error que este barrido lleva arrastrando
desde la nota 12 y que aquí habría producido un titular falso si no se hubiera pareado.

## 5. La verificación visual contradice a la tabla, y manda ella

El §7 del pre-registro fijó de antemano qué mirar: la secuencia con la mediana de `d` más baja del
grupo ALTA, y dentro de ella el fotograma ausente de `conf` más alta. Sale **`Billiards2`**, mediana
de `d` ALTA de 0.021 diagonales, fotograma **1060**, `conf` 0.834.

    analysis/peek.py raw/tlp-presence27/asym_b__Billiards2.json 1040 1060 1080 1100 --out /tmp/billiards2.png

Abierta la imagen, lo que se ve **no es** una caja aparcada sobre el fondo donde estuvo el objetivo.
Es una caja que cubre **la mesa de billar entera**, en los cuatro fotogramas, incluidos los dos
PRESENTES (f1080 y f1100) donde el objetivo de verdad —la bola blanca, en verde— es un cuadradito en
la esquina inferior izquierda. `conf` vale 0.805 y 0.830 en esos dos presentes con la caja
completamente equivocada.

Los números lo confirman: la caja inicial de `Billiards2` es de 38x36 píxeles (la bola), y la del
fotograma 1060 es de 846x463. **286 veces el área inicial.** La mediana del grupo ALTA de esa
secuencia son 303 veces el área inicial.

De ahí que `d` sea 0.009: **una caja que se traga la escena tiene el centro clavado por
construcción**. El desplazamiento del centro no mide "se quedó donde estaba" cuando la caja crece; los
dos mecanismos que el pre-registro quería separar ni siquiera son los dos únicos, y el instrumento
elegido es ciego al tercero.

Peor: la regla de selección del §7 —la `d` ALTA más baja— **está sesgada hacia justo este fallo**,
porque el reventón de la caja es la forma más fácil de conseguir una `d` pequeña. No es que la imagen
haya tenido mala suerte; el criterio de selección iba a dar con un caso así.

## 6. Cuánto se generaliza: poco, y se dice

`Billiards2` es un caso extremo, no la regla. Área mediana de la caja en el grupo ALTA, relativa a la
caja inicial de cada secuencia:

| conjunto | ALTA | BAJA | secuencias ALTA por encima de 4x |
| --- | --- | --- | --- |
| TLP | 1.24 | 1.77 | **6 de 24** |
| UAV123 | 1.56 | 2.08 | 3 de 16 |

**Post-hoc y sin p**: esta tabla no está en el pre-registro, se calculó después de ver la imagen. En
la mediana la caja no revienta —crece un 24%— así que el reventón explica una cuarta parte de las
secuencias de TLP, no todas. Lo que sí queda establecido es que **el instrumento del §2 no separa el
reventón de las otras dos hipótesis**, y por tanto ninguna respuesta suya sobre el mecanismo es de
fiar en las 6 secuencias donde eso ocurre.

## 7. Estimación contra realidad

| | estimado (§5 del pre-registro) | real |
| --- | --- | --- |
| W1 | "anclaje", −1 a −3 diagonales | **−0.21, "no distingue"** |
| `d` mediano del grupo BAJA | 2-6 diagonales | 1.31 en TLP |
| `d` mediano del grupo ALTA | por debajo de 1 | 0.33 en TLP (pero por reventón en parte) |
| secuencias cortas de 27 | 2-6 | **12** |

La única estimación que acertó de lleno es la del nivel de ALTA, y acertó por el motivo equivocado.

## 8. Qué no se midió

- **El mecanismo.** Sigue sin separarse anclaje de deriva: hace falta un instrumento que no sea ciego
  al tamaño, por ejemplo IoU entre la caja actual y la última caja presente, que penaliza a la vez el
  desplazamiento y el reventón. No se ha calculado aquí porque no estaba pre-registrado.
- **Por qué revienta la caja.** El §7 del pre-registro no preguntaba eso y no se ha mirado.
- **Los otros canales y el otro brazo.**
- **`k`, la histéresis.** Igual que en las notas 32, 33 y 34.

## 9. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

La regla de "mirar la imagen" de este repositorio acaba de pagarse sola. La tabla del §4 daba un
titular limpio —anclaje, cuatro veces menos desplazamiento— y era un artefacto de una métrica que no
puede distinguir "la caja no se movió" de "la caja se comió la escena". Un fotograma abierto lo
deshizo en un minuto.

Sobre la pregunta de fondo, la del §8 de la nota 34, esta tanda **no la contesta**, y decirlo es el
resultado. Lo que sí añade es una sospecha nueva y concreta: en `Billiards2` la puntuación es de 0.83
con una caja 286 veces mayor que el objetivo, también en fotogramas donde el objetivo está. Si eso
pasa en una cuarta parte de las secuencias, `conf` no está midiendo presencia sino algo más parecido
a "hay textura que casa en algún sitio de esta ventana", y ninguna regla de decisión sobre esa señal
—ninguna de las tres notas anteriores— podía haberlo arreglado.

## 10. Qué responde

**RQ:** ¿qué mira la caja cuando puntúa alto y el objetivo no está? — **No se sabe, y el instrumento
pre-registrado no puede saberlo. El desplazamiento del centro no distingue (−0.21 diagonales en TLP
contra un umbral de media diagonal, −0.01 en UAV123), y las dos celdas son descriptivas por caer a
n = 15 y n = 10. La verificación visual obligatoria contradice la lectura de la tabla: en la
secuencia que el propio criterio pre-registrado eligió, la caja no está anclada sino reventada, 286
veces el área inicial, cubriendo la mesa entera con `conf` 0.83 incluso en fotogramas presentes. El
desplazamiento es ciego al tamaño de la caja, y el criterio de selección del fotograma estaba sesgado
hacia justo ese fallo.**
