# El veto de continuidad no compra, y la métrica de presencia no puede saber si eso es verdad

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:22Z -> 2026-08-05T08:40Z
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON ya commiteados
**Datos:** ajuste `raw/asym-lt/` (33 de UAV123 con hueco), evaluación congelada `raw/tlp-presence27/` (27 de TLP)
**Código:** `analysis/jump_veto.py`, `analysis/peek.py`, pre-registro [`PREREG-veto-de-continuidad.md`](PREREG-veto-de-continuidad.md)

## 1. Por qué existe la tanda

La nota 36 midió que el 61.3% de los falsos "presente" de TLP son **DERIVA**: el seguidor mira otro
objeto, con la caja de tamaño sano. Su §9 sacó la consecuencia —la palanca no es un umbral sino
identidad o continuidad— y de las dos vías, la de continuidad sale de los `box` que ya están en los
JSON. Esta es la primera tanda del arco que **cambia la decisión** en vez de describirla.

Cero tiempo de dispositivo.

## 2. Qué se hizo

    analysis/jump_veto.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

`salto(t)` = máximo, sobre los últimos `W = 5` fotogramas, del desplazamiento del centro entre
fotogramas consecutivos dividido por la diagonal de la caja anterior. **R0** es la banda de la nota
33; **R4** es R0 más un veto que convierte PRESENTE en AUSENTE cuando `salto > J`. Al ser un veto, la
cobertura es idéntica por construcción y `acc_abs` sólo puede subir; lo que puede romperse es
`acc_bal`.

`J` = percentil 95 del `salto` sobre los presentes que R0 decide en UAV123, fijado **antes** de tocar
TLP: **0.6510 diagonales**.

El autocomprobante exige n = 27 y 33, que R0 reproduzca los tres niveles de la nota 33
(`decidido` 0.312, `acc_bal` 0.668, `acc_abs` 0.856), que el veto no mueva la cobertura, y la
aritmética del salto sobre dos casos sintéticos. Pasa entero.

**Fallo de proceso, el octavo del barrido, anotado y no resuelto a posteriori.** El §2 del
pre-registro llama a R0 "la banda desplegada" **y** "la referencia de la nota 33", y no son lo mismo:
la nota 33 puntuó R0 con la banda **reajustada** sobre UAV123 (0.3964 / 0.7302), no con la desplegada
(0.3920 / 0.7293). El código usa la reajustada, porque el ancla del §7 son los tres niveles de la nota
33 y con la desplegada `decidido` sale 0.297 en vez de 0.312. La ambigüedad estaba en la prosa del
pre-registro, se resolvió hacia el ancla numérica, y queda escrito aquí en vez de corregido allí.

Segundo desajuste de la misma familia, menor: el §4 del pre-registro no dice si los niveles se
agregan sobre fotogramas o como mediana por secuencia. Agrupando sobre fotogramas, `decidido` de R0
sale 0.365 y no 0.312, porque las secuencias largas mandan. Se usa la mediana por secuencia, que es la
de la nota 33.

## 3. El resultado

Niveles sobre TLP, medianas por secuencia, umbrales congelados. Descriptivo y sin p:

| regla | `decidido` | `acc_bal` | `acc_abs` |
| --- | --- | --- | --- |
| R0 | 0.312 | 0.668 | 0.856 |
| R4 | 0.312 | 0.668 | **0.882** |

| id | contraste | conjunto | n | mediana pareada | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Y1 | `acc_abs` R4 − R0 | TLP | 26 | **+0.000** | 10/26 | 5.1e-03 | 1.0e-02 | **el veto no compra** |
| Y2 | `acc_bal` R4 − R0 | TLP | 26 | +0.000 | 10/26 | 1.6e-01 | 1.6e-01 | no cuesta (nulo acotado) |

`Jet3` sale con `acc_bal` NaN y queda excluida, la misma de la nota 33.

**La p de Y1 no se debe leer.** Un veto sólo puede convertir presente en ausente, así que sobre los
fotogramas ausentes `acc_abs` **nunca puede bajar**: las 26 diferencias son 10 positivas y 16 empates,
cero negativas, y un Wilcoxon sobre eso da p pequeña por construcción, no por efecto. El veredicto
pre-registrado se aplica sobre el tamaño del efecto —mediana +0.000 contra un umbral de +0.02, y
10/26 contra un requisito de 19— y sale **"el veto no compra"**. Esta es la misma trampa que la nota
33 §5 evitó con su control post-hoc, en otra forma: aquí el signo del efecto está garantizado y lo
único informativo es su magnitud.

Y2 sale "no cuesta", que es un **nulo acotado** y nunca una equivalencia: con n = 26 lo que se puede
decir es que no se ha detectado un coste de más de 0.02 en `acc_bal`, no que no lo haya.

El dato que cierra la lectura no es ninguna de las dos filas: **el veto dispara sobre 171 fotogramas
decididos de TLP y sólo 25 de ellos son ausentes**. Un 14.6% de aciertos. Y esos 25 son el **6.0%** de
los 416 falsos-presentes que la nota 36 contó, así que ni siquiera captura la deriva que buscaba.

