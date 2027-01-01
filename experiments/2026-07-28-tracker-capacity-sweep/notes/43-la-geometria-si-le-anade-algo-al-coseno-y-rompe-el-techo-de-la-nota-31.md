# La geometría sí le añade algo al coseno, y rompe el techo de la nota 31

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:55Z -> 2026-08-05T08:58Z (reloj leído, no estimado)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON y verdad fundamental ya commiteados
**Datos:** `raw/tlp-presence27/` (27 de TLP, con p) y `raw/asym-lt/` (33 de UAV123, descriptivo)
**Código:** `analysis/deform_presence.py`, `analysis/peek.py`, pre-registro [`PREREG-la-geometria-ve-la-presencia.md`](PREREG-la-geometria-ve-la-presencia.md)

## 1. Por qué existe la tanda

Las notas 41 y 42 puntuaron los canales contra la **identidad**. La banda desplegada no decide
identidad: decide **presencia**, y ahí el ranking ya estaba medido desde la nota 31 §6 —`conf` 0.663,
`conf_cos` **0.781** sobre TLP `asym_b`— y el 0.781 lleva doce notas siendo el techo del barrido. Lo
que no se había medido nunca es la **deformación de la caja** contra presencia, aunque salió el mejor
canal de identidad de la nota 41 y aunque la nota 42 midió que solapa poco con el coseno.

    analysis/deform_presence.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

El autocomprobante es el más exigente del arco: antes de imprimir nada, el cargador tiene que
reproducir **los dos** números de la nota 31 §6 —0.781 para el coseno y 0.663 para el pico— sobre una
población construida de cero y con otro criterio de entrada. Los reproduce a la tercera cifra.

## 2. Los dos contrastes

Medianas por secuencia. `combo` y `cos común` van sobre el subconjunto de fotogramas donde el coseno y
la deformación están definidos los dos, para que Y2 compare lo mismo con lo mismo.

| conjunto | n | `conf` | `conf_cos` | deformación | **combinado** | `cos` común |
| --- | --- | --- | --- | --- | --- | --- |
| TLP (27, no visto) | 27 | 0.663 | 0.781 | 0.806 | **0.862** | 0.780 |
| UAV123 (calibración) | 33 | 0.711 | 0.714 | 0.716 | **0.758** | 0.709 |

| id | contraste | conjunto | n | mediana | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Y1 | `auc_pres(deform)` − `auc_pres(cos)` | TLP | **27** | **+0.001** | 14/27 | 5.6e-01 | 5.6e-01 | **empatan** |
| Y2 | `auc_pres(combo)` − `auc_pres(cos)` | TLP | **27** | **+0.043** | 20/27 | 1.4e-03 | 2.8e-03 | **la geometría le añade algo al coseno** |

**Nivel absoluto: `auc_pres(combo)` mediano en TLP 0.862, contra el 0.781 del coseno. Lo supera.**

Es el primer resultado del barrido que **mejora** el techo de la nota 31 en vez de confirmarlo, y sale
de una señal que ya estaba en cada fila del JSON.

**Cómo no sobreleer esto.** Seis avisos, y los tres primeros son serios:

1. **Y1 y la columna de deformación no dicen lo mismo, y no se contradicen.** La columna da 0.806 y el
   contraste pareado da +0.001: la mediana de las diferencias no es la diferencia de las medianas.
   Secuencia a secuencia, la geometría le gana al coseno en 14 de 27, o sea una moneda. **Empatan**, y
   la columna 0.806 no autoriza a decir que la geometría sola sea mejor.
2. **Esto es un AUC de canal, no una puerta.** La nota 32 midió exactamente esto: un canal mejor no
   garantiza una regla mejor. Un `auc_pres` de 0.862 no dice qué umbrales usar, cuánto se decide ni
   cuánto cuesta en falsos positivos, y las notas 33 y 34 midieron que la banda ya está en su óptimo
   **sobre `conf`**. Nada de esto está desplegado ni medido como decisión.
3. **La deformación no se puede calcular en frío.** Necesita 30 cajas anteriores, así que no existe en
   los primeros 30 fotogramas ni sirve para el arranque. Es un canal de régimen permanente, y el
   problema de la Parte V —el arranque en caliente— es justo el otro.
4. **UAV123 replica en dirección y magnitud** (combinado 0.758 contra coseno 0.709, +0.049 por
   columna), lo que es más de lo que ha hecho ningún resultado del arco. Va sin p y es el conjunto de
   calibración.
5. **Ninguna secuencia fuera de los mínimos**, ni en TLP ni en UAV123: los 33 y los 27 completos. Es
   la primera celda del arco con las 33.
6. Un brazo, `asym_b`. Nada del otro.

## 3. La verificación visual

    analysis/peek.py raw/tlp-presence27/asym_b__MotorcycleChase.json 106 1887 --out /tmp/motorcycle.png

El §6 del pre-registro fijó la secuencia de `auc_pres(deform)` más alto —`MotorcycleChase`, 0.977— y en
ella el fotograma ausente más deformado y un presente sin deformar.

