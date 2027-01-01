# Pre-registro: la familia barata, ¿cuánto se parece a sí misma?

Parte de [`../README.md`](../README.md). **Sellado: 2026-08-04T17:40Z** (hora local de Madrid).
**Estado: PRE-REGISTRADO, sin correr.**

## 1. Por qué existe

La campaña acaba de recomendar un brazo — `asym_b`, 29.8 ms, el único del catálogo que **sale** del
régimen pausado a 30 fps — y esa recomendación descansa sobre **un solo modelo**. La nota 27 lo dijo
en su última línea (*"hay una familia entera sin explorar donde la campaña supuso que no la había"*)
y la 28 exploró hacia arriba, no hacia abajo: metió DAM4SAM y SAMURAI, que cuestan 190-407 ms. Por
debajo de los 100 ms sigue habiendo exactamente **dos puntos**, `asym_b` y `asym_lt`, y el segundo
es el primero con una máquina de reenganche encima. Arquitecturas distintas en esa banda: cero.

Eso deja sin responder la pregunta que la recomendación necesita: **cuando se dice "un tracker
barato de ~30 ms", ¿se está describiendo una familia o se está describiendo AsymTrack-B?** Si el
0.687 sin pausar de `asym_b` sobre los 30 clips es lo que da la banda, la elección de modelo dentro
de ella importa poco y la recomendación es robusta. Si es el techo de la banda y los demás caen a
0.4, la recomendación es sobre un modelo concreto y hay que decirlo así.

Y hay un segundo motivo, más concreto y ya cableado en el panel. La nota 28 §6 midió que la fracción
perdida de `asym_b` es **0.000 exacta**: emite caja en todos los fotogramas, incluidos aquellos en
los que el objetivo se fue, y su modo de fallo bajo pausa es **pérdida de identidad sin
redetección** (nota 27 §6: en `truck3` f360 las dos cajas están sobre otro vehículo, confiadas). Eso
obligó a montar una puerta de pérdida externa sobre un sustituto de presencia no entrenado
(`runners/carla_debug_ui.py`, commit `8f8eaad`). **¿Es esa carencia una propiedad de la familia o de
AsymTrack?** Los dos brazos de OpenCV que entran aquí sí devuelven `ok=False`. Si lo hacen bien,
existe un brazo barato que trae de fábrica la señal que hubo que fabricar.

**RQ.** Por debajo de 33 ms — la banda que a 30 fps responde todos los fotogramas — ¿cuánto varía la
calidad y el modo de fallo entre modelos, y cuánto de lo medido en `asym_b` es de la banda?

**Qué NO pregunta esta tanda.** No busca un brazo mejor que `asym_b` para desplegar; busca la
dispersión de la banda. Un brazo que gane es un resultado, pero el diseño no está potenciado para
detectar una ganancia pequeña, sino para acotar la dispersión.

## 2. Los brazos, y por qué estos

Todos verificados en el dispositivo el 2026-08-04, antes de sellar, sobre un clip sintético (cuadrado
blanco de 60x60 desplazándose 4 px/fotograma sobre gris plano, 640x480). Los ms son de ahí, **no**
de UAV123, y por tanto son estimaciones de coste, no medidas del protocolo:

| brazo | qué es | tamaño | plantilla/búsqueda | ms p50 sintético | dónde corre |
| --- | --- | ---: | --- | ---: | --- |
| `asym_b` | AsymTrack-B (control, ya en disco) | 3.938M | 192/384 | 30.0 | GPU, bf16 |
| `asym_s` | AsymTrack-S | 3.938M | 128/256 | 28.8 | GPU, bf16 |
| `asym_t` | AsymTrack-T | 3.628M | 128/256 | 25.9 | GPU, bf16 |
| `cv_nano` | NanoTrackV2 (ONNX, cv2 4.11.0) | 1.06 + 0.73 MB | 127/255 | 10.5 | **CPU** |
| `cv_vit` | vittrack de opencv_zoo (ONNX) | 0.71 MB | 128/256 | 10.9 | **CPU** |

