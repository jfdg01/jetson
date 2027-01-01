# Las constantes transfieren al otro brazo, y el mecanismo que propuse no era

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T09:06Z -> 2026-08-05T09:14Z (reloj leído, no estimado)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON y verdad fundamental ya commiteados
**Datos:** `raw/asym-lt/` (33 de UAV123, brazo `asym_b`, calibración) y `raw/tlp-presence27/` (27 de TLP, brazo `asym_s`, congelado)
**Código:** `analysis/gate_arm_s.py`, `analysis/peek.py`, pre-registro [`PREREG-la-puerta-en-el-otro-brazo.md`](PREREG-la-puerta-en-el-otro-brazo.md)

## 1. Por qué existe la tanda, y el hecho estructural que la obligó

La nota 44 dejó la puerta sobre `s_nuevo` en **intermedio**: mediana +0.092 de `acc_bal`, 19 de 26,
cobertura a favor, q = 9.3e-02. Falló **sólo por potencia**, así que lo primero que miré fue si la n
se puede subir. **No se puede, y esto es un hecho del conjunto de datos, no del presupuesto:**

- TLP tiene **48 secuencias** en disco y **sólo 27 tienen fotogramas ausentes**. Las otras 21
  (`Alladin`, `Aquarium2`, `Badminton2`, `Basketball`, `Bharatanatyam`, `Boat`, `Boxing3`, `Dashcam`,
  `Drone1`, `Drone3`, `Helicopter`, `Hideaway`, `Jet4`, `Lion`, `Mohiniyattam`, `Parakeet`,
  `PolarBear1`, `PolarBear3`, `Puppies1`, `Rope`, `Violinist`) llevan `isLost` = 0 en **todo** el clip.
  Son 27 y 27 son todas.
- En UAV123, las 33 de `raw/asym-lt/` son **ya todas** las que tienen ausencias.

**El techo de potencia del contraste de la nota 44 es de los conjuntos.** Ninguna cantidad de horas
de Jetson lo mueve; haría falta otro conjunto con ausencias etiquetadas. Eso se documenta salga lo
que salga el resto de la nota, porque cambia qué se puede pedirle al barrido.

Queda entonces un eje sin tocar en trece notas —el **otro brazo**, corrido y commiteado desde el
principio— y de paso la lectura mecánica que dejé en el §7 de la nota 44, que era comprobable.

    analysis/gate_arm_s.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

## 2. La enmienda del pre-registro, hecha antes de correr

El §1b del pre-registro la lleva entera. Resumen: `asym_s` **no existe en el conjunto de
calibración** —`raw/asym-lt/` lleva `asym_b` y `asym_lt`, y `asym_s` sólo está en TLP—, así que
calibrar `asym_s` en UAV123 era imposible y el diseño sellado quince minutos antes era inejecutable.
`asym_lt` no vale de sustituto: lleva la banda desplegada dentro de la propia heurística
(`tau_lo` 0.3920, `tau_hi` 0.7293, `device/trackers.py:1018`), así que su `conf` está contaminado por
las acciones de la regla que se quiere evaluar.

La enmienda —escrita **antes de ver ningún número**, y por eso no cuenta como fallo de proceso: las
constantes se calibran en **`asym_b` sobre UAV123** y se aplican **congeladas** a `asym_s` sobre TLP.
Son los cuatro z de la nota 44 y sus dos bandas, sin reajustar nada.

Esto endurece la pregunta: ya no es "¿el efecto aparece en el otro brazo?" sino **"¿las constantes de
un brazo transfieren a otro?"**, que es lo que pasa al desplegar sobre un seguidor de otra capacidad
sin recalibrar. El precio estaba declarado: un negativo habría sido inseparable entre "el efecto era
del brazo" y "las constantes no transfieren". Salió positivo, así que esa ambigüedad no se cobra.

## 3. Los dos contrastes

Constantes idénticas a la nota 44: `z(conf_cos)` media +0.3083 desviación 0.2807, `z(deform)` media
−0.2808 desviación 0.6101, banda de `conf` +0.3964 / +0.7302, banda de `s_nuevo` −1.1735 / +0.8029.
Ninguna se reajusta.

| brazo | conjunto | regla | n | `decidido` | `acc_bal` | `acc_abs` | sin `acc_bal` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **`asym_s`** | TLP (27, no visto) | R0 | 27 | 0.314 | **0.598** | 0.824 | 0 |
| **`asym_s`** | TLP (27, no visto) | **RN** | 27 | **0.345** | **0.766** | **1.000** | 0 |
| `asym_b` | TLP (27, no visto) | R0 | 27 | 0.312 | 0.668 | 0.856 | 1 |
| `asym_b` | TLP (27, no visto) | RN | 27 | 0.362 | 0.720 | 1.000 | 0 |

