# El marcador aguanta mejor de lo que dije, y `conf` sigue siendo ciega a la identidad

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:27Z -> 2026-08-05T08:33Z (reloj leído, no estimado — ver la nota 36 §2)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON y verdad fundamental ya commiteados
**Datos:** ajuste `raw/asym-lt/` (33 de UAV123 con hueco), evaluación `raw/tlp-presence27/` (27 de TLP)
**Código:** `analysis/on_target.py`, `analysis/peek.py`, pre-registro [`PREREG-cambiar-el-marcador.md`](PREREG-cambiar-el-marcador.md)

## 1. Por qué existe la tanda

El §7 de la nota 37 acusó al marcador del barrido entero: que la métrica de presencia da por bueno
cualquier "presente" mientras el objetivo esté en el encuadre, mire donde mire la caja, y que por
tanto las notas 31 a 37 son ciegas a la mitad del fallo. Venía de una sola imagen. Esta tanda la mide
sobre los dos conjuntos completos, con la verdad fundamental que ya está en el repositorio.

    analysis/on_target.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

El autocomprobante exige n = 27 y 33, IoU 1.0/0.0 sobre un caso sintético, y que `KinBall1` f2803
—el fotograma que la nota 37 §4 abrió y miró— salga ACIERTO-HOY y fuera de objetivo. Sale, con
`iou_gt` **0.000**.

Cero tiempo de dispositivo.

**Fallo de proceso, el noveno del barrido, anotado y no resuelto a posteriori.** El §6 del
pre-registro pide un cuarto autocomprobante que el código **no implementa**: reproducir `decidido`
= 0.312 de mediana por secuencia sobre TLP, el ancla de las notas 33 y 37. `on_target.py` no calcula
cobertura en ningún sitio —trabaja sólo sobre fotogramas presentes con caja, donde `decidido` no está
definido tal y como lo mide `jump_veto.py`— así que la comprobación no era aplicable y se escribió sin
darme cuenta al copiar el §6 del pre-registro anterior. La banda sí es la misma: `on_target.py` la
reajusta sobre UAV123 e imprime **tau_lo 0.3964 tau_hi 0.7302**, los dos números de la nota 33. Queda
escrito aquí en vez de corregido allí. Van nueve.

## 2. Corrección explícita a la nota 37 §7

**Donde el §7 de la nota 37 dice "la métrica ... es ciega a la mitad del fallo que interesa", hay que
leer: el 25.0% de los aciertos de TLP y el 10.5% de los de UAV123 están fuera del objetivo.** No es la
mitad. La acusación estaba construida sobre un solo fotograma extremo y esta tanda la acota: el
marcador tiene un sesgo medible a su favor, no un agujero.

Lo que sí sobrevive de aquella lectura, y con más fuerza, es la otra mitad: `conf` no sabe si la caja
está en el objetivo (§4).

## 3. Cuánto del marcador es humo

Fotogramas PRESENTES que la puerta llama presente —los que hoy cuentan como acierto— con IoU contra
la verdad fundamental, corte en objetivo 0.5. Descriptivo y sin p, agregado sobre fotogramas:

| conjunto | secuencias | ACIERTO-HOY | en objetivo | `iou_gt` mediano |
| --- | --- | --- | --- | --- |
| TLP | 27 | 27594 | **0.750** | 0.781 |
| UAV123 | 33 | 3627 | **0.895** | 0.799 |

Uno de cada cuatro aciertos de TLP y uno de cada diez de UAV123 son la puerta acertando sobre una caja
que no está en el objetivo. Es un sesgo real del marcador y no estaba medido en ninguna de las siete
notas anteriores, pero **el marcador no está roto**: tres cuartas partes de los aciertos son aciertos
de verdad.

## 4. Los dos contrastes

| id | pregunta | conjunto | n | resultado | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Z1 | ¿`en_objetivo_hoy` > 0.5? | TLP | **27** | 18/27, mediana 0.756 | 1.2e-01 | 2.4e-01 | **intermedio** |
| Z2 | `auc_id` − 0.5 | TLP | **27** | 16/27, mediana **+0.049** | 3.4e-01 | 3.4e-01 | **`conf` es ciega a la identidad** |

**Las dos celdas tienen n = 27**, por encima del mínimo de 25 del barrido. Son las primeras del arco
desde la nota 33 que no hay que declarar descriptivas por tamaño. Ninguna secuencia se quedó fuera por
los mínimos de 5 fotogramas, en TLP ni para Z1 ni para Z2.

Z1 sale **intermedio** por la regla pre-registrada: 18 secuencias de 27 con más de la mitad de sus
aciertos en el objetivo, contra un requisito de 19, y con p Holm 0.24. La mediana por secuencia es
0.756. No se toca el umbral: 18 no es 19.

Z2 es el resultado que importa. `auc_id` mide si `conf` separa, **dentro de los fotogramas
presentes**, los que tienen la caja en el objetivo de los que no. La mediana por secuencia es 0.549 —
0.049 por encima del azar— y no es distinguible de 0.5 (16/27, p 0.34). **La señal que alimenta la
puerta no lleva información sobre si el seguidor está mirando lo que debe.**

UAV123, mismas columnas y sin p, descriptivo: n = 30 secuencias con al menos 5 aciertos,
`en_objetivo_hoy` mediano **0.901**, por encima de 0.5 en 21 de 30, `auc_id` mediano **0.593** sobre
28 secuencias. El patrón es el mismo, algo más favorable, y **no replica** nada: es el conjunto sobre
el que se ajustó la banda.

## 5. Las dos verificaciones visuales, y la primera matiza el 25%

    analysis/peek.py raw/tlp-presence27/asym_b__Sam.json  2168 2178 2188 --out /tmp/sam.png
    analysis/peek.py raw/tlp-presence27/asym_b__Jet5.json 2865 2875 2885 --out /tmp/jet5.png