Los tamaños de AsymTrack son **suma de `numel()` sobre el `net` del checkpoint**, medida el
2026-08-04, no el número del artículo (que da 3.36M para `base`; la diferencia es qué cuenta cada
uno como parámetro, y lo que importa aquí es que las tres se midieron igual). Los de cv2 son tamaño
de fichero ONNX, que es lo verificable sin cargarlos; su geometría es la de su configuración
publicada y **no** está medida en este dispositivo.

- **`asym_t` / `asym_s`.** Las otras dos capacidades publicadas. Mismo repositorio, mismo venv, misma
  release de pesos: el fichero `base` que bajó con ellas es idéntico byte a byte al que ya estaba en
  el dispositivo (md5 `9896a635...`), así que la procedencia de los tres es una sola carpeta de
  Drive.

  **Y no son lo que parecían.** Comparando los tres `state_dict` antes de sellar: `small` y `base`
  tienen **las 237 mismas claves con las mismas formas exactas**, y solo 8 de esos 237 tensores
  coinciden byte a byte. Es decir, **`asym_s` y `asym_b` son la misma red**, entrenada aparte, y lo
  único que las separa es la geometría de ventana (128/256 contra 192/384). `tiny` sí es una red
  menor: 62 claves menos que `small`, y ninguna clave compartida cambia de forma.

  Eso deshace la confusión que este pre-registro iba a declarar como inevitable y deja una
  factorización 2x1 que la campaña no había podido hacer:

  | contraste | qué varía | qué se mantiene fijo |
  | --- | --- | --- |
  | `asym_s` − `asym_b` | ventana 128/256 contra 192/384 | arquitectura, forma por forma |
  | `asym_t` − `asym_s` | profundidad (−62 tensores, −0.310M) | ventana 128/256 |

  Con `asym_b` de por medio los dos contrastes están anclados al control. Sigue habiendo una
  confusión residual y hay que decirla: **cada variante trae su propio entrenamiento**, así que un
  delta es "esta red publicada con esta ventana" contra "esta otra", nunca una ablación limpia de un
  solo factor. Separarlo exigiría entrenar, y esta campaña no entrena.
- **`cv_nano` / `cv_vit`.** Arquitecturas ajenas, coste un tercio, y la propiedad que las hace
  interesantes: **corren en CPU**. El wheel de cv2 de este dispositivo no trae backend CUDA
  (`cv2.cuda.getCudaEnabledDeviceCount()` = 0), así que el DNN va por CPU y **la GPU queda libre
  mientras siguen**. En un sistema cuyo cuello es un VLM en la misma GPU, eso no es una nota al pie.
  Es también un eje de recursos distinto del de todos los demás brazos y ninguna comparación puede
  omitirlo.
- **`cv_dasiamrpn`** queda fuera: sus tres ONNX no están descargados y el brazo no añade una
  arquitectura que las otras dos no cubran. **`cv_goturn`, `cv_mil`, `cv_csrt`** fuera: pre-2017 o
  ausentes de este build de cv2.
- **Ni HiT ni MixFormerV2 ni SMAT.** Son los candidatos que la nota 05 dejó anotados para la banda
  de 40-90 ms, y su riesgo de instalación (linaje PyTracking sobre aarch64) es el que la nota 05
  declaró mayor. Esta tanda no los toca **a propósito**: primero se mide la dispersión de la banda
  con lo que se instala en una hora, y solo si sale grande vale la pena pagar ese riesgo. Si sale
  pequeña, la conclusión ya está y esos tres se ahorran.

### Código que ya está commiteado — el ejecutor NO lo edita

`device/trackers.py`, en esta misma rama:

- `CvArm` sabía construir solo los trackers de cv2 sin parámetros. Los `cv_*` con pesos
  (`cv_nano`, `cv_vit`, `cv_dasiamrpn`) llevaban registrados desde el principio y **nunca fueron
  construibles**: `TrackerNano.create()` sin `Params` no encuentra los ONNX. Ahora hay una tabla
  `CV2_ONNX` y la falta de un fichero sale como `SystemExit` nombrando el fichero.
- `asym_t` y `asym_s` registrados, con su `venv_python` y su `ckpt`.
- Los `cv_*` van fijados a `.venv-dam4sam` (cv2 **4.11.0**) y no al intérprete por defecto.
  `.venv-asym` tiene una preversión 5.0.0 que es **más rápida** en esta placa (7.3 contra 10.5 ms de
  p50 en `cv_nano`) y que avisa `Targets are not supported by the new graph engine for now`
  mientras lo hace. Un intérprete por familia o el coste no es del brazo. El delta de 5.0.0 es una
  perilla que esta campaña no gira; queda anotado por si alguien lo necesita.
- Comprobación: `../.venv-dam4sam/bin/python trackers.py --self-check` imprime `cv arms ok`. Cubre
  las dos ramas — con pesos sigue la deriva sintética, sin pesos el error nombra el ONNX que falta.

Pesos, ya en el dispositivo (no se vuelven a bajar):

```
~/tracker-sweep/weights/cv2/{nanotrack_backbone_sim.onnx,nanotrack_head_sim.onnx,vit.onnx}
~/tracker-sweep/ext/AsymTrack/output/checkpoints/AsymTrack/{tiny,small}/AsymTrack_ep0500.pth.tar
```

## 3. Cómo va a correr

```
S="bike1 bike2 bird1_1 bird1_3 boat3 boat6 building5 car12 car1_3 car16_1 car8_2 car9 \
   group1_2 group2_3 person18 person19_3 person20 person21 person4_1 truck2 truck3 \
   uav1_2 uav2 uav3 uav5 uav7 wakeboard1 wakeboard5 wakeboard7 wakeboard8"

A="asym_t asym_s cv_nano cv_vit"

./jetson.py run --id cheap-pilot   --arms $A --seqs bike1
./jetson.py run --id cheap-unpaced --arms $A --seqs $S
./jetson.py run --id cheap-30      --arms $A --seqs $S --fps 30
./jetson.py run --id cheap-120     --arms $A --seqs $S --fps 120
```

15 W modo 0 + `jetson_clocks`, `schedutil`, L4T R36.5.0, semilla 0, un proceso por (brazo, clip),
orden barajado por el driver. **Las cuatro tandas en serie**, por la misma razón que en la nota 28:
dos drivers a la vez se disputan la placa y corrompen la latencia sobre la que descansa el
protocolo. Aquí eso importa **más** que en tandas anteriores, porque dos de los cuatro brazos van en
CPU y compiten con el propio driver por los mismos seis núcleos.

**El piloto va primero y es un resultado si falla.** Ninguno de los cuatro brazos ha visto nunca un
clip real, ni `--fps`, ni el driver. Un clip con los cuatro sin pausar; si alguno peta, o su ms p50
sobre un clip real se desvía más de un 50% del sintético de §2, la tanda se para y el piloto es lo
que se documenta.

**Controles, ya en disco, no se recorren:** `asym_b` sin pausar en `raw/asym-repro` +
`raw/full-sweep-30` (n=30 sobre `$S`), pausado en `raw/paced-family-30` y `raw/paced-family-120`;
`sam2_c512` en `raw/full-sweep-30` y `raw/paced-sweep-30`. La nota 26 §5 midió la reproducibilidad
entre sesiones (rho 0.995/0.999, `|d|` mediana 0.002), así que reutilizar está validado por una
medida y no por comodidad.

## 4. Los conjuntos, y los sesgos que traen