- **f106, presente, deformación 0.000, `conf` 0.705, `cos` +0.460.**
- **f1887, ausente, deformación 2.566, `conf` 0.460, `cos` −0.176.**

Abierta la imagen: en el f106 la caja magenta está pegada a la moto, sobre la verde. En el f1887 el
objetivo ya no está —la toma ha cortado a otra cámara, primer plano nocturno y borroso de un coche— y
la caja del seguidor **ocupa el fotograma entero**, con el borde magenta pegado a los cuatro lados.
`exp(2.566)` = **13 veces** el área que tenía. La geometría delata la ausencia sin mirar el contenido.

Y otra vez el mismo contraejemplo: `conf` vale 0.460 en el fotograma ausente, por encima de `tau_lo`
(0.3964). El pico no se entera de que el objetivo no está; el coseno sí (−0.176) y la caja también.

## 4. Estimación contra realidad

| | estimado (§4 del pre-registro) | real |
| --- | --- | --- |
| Y1 | "la geometría es peor", −0.05 a −0.15 | **+0.001, "empatan"** |
| Y2 | "intermedio", +0.01 a +0.03 | **+0.043, "le añade algo"** |
| `auc_pres(deform)` mediano en TLP | 0.58 a 0.68 | **0.806** |
| `auc_pres(combo)` mediano en TLP | 0.77 a 0.82 | **0.862** |
| secuencias fuera por los mínimos | 0 a 3 en TLP, 1 a 6 en UAV123 | **0 y 0** |

Las dos predicciones arriesgadas fallan, y esta vez por debajo: el razonamiento del §4 —"cuando el
objeto sale de plano el seguidor puede seguir devolviendo una caja estable sobre lo que sea"— es justo
lo que el f1887 desmiente. Cuando el objetivo desaparece de verdad, la caja no se queda estable: se
desparrama. La estimación del nivel de la deformación falla por 0.13.

## 5. Qué no se midió

- **Ninguna puerta, ningún umbral, ninguna tasa de decisión.** Ver el aviso 2 del §2. Convertir esto
  en una regla es la tanda siguiente y tiene su propio pre-registro pendiente.
- **Ninguna otra combinación ni ningún peso.** Media de rangos o nada, por la regla 4 del
  pre-registro.
- **El arranque.** Los primeros 30 fotogramas no tienen canal.
- **La ventana de 30 no se barrió.** Es el valor sellado en la nota 41, heredado de la nota 36.
- **El otro brazo**, y el efecto de la resolución.
- **Por qué la deformación ve presencia.** El f1887 sugiere un mecanismo (la respuesta se aplana y la
  caja se desparrama) pero es un fotograma.
- La verificación visual cubre **dos fotogramas de una secuencia de TLP**, la más favorable a la
  geometría y elegida de antemano. Nada de UAV123.

## 6. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

El techo de 0.781 de la nota 31 no era del problema, era de haber mirado sólo canales de apariencia.
Doce notas midiendo reglas sobre `conf` y variantes del coseno, y la señal que faltaba no era una
señal de imagen: era **la forma de la propia caja**. Es coherente con la nota 42 —solapan poco porque
miran cosas distintas— y ahora se ve para qué sirve ese poco solape: en presencia sí se suman
(+0.043 pareado, 20 de 27, y +0.081 de nivel), mientras que en identidad no se sumaban.

La lectura mecánica que me parece más probable, marcada como interpretación: cuando el objetivo se va,
el mapa de respuesta se aplana y el seguidor deja de tener un máximo con estructura, así que la caja
que deriva de él se desparrama. Eso es un fallo **de segundo orden** —no el valor del pico, sino la
geometría del resultado— y por eso ningún umbral sobre `conf` podía capturarlo por bien calibrado que
estuviese. Explica de paso por qué las notas 33 y 34 encontraron la banda en su óptimo y aun así
inútil: estaba en el óptimo de un canal que no lleva esa información.

El aviso que hay que repetir hasta que esté medido: esto es un AUC, no una puerta, y la nota 32 ya
enseñó que la traducción no es automática. Y el canal no existe en los primeros 30 fotogramas, que es
justo donde vive el problema de la Parte V.

## 7. Qué responde

**RQ:** ¿la deformación de la caja ve la presencia, y le añade algo al coseno? — **Sola no le gana al
coseno (Y1, mediana +0.001, gana en 14/27, "empatan", n = 27), pero combinada con él por media de
rangos sí le añade: mediana +0.043, gana en 20 de 27, p Holm 2.8e-03, y el nivel absoluto sube de
0.781 a `auc_pres` 0.862 sobre las 27 de TLP no vistas, con UAV123 replicando la dirección (0.709 a
0.758). Es el primer resultado del barrido que rompe el techo de la nota 31 en vez de confirmarlo, y
sale de una señal que el seguidor ya escribía. La verificación visual en `MotorcycleChase` f106 contra
f1887 enseña el mecanismo: con el objetivo fuera de plano la caja ocupa el fotograma entero, 13 veces
su área, mientras `conf` sigue en 0.460, por encima de `tau_lo`. Sigue siendo un AUC de canal y no una
puerta —aviso de la nota 32— y no existe en los primeros 30 fotogramas.**