**Fuera de objetivo — `Sam`, fotograma 2178, `conf` 0.933, `iou_gt` 0.138.** Abierta la imagen: la
verdad fundamental (verde) es el **torso** del bailarín; la caja del seguidor (magenta) es el cuerpo
entero y, en el f2178, se ensancha hasta cubrir a varios invitados sentados a la derecha. En el f2168
y el f2188 pasa lo mismo en menor grado: caja de cuerpo entero contra anotación de torso.

Esto **no es deriva a otro objeto**: el seguidor está sobre la persona correcta. Es un desajuste de
extensión, en parte por crecimiento de la caja y en parte porque la anotación de TLP es más ceñida que
lo que el seguidor propone. Así que el 25.0% de "fuera de objetivo" del §3 **mezcla dos cosas** —
identidad equivocada, como `KinBall1` f2803 con `iou_gt` 0.000, y extensión equivocada sobre el objeto
bueno, como este— y esta tanda no las separa. No se ha medido en qué proporción.

**En objetivo — `Jet5`, fotograma 2875, `conf` 0.934, `iou_gt` 0.851.** La caja está exactamente sobre
el avión. Confirma la clase. Y de regalo, una observación descriptiva: en los tres fotogramas de esa
imagen la caja es igual de buena y `conf` vale 0.464, 0.934 y 0.566. Es Z2 visto de cerca.

## 6. Estimación contra realidad

| | estimado (§5 del pre-registro) | real |
| --- | --- | --- |
| Z1 | "intermedio" | **"intermedio"** |
| Z2 | "`conf` es ciega a la identidad" | **"`conf` es ciega a la identidad"** |
| `en_objetivo_hoy` mediano | 0.45 a 0.75 | 0.756 |
| `auc_id` mediano | 0.48 a 0.56 | 0.549 |
| `iou_gt` mediano agregado | 0.4 a 0.7 | **0.781** |
| secuencias cortas para Z1 / Z2 | 3-8 / 8-15 | **0 / 0** |

Las dos predicciones arriesgadas aciertan, que es lo primero que pasa en el arco desde la nota 33. La
estimación de secuencias cortas vuelve a fallar, y por tercera vez seguida, pero **por primera vez en
la dirección contraria**: se ensanchó a propósito tras quedarse baja en las notas 35 y 36 y aquí no
sobra ninguna secuencia. El motivo es estructural y ahora se ve: los fotogramas presentes son la clase
abundante, así que exigir 5 de ellos no filtra nada.

## 7. Qué no se midió

- **La descomposición del 25%** entre identidad equivocada y extensión equivocada. Es lo que decidiría
  si la vía de la nota 36 §9 sigue viva, y hace falta un criterio que distinga "otra cosa" de "lo
  mismo mal encuadrado" — por ejemplo IoU contra la verdad fundamental **y** distancia entre centros
  normalizada, juntas.
- **Los fotogramas presentes que la puerta llama AUSENTE**, que hoy cuentan como fallo. Puede que
  parte de ellos sean cajas buenas con `conf` baja, y entonces el marcador también se equivoca en la
  otra dirección. No estaba pre-registrado.
- **El efecto de todo esto sobre las notas 31 a 37.** Ninguna se ha vuelto a puntuar con IoU.
- **Los otros canales y el otro brazo.** Todo es `conf` sobre `asym_b`.
- La verificación visual cubre **dos fotogramas de dos secuencias de TLP**. Nada de UAV123.

## 8. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

Me pasé en la nota 37. El marcador tiene un sesgo del 25% en TLP y del 10% en UAV123, que es
suficiente para exagerar todo lo que el arco ha medido pero no para invalidarlo: las notas 31 a 37
siguen diciendo lo que decían, con los tamaños de efecto inflados en un factor que ahora está acotado.
Y una parte de ese 25% ni siquiera es el fallo que me preocupaba — `Sam` es el seguidor acertando de
persona y fallando de encuadre.

Lo que queda en pie, y es el resultado duro de esta tanda, es Z2: **`auc_id` mediano 0.549 sobre 27
secuencias**. `conf` no distingue una caja sobre el objetivo de una caja sobre otra cosa. Junto con la
nota 36 (DERIVA es el 61.3% de los falsos-presentes) y la nota 37 (el veto de continuidad alcanza el
6% de ellos), el cuadro es coherente y cierra el arco de la puerta: el fallo dominante es de
identidad, la señal disponible no lo ve, y ninguna regla de decisión sobre esa señal —umbral, banda,
histéresis o veto— podía haberlo arreglado. La única vía que queda de las que nombró la nota 36 §9 es
la de apariencia contra la última caja presente, y esa sí cuesta píxeles y dispositivo.

## 9. Qué responde

**RQ:** ¿el marcador de presencia del barrido cuenta como acierto al seguidor que mira otra cosa? —
**En parte, y menos de lo que dijo la nota 37 §7: el 25.0% de los 27594 aciertos de TLP y el 10.5% de
los 3627 de UAV123 tienen la caja fuera del objetivo (`iou_gt` < 0.5), con `iou_gt` mediano 0.781 y
0.799. Z1 sale "intermedio" (18/27 secuencias por encima de la mitad, contra un requisito de 19). La
verificación visual matiza ese 25%: en `Sam` f2178 el fallo es de extensión sobre la persona correcta,
no de identidad, y las dos cosas no se han separado. El resultado firme es Z2: `conf` es ciega a la
identidad, `auc_id` mediano 0.549 sobre n = 27, indistinguible del azar. Las dos celdas tienen n = 27
y son las primeras del arco desde la nota 33 que no caen por debajo del mínimo.**