- **n=30 en todos los contrastes.** Ninguno de estos brazos declara `image_size`, así que la puerta
  `upscales` no aplica y los cinco clips de 720x480 (`uav1_2`, `uav2`, `uav3`, `uav5`, `uav7`)
  entran. Cumple n>=25 con margen en toda celda que decide algo.
- **Ese conjunto es duro para AsymTrack.** Cuatro de los cinco peores clips de `asym_b` son `uav*`
  (nota 27 §3), y ahí siguen. La línea base contra la que se compara está medida sobre el mismo
  conjunto, así que el sesgo es común a todos los brazos y no favorece a ninguno.
- **La línea base es 0.687, no 0.775.** El 0.775 que circula es la mediana de `asym_b` sobre los
  **123** clips de la base pareada de la nota 14. Sobre estos 30 la mediana es **0.687** y la media
  0.599 (recomputado antes de sellar). Todo umbral de §5 está escrito contra 0.687. Confundir los
  dos números es exactamente el espejismo de poblaciones distintas que estropeó la estimación de la
  nota 27 y la primera versión de D3 en la 28.
- **Precisión y dispositivo mezclados a propósito.** Los AsymTrack van en GPU bf16, los cv2 en CPU
  fp32. No se pueden separar sin portar uno de los dos, y portarlos es la tanda que esta no es. Un
  delta `cv_* − asym_*` es arquitectura, precisión y dispositivo a la vez, y se reporta así.

## 5. Hipótesis y umbrales

Familia Holm pre-registrada: **H1, ocho contrastes** (4 brazos x {sin pausar, pausado 30 ZOH}).
Wilcoxon pareado por clip contra `asym_b`, n=30. H2, H3 y H4 llevan familia propia o son
descriptivas, y se etiquetan como secundarias.

- **H1 (la principal): la banda es estrecha.** `X − asym_b` para X en los cuatro brazos, sin pausar
  y pausado a 30 fps bajo ZOH. La banda **se declara estrecha** si `|d mediana| <= 0.05` en las ocho
  celdas. **Se declara falsada** si alguna celda pasa de 0.10 en valor absoluto con `>= 20/30` en el
  mismo sentido y Holm < 0.05. Entre 0.05 y 0.10 la banda es **intermedia** y se dice así, sin
  redondear a ninguno de los dos lados.
  - Predicción, y es una predicción arriesgada: los dos AsymTrack **dentro de 0.05** —lo que por la
    factorización de §2 es predecir dos cosas a la vez, que la ventana (`asym_s`) y la profundidad
    (`asym_t`) valen ambas menos de 0.05 en esta banda— y los dos cv2 **fuera de 0.10 por debajo**
    (son SiamRPN de 2021
    y un ViT diminuto de 2023, contra un modelo de 2025 entrenado con datos que aquellos no vieron).
    Si esa predicción sale, la respuesta a la RQ es *"la banda no es una familia: la arquitectura
    manda dentro de ella"* y la recomendación de `asym_b` se sostiene por ser AsymTrack, no por ser
    barata.
- **H2 (secundaria, la que usa el despliegue): por debajo de 33 ms, pausar deja de ser una
  variable.** Para cada brazo, `mIoU pausada a 30 fps ZOH − mIoU sin pausar`, mismo conjunto, misma
  estadística. Se declara que el protocolo es un no-op en esta banda si `|d| <= 0.05` en los cuatro.
  Anclaje medido, no supuesto: `asym_b` vale **0.673 pausado contra 0.687 sin pausar**, o sea
  −0.014. Familia Holm propia de 4.
- **H3 (descriptiva): la banda ciega de la curva.** El ajuste de la nota 28 a 120 fps
  (`mIoU = +0.101·log(tasa) + 0.433`, R²=0.998) se trazó con tasas de 0.023 a 0.046. A **120 fps**
  estos cuatro brazos caen en tasas estimadas de **0.29 a 0.79**, que es la banda donde la curva
  nunca ha tenido un punto. Se predice cada uno fuera de muestra y se dice si cae dentro de ±0.05.
  Sin contraste propio: es extrapolación de un orden de magnitud en tasa y se reporta como lo que
  es. **Lo que sería noticia**: que la curva logarítmica sature — que los cuatro queden por debajo
  de lo predicho — porque eso diría que responder más deprisa deja de comprar calidad antes de
  llegar a responder siempre.
