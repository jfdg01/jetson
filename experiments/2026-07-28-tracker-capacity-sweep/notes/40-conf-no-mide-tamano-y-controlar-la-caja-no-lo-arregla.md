# `conf` no mide tamaño, y controlar la caja no lo arregla

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:39Z -> 2026-08-05T08:41Z (reloj leído, no estimado)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON y verdad fundamental ya commiteados
**Datos:** `raw/tlp-presence27/` (27 de TLP, con p) y `raw/asym-lt/` (33 de UAV123, descriptivo)
**Código:** `analysis/what_conf_sees.py`, `analysis/peek.py`, pre-registro [`PREREG-que-mide-conf.md`](PREREG-que-mide-conf.md)

## 1. Por qué existe la tanda

El §7 de la nota 39 propuso, desde una sola imagen (`PolarBear2` f4632: `iou_gt` 0.992, `conf` 0.379,
descartado), que **el canal mide dificultad de apariencia y no presencia**. El pre-registro partió esa
frase en dos mitades falsables: si es así, el canal debería verse mejor al quitar de la clase
"presente" los fotogramas donde el seguidor iba mal (V1), y `conf` debería subir con el tamaño
aparente del objeto (V2).

    analysis/what_conf_sees.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

Aquí la banda no interviene: se mide el canal, no la regla. El autocomprobante exige n = 27 y 33, AUC
sintético 1.0 y 0.5, Spearman sintético 1.0, y que `PolarBear2` f4632 siga siendo presente, en
objetivo y con `conf` 0.379. Pasa entero.

## 2. Corrección explícita a la nota 39 §7

El pre-registro fijó de antemano que, si V2 salía negativo, la nota lo diría con esas palabras:
**la lectura del §7 de la nota 39 estaba equivocada.** `conf` no mide tamaño. El Spearman entre `conf`
y el área de la verdad fundamental, sobre los fotogramas presentes bien seguidos, tiene **mediana
−0.001 sobre 27 secuencias**, y sale positivo en 13 de 27, que es lo que daría una moneda.

`PolarBear2` sigue siendo un caso real —caja perfecta descartada por la puerta— pero la explicación
que le puse no aguanta el conjunto.

## 3. Los dos contrastes

Descriptivo, medianas por secuencia:

| conjunto | n | `auc_pres` | `auc_pres_bueno` | `rho_area` |
| --- | --- | --- | --- | --- |
| TLP | 27 | 0.663 | 0.668 | −0.001 |
| UAV123 | 32 | 0.715 | 0.741 | +0.101 |

| id | contraste | conjunto | n | mediana | sube / positivo | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | `auc_pres_bueno` − `auc_pres` | TLP | **27** | **+0.002** | 17/27 | 7.1e-01 | 1.0e+00 | **el canal no mejora al controlar la caja** |
| V2 | `rho_area` | TLP | **27** | **−0.001** | 13/27 | 9.3e-01 | 1.0e+00 | **`conf` no mide tamaño** |

Las dos celdas con n = 27, por encima del mínimo de 25. Ninguna secuencia de TLP se quedó fuera de los
mínimos de 10. En UAV123 se queda fuera **`uav6`** (83 presentes en objetivo pero sólo 5 ausentes).

**Cómo no sobreleer esto.** Los dos son **nulos acotados, nunca equivalencias**: lo que se puede decir
es que no se ha detectado una mejora de más de 0.02 de AUC al controlar la caja, ni una correlación
con el área de magnitud 0.10, no que valgan cero. Y los dos veredictos "negativos" se apoyan en el
tamaño del efecto, no en la p: con p Holm 1.0 en las dos celdas, un no-rechazo por sí solo no dice
nada. UAV123 va sin p y **no replica** nada: es el conjunto sobre el que se calibró todo el arco, y
ahí `rho_area` sí sale ligeramente positivo (+0.101), justo en el borde del corte de "no mide tamaño".

## 4. La verificación visual, en la secuencia más favorable a la hipótesis

    analysis/peek.py raw/tlp-presence27/asym_b__BreakfastClub.json 1070 5805 --out /tmp/breakfastclub.png

El §6 del pre-registro fijó que se mirara la secuencia de `rho_area` **más alto** de TLP, que es
`BreakfastClub` con +0.587, y en ella los fotogramas presentes en objetivo de `conf` más alta y más
baja. Es decir: el caso elegido de antemano para ser el más favorable a la hipótesis del tamaño.

- **f1070, `conf` 0.915, área de verdad fundamental 12750 px, `iou_gt` 0.864.**
- **f5805, `conf` 0.288, área 13755 px, `iou_gt` 0.854.**

