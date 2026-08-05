# Dos canales gratis sí ven la identidad, y `conf` no

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:44Z -> 2026-08-05T08:48Z (reloj leído, no estimado)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON y verdad fundamental ya commiteados
**Datos:** `raw/tlp-presence27/` (27 de TLP, con p) y `raw/asym-lt/` (33 de UAV123, descriptivo)
**Código:** `analysis/id_channels.py`, `analysis/peek.py`, pre-registro [`PREREG-alguna-senal-ve-la-identidad.md`](PREREG-alguna-senal-ve-la-identidad.md)

## 1. Por qué existe la tanda

La nota 40 cerró el arco de reglas sobre `conf` con un cuadro duro: el canal no ve identidad
(`auc_id` 0.549), no mejora al controlar la caja (+0.002), no codifica tamaño (−0.001) y como
detector de presencia se queda en `auc_pres` 0.663 en datos no vistos. Su §7 dejó dicho que la
pregunta siguiente ya no era otra regla sobre `conf` sino **qué señal tiene el seguidor que sí
discrimine**, y señaló a `conf_cos` como el único candidato barato sin medir.

Esta tanda pregunta eso, con dos candidatas en vez de una y las dos ya escritas en el JSON: el coseno
contra la plantilla del fotograma 0, y cuánto se ha deformado la caja contra su propio pasado
reciente. Ninguna cuesta un píxel nuevo.

    analysis/id_channels.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

`auc_id` es el AUC del canal separando, **dentro de los fotogramas presentes**, los que tienen la caja
sobre el objetivo (`iou_gt >= 0.5`) de los que no. 0.5 = el canal no ve nada. El autocomprobante exige
n = 27 y 33 al cargar, deformación 0.0 exacta para área constante, AUC sintético 1.0 y 0.5, y sobre
todo que `auc_id(conf)` mediano en TLP vuelva a salir **0.549**, el número de la nota 38. Pasa entero.

## 2. Fallo de proceso 11: la ventana de 30 no viene de donde dice el pre-registro

El §2 del pre-registro dice que "la ventana de 30 y la definición son las de
`analysis/false_present.py`, que ya está sellado". Es falso: `false_present.py` calcula
`area(box) / a0` contra el **área de la última caja presente**, con `BLOAT = 4.0` como umbral, y no
usa ninguna mediana móvil ni ninguna ventana de 30. La ventana de 30 sale de la nota 36, que es donde
se usó para la clase REVENTON.

Por la regla 1 del propio pre-registro, esto **se anota y no se resuelve a posteriori**: el
pre-registro no se toca. El código implementa la definición numérica explícita del §2 —área entre la
mediana de las 30 áreas anteriores, sobre el índice de fotograma en bruto, indefinida sin 30
previas—, que es la que el documento fija con números; lo que está mal es la atribución. Van once en
el barrido.

## 3. Los dos canales, y sus niveles

Descriptivo, medianas de `auc_id` por secuencia:

| conjunto | n | `conf` | `conf_cos` | deformación |
| --- | --- | --- | --- | --- |
| TLP (27, no visto) | 27 | 0.549 | **0.693** | **0.727** |
| UAV123 (33, calibración) | 28 | 0.593 | 0.709 | 0.669 |

| id | contraste | conjunto | n | mediana | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| U1 | `auc_id(conf_cos)` − `auc_id(conf)` | TLP | **27** | **+0.114** | 22/27 | 6.0e-04 | 1.2e-03 | **el coseno ve algo de identidad** |
| U2 | `auc_id(deform)` − `auc_id(conf)` | TLP | **27** | **+0.125** | 21/27 | 1.1e-03 | 1.2e-03 | **la geometría ve algo de identidad** |

Los dos umbrales pre-registrados (mediana >= +0.05, gana en >= 19 de 27, q < 0.05) se cumplen con
margen y en las dos celdas. Es el primer positivo del arco desde la nota 31.