- **H4 (descriptiva, y la que el panel necesita): ¿tienen canal de pérdida?** Fracción de fotogramas
  con `box=None` por brazo y por clip, sin pausar y a 30 fps. `asym_b` vale **0.000 exacta**. Los dos
  cv2 devuelven `ok=False` y por tanto **pueden** valer más que cero. Un canal de pérdida solo sirve
  si acierta, así que se reporta además, sobre los clips con hueco de GT: cuántos de esos huecos
  cubre el `None` (recuperación) y qué fracción de los `None` cae sobre fotogramas donde el objetivo
  **sí** estaba (falsa alarma). Sin umbral: es la primera medida de esto en la campaña y poner un
  corte ahora sería inventarlo.
- **H0 (control):** el piloto de §3.

**Qué invalida la tanda entera.** Que el piloto muestre que un brazo devuelve la misma caja en todos
los fotogramas de un clip: eso no es un 0, es un brazo que no está siguiendo nada, y la celda es
INVÁLIDA. La aserción va en el analizador, no en la lectura a ojo.

## 6. Estimaciones (son estimaciones)

| tanda | corridas | coste estimado |
| --- | ---: | ---: |
| `cheap-pilot` (4 brazos x 1 clip) | 4 | ~0.01 h |
| `cheap-unpaced` (2 arms a ~27 ms + 2 a ~11 ms, 27276 fotogramas) | 120 | ~0.57 h |
| `cheap-30` (4 brazos, el flujo manda) | 120 | ~1.00 h |
| `cheap-120` (4 brazos, el flujo manda) | 120 | ~0.25 h |
| **total** | **364** | **~1.83 h** |

Bajo pausa el coste es del flujo y no del brazo: 27276 fotogramas a 30 fps son 0.25 h **para
cualquier brazo**, y a 120 fps 0.06 h. Reloj de pared bastante mayor — unos 10-15 s de arranque por
corrida, menos que en tandas anteriores porque el init medido de estos brazos es 0.05 s (cv2) y
0.2-5.1 s (AsymTrack; los 5.1 son solo la primera carga del proceso). Estimación de punta a punta:
**~2.9 h**.

Números esperados, **estimados** y marcados como tales. Sin pausar se estiman desde la RQ (o sea,
son la hipótesis, no una predicción independiente); pausados, desde la curva de la nota 28 y la tasa
que predice el ms p50 sintético — **no** restando medianas de brazo, que es la trampa que ya falló
dos veces:

| brazo | tasa est. a 30 fps | tasa est. a 120 fps | mIoU sin pausar | mIoU pausada 30 | mIoU pausada 120 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `asym_t` | ~1.00 | ~0.32 | ~0.68 | ~0.67 | ~0.32 |
| `asym_s` | ~1.00 | ~0.29 | ~0.68 | ~0.67 | ~0.31 |
| `cv_nano` | ~1.00 | ~0.79 | ~0.50 | ~0.49 | ~0.41 |
| `cv_vit` | ~1.00 | ~0.76 | ~0.52 | ~0.51 | ~0.41 |

Las dos últimas columnas de los cv2 usan la curva de la 28, que se ajustó con SAM2 y se validó con
SAMURAI y DAM4SAM — nunca con un brazo que corre en CPU ni en esa banda de tasa. Que fallen es
justamente H3.

## 7. Verificación visual