| id | contraste | conjunto | n | mediana / rho | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| W1 | `acc_bal(RN)` − `acc_bal(R0)` en `asym_s` | TLP | **27** | **+0.120** | 19/27 | 1.1e-02 | **2.2e-02** | **la puerta nueva aguanta en el otro brazo** |
| W2 | rho(ganancia, fracción de ausentes) en `asym_s` | TLP | 27 | **−0.056** | — | 7.8e-01 | 7.8e-01 | descriptivo |

Las cuatro condiciones del listón se cumplen: mediana +0.120 >= +0.05, 19 victorias >= 19,
q = 2.2e-02 < 0.05 y cobertura **+0.031**, o sea RN decide **más**, no menos. **Es el primer veredicto
positivo del arco.**

**Cómo no sobreleer esto.** Seis avisos, y los dos primeros mandan sobre todo lo demás:

1. **No es una réplica independiente y no arregla la potencia de la nota 44.** Son **las mismas 27
   secuencias**, los mismos fotogramas y los mismos pesos: `asym_s` es `asym_b` con otra geometría de
   ventana. La regla 3 del pre-registro prohíbe juntar los dos brazos para ganar n, y se cumple. Lo
   que esto añade es robustez, no evidencia nueva sobre secuencias nuevas.
2. **Parte del efecto es que el listón bajó, no que la puerta subiera.** R0 pasa de `acc_bal` 0.668 en
   `asym_b` a **0.598** en `asym_s`: la banda desplegada decide **peor** en el brazo pequeño. RN
   también sube (0.720 a 0.766), así que las dos cosas empujan, pero la mediana de +0.120 contra
   +0.092 se explica en buena parte por el denominador. Un lector que se quede con "+0.120 > +0.092,
   luego el efecto es mayor" está leyendo mal.
3. **La n es 27 aquí y 26 en la nota 44.** `Jet3` no tenía `acc_bal` en R0 sobre `asym_b` y sí la
   tiene sobre `asym_s`, así que entra. Un par más, y no elegido: es la aplicación de la misma regla.
4. **`acc_abs` 1.000** vuelve a ser el artefacto de mediana del aviso 3 de la nota 44: pocos ausentes
   decididos por secuencia. Descriptivo y sin p.
5. La cobertura sube menos que en `asym_b` (+0.031 contra +0.050). No cambia el veredicto pero no es
   la misma tabla.
6. Un solo par de brazos, un solo conjunto con p, y las constantes vienen todas del mismo sitio.

## 4. W2 desmiente el mecanismo que propuse en la nota 44

**Corrección explícita.** Donde el §7 de la nota 44 dice *"si eso es general, el efecto debería crecer
con la proporción de ausentes de la secuencia, y eso es medible sin dispositivo"*, hay que leer:
**se midió y no crece.** En `asym_s`, rho(ganancia, fracción de ausentes) = **−0.056** con p = 7.8e-01
sobre 27 secuencias, o sea nada, y con el signo al revés del predicho (+0.3 a +0.6 estimado).

En `asym_b` el mismo rho sale **+0.339** (p 9.0e-02, n 26), que es la correlación que me hizo escribir
la frase. Pero ese contraste es **post hoc por construcción** —la hipótesis salió de mirar esos
mismos números— y está declarado así en el §3 del pre-registro, fuera de la familia. La versión
pre-registrada del contraste es la de `asym_s`, y **no replica**.

Lectura: la ganancia de RN no viene de "hay más ausentes que acertar". Viene de otro sitio, y esta
tanda no dice de dónde. La entrada de la nota 44 en el README lleva el puntero.

## 5. La verificación visual

    analysis/peek.py raw/tlp-presence27/asym_s__CarChase1.json 47 5722 --out /tmp/carchase1_s.png

El §6 fijó la secuencia donde RN más le gana a R0 en `asym_s`: **`CarChase1`**, ganancia +0.518. No
coincide con la `KinBall3` de la nota 44, así que la segunda opción (`Boxing2`, +0.499) no hizo falta.

- **f47, presente, `conf` 0.439, `cos` +0.867, `s_nuevo` +2.430.**
- **f5722, ausente, `conf` 0.446, `cos` −0.346, `s_nuevo` −5.803.**

Abierta la imagen: en el f47 es un plano aéreo de autopista y la caja magenta está pegada al coche
plateado, encima de la verde. En el f5722 la realización ha cortado a un **primer plano de un camión**
—otro tramo de la persecución, el coche no está en plano— y la caja del seguidor **ocupa casi todo el
fotograma**, con el borde magenta a un par de píxeles de los cuatro lados.

Y el contraejemplo por cuarta vez, ahora con los dos valores casi iguales: **`conf` vale 0.439 en el
fotograma presente y 0.446 en el ausente**. El pico es literalmente **más alto** cuando el objetivo no
está. R0 no sólo no acierta: está mirando una señal que aquí va al revés. `cos` (+0.867 contra −0.346)
y la geometría sí separan.