**Cómo no sobreleer esto.** Cuatro avisos:

1. **n = 27 en las dos celdas**, por encima del mínimo de 25, y la familia Holm es de 2. Correcto.
2. Es el **contraste pareado** el que sale positivo. El nivel absoluto es lo que decide si sirve, y el
   propio pre-registro fijó el listón antes de ver nada: por debajo de 0.60 no se construye nada.
   `conf_cos` 0.693 y deformación 0.727 lo pasan; **ninguno llega a 0.75**, que es lo que el §4 puso
   como mínimo para una regla útil encima. Son canales mediocres, sólo que mucho menos ciegos que
   `conf`.
3. **UAV123 no replica el orden.** Ahí la deformación (0.669) queda **por debajo** del coseno (0.709),
   al revés que en TLP. UAV123 va sin p, es el conjunto de calibración de todo el arco, y sus objetivos
   son pequeños y lejanos: una caja de 20 px se deforma por ruido de un píxel. El orden entre los dos
   canales **no está establecido**; lo que replica en los dos conjuntos es que los dos superan a `conf`.
4. Fuera por los mínimos de 5: **ninguna de las 27 de TLP**. En UAV123 se quedan fuera cinco
   —**`person10`, `person19_1`, `person19_2`, `person7_1`, `person8_1`**— por no llegar a 5 fotogramas
   fuera de objetivo, y una sexta más en la columna de deformación por no llegar a 30 cajas previas.
   Son las secuencias donde el seguidor casi nunca se sale, o sea las fáciles: la columna de UAV123
   está sesgada hacia las difíciles.

## 4. La verificación visual

    analysis/peek.py raw/tlp-presence27/asym_b__PolarBear2.json 1034 1582 --out /tmp/polarbear2-deform.png

El §6 del pre-registro fijó el canal mejor por nivel absoluto (deformación, 0.727), su secuencia más
alta (`PolarBear2`, `auc_id` 0.968) y en ella los dos fotogramas presentes que ese canal separa mejor.

- **f1034, deformación 0.000, `conf` 0.616, `conf_cos` +0.213, en objetivo.**
- **f1582, deformación 1.852, `conf` 0.306, `conf_cos` −0.005, fuera de objetivo.**

Abierta la imagen, es exactamente lo que la tabla promete y por una vez sin matices. En el f1034 la
caja magenta se superpone a la verde sobre el oso. En el f1582 la verdad fundamental es una caja
pequeña en el borde izquierdo —el oso se ha ido lejos— y la caja del seguidor es un rectángulo enorme
tumbado sobre la vegetación del centro, sin nada dentro: `exp(1.852)` = 6.4 veces el área que tenía.
El fallo se ve a simple vista **en la geometría**, no en el contenido.

De paso: en este par `conf` también separa (0.616 contra 0.306) y `conf_cos` separa mucho
(+0.213 contra −0.005). El fotograma elegido es el mejor caso de la mejor secuencia; el `auc_id`
mediano de 0.549 de `conf` dice que esto no es lo típico.

## 5. Estimación contra realidad

| | estimado (§4 del pre-registro) | real |
| --- | --- | --- |
| U1 | "intermedio", +0.02 a +0.06 | **+0.114, "el coseno ve algo de identidad"** |
| U2 | "la geometría ve algo", +0.05 a +0.12 | **+0.125, acertado (por arriba del rango)** |
| `auc_id` absoluto `conf_cos` | 0.55 a 0.62 | **0.693** |
| `auc_id` absoluto deformación | 0.58 a 0.68 | **0.727** |
| ninguno llega a 0.75 | — | **se cumple** (0.727 el mayor) |
| secuencias fuera por los mínimos | 0 a 3 de 27 | **0** en TLP; 5 (y 6 en deformación) de 33 en UAV123 |