**Obligatoria**, no condicionada al resultado, porque dos de los cuatro brazos entran por primera
vez en la campaña y un tracker roto que devuelve cajas plausibles no se distingue de uno sano en
ninguna tabla. Clips elegidos **antes** de mirar los resultados, y son los mismos que la nota 27 §6
para que la comparación sea continua con lo ya mirado:

- **`truck3`**, el clip donde `asym_b` se va a otro vehículo bajo pausa. Overlay a 120 fps con
  `analysis/render_foh.py`, fotogramas 300:420, los cuatro brazos.
- **`person20`**, el clip donde todo brazo sano debe estar sano. Sin pausar, cualquier tramo medio.

PNG abiertos con la herramienta Read antes de afirmar nada sobre lo que pasa en pantalla. Sin
imagen, no hay afirmación sobre píxeles.

Aserciones baratas en el propio analizador, no a ojo: caja idéntica en todos los fotogramas
procesados de un clip = celda INVÁLIDA; fracción de `None` igual a 1.0 en un clip donde el objetivo
nunca sale = brazo roto, no brazo prudente.

## 8. Reglas de veredicto para el ejecutor

Mecánicas, una por decisión que pueda encontrarse:

1. El piloto peta en un brazo → ese brazo sale de las tres tandas restantes, las otras siguen, y el
   fallo se documenta con su traza. No se arregla el brazo dentro de esta tanda.
2. El piloto peta en **dos o más** brazos → se para todo y el piloto es el resultado.
3. Una corrida cuelga más de 20 min → se mata, la celda queda INVÁLIDA con su motivo, la tanda sigue.
4. Falta un `results.json` → la celda es INVÁLIDA, nunca un 0.
5. Una tanda pausada aborta con `sequence too short to have any post-warmup frames` → es el límite
   del protocolo, ya visto en la nota 28 con `dam4sam_t960`; se anota la celda como ausente y no
   cuenta como fallo del brazo.
6. n efectivo por debajo de 25 en un contraste de H1 → ese contraste no se reporta como decidido;
   se da la mediana y se dice que está por debajo de la n pre-registrada.
7. El veredicto de H1 se aplica tal cual está escrito en §5. Un umbral que resulte ambiguo se anota
   como fallo de proceso y se para, no se dobla a posteriori.

## 9. Resultados (TBD)

| H1 `X − asym_b` | pausa | n | d mediana | gana | p | p Holm | veredicto |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `asym_t` | no | | | | | | |
| `asym_s` | no | | | | | | |
| `cv_nano` | no | | | | | | |
| `cv_vit` | no | | | | | | |
| `asym_t` | 30 ZOH | | | | | | |
| `asym_s` | 30 ZOH | | | | | | |
| `cv_nano` | 30 ZOH | | | | | | |
| `cv_vit` | 30 ZOH | | | | | | |

| H2 pausada 30 − sin pausar | n | d mediana | gana | p | p Holm | dentro de 0.05 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `asym_t` | | | | | | |
| `asym_s` | | | | | | |
| `cv_nano` | | | | | | |
| `cv_vit` | | | | | | |
| `asym_b` (control, en disco) | 30 | −0.014 | | | — | sí |

| H3 fuera de muestra, 120 fps | tasa | n | predicha | medida | error | dentro de ±0.05 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `asym_t` | | | | | | |
| `asym_s` | | | | | | |
| `cv_nano` | | | | | | |
| `cv_vit` | | | | | | |

| H4 canal de pérdida | frac. `None` sin pausar | frac. `None` a 30 fps | huecos cubiertos | falsas alarmas |
| --- | ---: | ---: | ---: | ---: |
| `asym_t` | | | | |
| `asym_s` | | | | |
| `cv_nano` | | | | |
| `cv_vit` | | | | |
| `asym_b` (control) | 0.000 | 0.000 | 0 | — |

- **Coste real:** TBD contra ~1.83 h estimadas.
- **Estimación contra realidad:** TBD.
- **Verificación visual:** TBD.
- **Qué se rompió:** TBD.