Abierta la imagen: es la misma actriz, con el mismo tamaño aparente —el área del fotograma de `conf`
baja es **mayor**, no menor— y bien seguida en los dos. Lo que cambia es otra cosa: en el f1070 está
de pie, de frente, en el centro del escenario contra la cortina negra; en el f5805 está en el borde
izquierdo, agachada sobre una silla, medio tapada y en penumbra. Pose, oclusión y luz, no escala. En
la secuencia con la correlación más alta del conjunto, los dos extremos la contradicen.

De regalo, una observación descriptiva: `conf_cos` va al revés en esos dos fotogramas, **+0.369 en el
de `conf` 0.915 y +0.426 en el de `conf` 0.288**. Los dos canales del arco discrepan en el caso
extremo, y eso no está medido en ninguna nota.

## 5. Estimación contra realidad

| | estimado (§4 del pre-registro) | real |
| --- | --- | --- |
| V1 | "intermedio", +0.02 a +0.05 | **+0.002, "no mejora"** |
| V2 | "`conf` mide tamaño", +0.30 a +0.55 | **−0.001, "no mide tamaño"** |
| `auc_pres` mediano en TLP | 0.60 a 0.75 | 0.663 |
| secuencias fuera por los mínimos | 2 a 8 de 27 | **0** en TLP, 1 en UAV123 (`uav6`) |

Las dos predicciones arriesgadas fallan, y la de V2 falla del todo: se predijo +0.30 a +0.55 y salió
−0.001. La estimación de secuencias cortas falla por **cuarta vez seguida** (notas 35, 36, 38 y ésta),
y por segunda vez por sobrada. El patrón ya es claro y la conclusión también: en estos dos conjuntos
las poblaciones por secuencia son grandes y los mínimos de 5 o 10 no filtran prácticamente nada; lo
único binding es el número de fotogramas **ausentes**, que es lo que deja fuera a `uav6`.

## 6. Qué no se midió

- **Qué sí explica el salto de `conf`.** Pose, oclusión y luz salen de una imagen, no de una medida.
  Los atributos por fotograma de UAV123 (`att/`) permitirían probarlo en el conjunto de calibración,
  pero TLP no los tiene.
- **La discrepancia `conf` contra `conf_cos`** del §4. Es un dato de dos fotogramas.
- **El otro brazo y los otros canales.** Todo es `conf` sobre `asym_b`.
- **Un `rho` parcial controlando la secuencia** en vez de una mediana de Spearman por secuencia. No
  estaba pre-registrado y no se prueba aquí.
- La verificación visual cubre **dos fotogramas de una secuencia de TLP**. Nada de UAV123.

## 7. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

Me equivoqué en la nota 39 §7, y el error tiene una forma reconocible: expliqué un fotograma con la
primera hipótesis plausible que se me ocurrió y la escribí como si fuera una lectura del conjunto. Es
la cuarta vez en el arco que una imagen genera una hipótesis buena y una explicación mala; lo que ha
funcionado las cuatro veces es que la imagen siguiente estuviera pre-registrada.

Lo que queda es un cuadro consistente y bastante duro sobre el canal. `conf` no sabe de identidad
(nota 38, `auc_id` 0.549), no mejora al quitarle el ruido del seguidor (V1, +0.002), no codifica
tamaño (V2, −0.001), y como detector de presencia se queda en un AUC de 0.663 en datos no vistos. No
es que la banda esté mal calibrada —las notas 33 y 34 midieron que está en su óptimo— es que **el
canal lleva poca información y no se sabe de qué**. Nueve notas de reglas sobre él (31 a 39) y ninguna
compró nada: eso ya no es mala suerte, es el techo del canal.

Si el arco continúa, la pregunta siguiente ya no es una regla sobre `conf` sino **qué señal tiene el
seguidor que sí discrimine**, y el único candidato barato que queda sin medir es `conf_cos`, que el §4
acaba de enseñar discrepando de `conf` justo donde importa.

## 8. Qué responde

**RQ:** ¿qué mide `conf`, presencia o dificultad de apariencia? — **Ninguna de las dos, por lo que se
puede medir aquí. Controlar la calidad de seguimiento no mejora el canal (V1, mediana +0.002 de AUC
sobre n = 27, nulo acotado a 0.02) y `conf` no correlaciona con el área del objetivo (V2, Spearman
mediano −0.001, positivo en 13/27), lo que corrige explícitamente la lectura del §7 de la nota 39. En
`BreakfastClub`, la secuencia de correlación más alta del conjunto, los dos fotogramas extremos
pre-registrados enseñan el mismo objetivo del mismo tamaño con `conf` 0.915 y 0.288, separados por
pose, oclusión y luz. El canal se queda en `auc_pres` 0.663 en TLP y las dos celdas están
correctamente potenciadas (n = 27).**