## 4. Las dos verificaciones visuales, y la segunda es el resultado

El §8 del pre-registro fijó de antemano dos casos, uno de cada signo, porque la nota 35 §5 demostró
que un solo criterio extremo sesga.

    analysis/peek.py raw/tlp-presence27/asym_b__DriftCar2.json 5091 5096 5101 --out /tmp/driftcar2.png
    analysis/peek.py raw/tlp-presence27/asym_b__KinBall1.json 2798 2803 2808 --out /tmp/kinball1.png

**Vetado con acierto — `DriftCar2`, fotograma 5096, `conf` 0.912, `salto` 1.03.** Abierta la imagen:
el objetivo está ausente y la caja ha saltado sobre el **recuadro de imagen incrustada** de la esquina
inferior izquierda, el plano de cabina del piloto. En el f5091 la caja era una franja fina dentro del
humo; en el f5101 vuelve a estar sobre el recuadro incrustado. El veto hace exactamente lo que se
diseñó para hacer, sobre una discontinuidad real.

**Vetado por error — `KinBall1`, fotograma 2803, `conf` 0.908, `salto` 0.87.** El fotograma está
etiquetado PRESENTE y R0 lo llama presente, así que la métrica lo cuenta como acierto que el veto
estropea. Pero en la imagen la caja verde de verdad fundamental está sobre el balón, a la izquierda, y
**la caja del seguidor está muy a la derecha, sobre un jugador distinto**. En el f2798 sí estaba sobre
el balón. Es decir: el seguidor acaba de derivar, el veto lo detecta, y `acc_bal` lo penaliza.

Esto no contradice la tabla, la **reinterpreta**: la métrica de presencia da por bueno cualquier
"presente" mientras el objetivo esté en el encuadre, **mire donde mire la caja**. Un veto que detecta
derivas sobre fotogramas presentes no puede cobrar nada en `acc_bal` y sólo puede perder. Los 146
vetos "equivocados" de TLP no están medidos: no se sabe cuántos son como este.

## 5. Estimación contra realidad

| | estimado (§6 del pre-registro) | real |
| --- | --- | --- |
| Y1 | **"el veto compra"**, +0.02 a +0.08 | **+0.000, "no compra"** |
| Y2 | "no cuesta", menos de 0.02 | +0.000, "no cuesta" |
| `J` | 0.5 a 2.0 diagonales | 0.651 |
| falsos-presentes vetados | 20-50% | **6.0%** (25 de 416) |
| secuencias con `acc_bal` NaN | 1 a 3 | 1 (`Jet3`) |

La predicción arriesgada falla. La estimación de cobertura del veto falla por un factor de tres a
ocho, y en la dirección que importa: la continuidad de movimiento no ve casi ninguna de las derivas
que la nota 36 contó.

## 6. Qué no se midió

- **Cuántos de los 146 vetos sobre fotogramas presentes son como `KinBall1`**, es decir, derivas
  reales que la métrica de presencia no puede penalizar. Es la medida que decidiría si el veto sirve,
  y necesita IoU contra la verdad fundamental fotograma a fotograma, que no está pre-registrado aquí.
- **La otra vía del §9 de la nota 36**, la de apariencia contra la última caja presente. Sigue sin
  tocarse y sí cuesta píxeles.
- **Otros `W` y otros percentiles.** Se fijó un solo par de antemano y no se ha barrido, a propósito:
  la nota 34 §4 midió lo fácil que es elegir un percentil mirando el conjunto de evaluación.
- **Los otros canales y el otro brazo.** Todo es `conf` sobre `asym_b`.
- La verificación visual cubre **dos fotogramas de dos secuencias de TLP**. Nada de UAV123.

## 7. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

El veto de continuidad, tal y como se pre-registró, no sirve: dispara 171 veces para acertar 25, y
sólo alcanza el 6% de los falsos-presentes. Eso es un negativo limpio y cierra la vía barata que
proponía la nota 36.

Pero el fotograma de `KinBall1` deja algo más incómodo que un negativo. Durante todo el arco —notas 31
a 37— la métrica ha sido "¿está el objetivo en el encuadre?", y esa pregunta **no distingue** un
seguidor que sigue al objetivo de uno que ha cambiado de objeto mientras el objetivo sigue visible. La
nota 36 ya había medido que ese cambio de objeto es el fallo dominante. Juntando las dos: la métrica
con la que se han puntuado siete notas es ciega a la mitad del fallo que interesa, y cualquier regla
que ataque la deriva va a parecer neutra o dañina bajo ella.

Si eso es así, la tanda siguiente no es otra regla de decisión sino **cambiar el marcador**: puntuar
IoU contra la verdad fundamental en los fotogramas presentes, no sólo presencia. Es reanálisis, la
verdad fundamental está en los ficheros de TLP y UAV123, y decidiría de una vez si el arco entero ha
estado midiendo lo que creía.