## 6. Estimación contra realidad

| | estimado (§4 del pre-registro) | real |
| --- | --- | --- |
| W1 | "intermedio", +0.02 a +0.09 | **+0.120, "aguanta en el otro brazo"** |
| W2 (rho en `asym_s`) | +0.3 a +0.6 | **−0.056** |
| `acc_bal` de R0 en `asym_s` | 0.62 a 0.72 | **0.598** |
| secuencias fuera o sin `acc_bal` | 0 a 4 de 27 | **0** |

Las dos predicciones arriesgadas fallan, en direcciones opuestas: W1 sale mejor de lo esperado y W2
sale a cero. El razonamiento de W1 —"`asym_s` es un no-op frente a `asym_b`, nota 29"— era sobre
niveles de seguimiento, no sobre la calidad de la banda, y ahí `asym_s` sí es peor (0.598 contra
0.668). La estimación de `acc_bal` de R0 falla por debajo por lo mismo.

## 7. Qué no se midió

- **Nada independiente.** Ver el aviso 1. La pregunta "¿esto vale en secuencias que no he visto?"
  sigue sin poderse contestar con estos dos conjuntos, y el §1 explica por qué no es cuestión de
  correr más.
- **De dónde viene la ganancia**, ahora que el §4 descarta la proporción de ausentes.
- **`asym_t` ni `cv_nano` ni `cv_vit`**: no están en `raw/tlp-presence27/`.
- **Ningún barrido de umbrales**, ningún peso, la ventana de 30 sin barrer. Igual que en la nota 44.
- **El arranque**: el canal sigue sin existir en los primeros 30 fotogramas.
- **El coste en cómputo** de calcular el canal en línea, todavía sin medir.
- La verificación visual cubre **dos fotogramas de una secuencia** de TLP, la más favorable y elegida
  de antemano. Nada de UAV123, nada del brazo `asym_b` en esta tanda (la de la nota 44 sí).

## 8. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

Las constantes **transfieren**. Cuatro z y cuatro umbrales ajustados en UAV123 con un seguidor, y
aplicados sin tocar a otro seguidor sobre otro conjunto, siguen comprando +0.120 de exactitud
balanceada decidiendo más. Eso es más de lo que pedía el diseño original y es la propiedad que hace
desplegable una regla: no hace falta recalibrar por brazo.

Que el efecto **crezca** donde la banda de `conf` es peor (`asym_s`, R0 0.598) encaja con la lectura de
la nota 43: `conf` no lleva la información de presencia, así que un brazo con peor pico se degrada por
un canal que la puerta nueva no usa. Marcado como interpretación, y con el aviso 2 delante.

Lo que hay que decir en voz alta es el §4. Propuse un mecanismo, era comprobable, lo comprobé y **no
era**. La correlación que lo sugería (+0.339 en `asym_b`) es exactamente del tamaño y la p que produce
el ruido cuando uno mira 26 puntos después de haber elegido el eje. Es el mismo error contra el que
todo el barrido está diseñado, cometido en prosa en vez de en código, y sólo se pilló porque la
predicción estaba escrita.

Sobre el arco: hay un veredicto positivo, y sigue sin haber una réplica independiente. Las dos cosas
son verdad a la vez, y la segunda no se arregla con estos datos.

## 9. Qué responde

**RQ:** ¿la puerta de la nota 44 aguanta con las constantes congeladas en otro brazo? — **Sí. Sobre
`asym_s` en las 27 de TLP, con los cuatro z y las dos bandas calibrados en `asym_b`/UAV123 y sin
reajustar nada, `acc_bal` sube de 0.598 a 0.766 por columna y el contraste pareado da mediana +0.120
ganando en 19 de 27, p Holm 2.2e-02, con la cobertura subiendo +0.031 — las cuatro condiciones del
listón, y el primer veredicto positivo del arco. Pero no es evidencia independiente: son las mismas
27 secuencias y los mismos pesos, y parte del +0.120 es que la banda de `conf` decide peor en este
brazo (0.668 a 0.598), no que la puerta decida mejor. La n del contraste no puede crecer: sólo 27 de
las 48 secuencias de TLP tienen fotogramas ausentes, y en UAV123 las 33 son todas. El mecanismo que
propuse en el §7 de la nota 44 —la ganancia crece con la proporción de ausentes— se midió y **no es**:
rho −0.056 (p 7.8e-01) en la versión pre-registrada, contra el +0.339 post hoc que lo sugería.
Verificación visual en `CarChase1` f47 contra f5722, donde `conf` vale 0.439 con el objetivo presente
y 0.446 con el objetivo fuera de plano y la caja llenando el fotograma.**