La predicción arriesgada acierta la mitad: la dirección de las dos y la clase de U2, pero se queda
corta en las cuatro magnitudes, y falla la clase de U1. La estimación de secuencias cortas acierta por
primera vez en cinco intentos (notas 35, 36, 38 y 40 fallaron), y acierta porque el §4 razonó el
motivo en vez de repetir el número: los mínimos de 5 no filtran nada donde las poblaciones por
secuencia son grandes. En UAV123 sí filtran, y por la razón que no estaba prevista —pocos fotogramas
**fuera de objetivo**, no pocos fotogramas.

## 6. Qué no se midió

- **Si los dos canales son redundantes entre sí.** `conf_cos` y la deformación pueden estar viendo el
  mismo fallo. No hay ni una correlación entre ellos ni un canal combinado; no estaba pre-registrado.
- **Ninguna regla, ninguna puerta.** Esto es un AUC de canal. Que un canal tenga `auc_id` 0.73 no dice
  qué umbral usarlo ni cuánto cuesta en falsos positivos, y la nota 32 ya midió que un canal mejor no
  garantiza una puerta mejor.
- **El otro brazo.** Todo es `asym_b`.
- **La ventana de 30 no se barrió.** Es el valor del pre-registro, heredado de la nota 36 (ver el §2).
- **Presencia.** `auc_id` es identidad dentro de los presentes; no dice nada sobre ausentes, que es
  para lo que la banda se calibró.
- La verificación visual cubre **dos fotogramas de una secuencia de TLP**, el mejor caso elegido de
  antemano. Nada de UAV123 y nada de `conf_cos`.

## 7. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

El techo de la nota 40 era del canal, no del problema. Nueve notas de reglas sobre `conf` no
compraron nada porque `conf` es casi ciega a lo que se le preguntaba, y dos señales que el seguidor ya
escribía en cada fila del JSON —una de apariencia, otra puramente geométrica— la superan en +0.11 y
+0.12 de AUC sobre datos no vistos, sin costar un milisegundo de dispositivo. Eso es un fallo de
diseño mío, no del seguidor: se eligió `conf` como canal en la nota 31 por ser el que la banda ya
usaba, y no se comprobó nunca contra las alternativas gratis que tenía al lado.

Lo segundo que leo es que la deformación no es una señal de apariencia disfrazada. En `PolarBear2`
f1582 la caja está sobre vegetación, no sobre un oso, y lo que delata el fallo es que ocupa 6.4 veces
lo que ocupaba: **el seguidor deja el rastro de su propio error en la geometría de la caja**, aunque
el canal de confianza no se entere. Eso, si aguanta, es más barato que cualquier descriptor.

Y el aviso: 0.727 no es 0.75, y el orden de los dos canales se da la vuelta entre conjuntos. Lo
honesto es decir que hay dos candidatos vivos donde antes no había ninguno, no que el problema esté
resuelto.

## 8. Qué responde

**RQ:** ¿alguna señal que el seguidor ya registra ve la identidad, o son todas tan ciegas como `conf`?
— **Las dos que se probaron la ven, y `conf` es la peor de las tres. Sobre TLP no visto, `auc_id`
mediano 0.549 para `conf`, 0.693 para `conf_cos` (U1 +0.114, gana en 22/27, p Holm 1.2e-03) y 0.727
para la deformación de la caja contra la mediana de sus 30 áreas anteriores (U2 +0.125, 21/27, p Holm
1.2e-03), las dos celdas con n = 27 y familia Holm de 2. Ninguno alcanza el 0.75 que el pre-registro
fijó como mínimo para construir una regla encima, y el orden entre los dos se invierte en UAV123
(0.709 el coseno contra 0.669 la deformación), donde los objetivos son pequeños. La verificación
visual en `PolarBear2` f1034 contra f1582 enseña el mecanismo: caja 6.4 veces mayor tumbada sobre
vegetación, con el oso lejos y fuera de ella.**
