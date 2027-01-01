# La banda barata no es una familia, pero tampoco es AsymTrack

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-04T17:40Z -> 2026-08-04T22:10Z, hora local de Madrid.
**Coste:** 364 corridas, **1.82 h de dispositivo** — `sum(init_ms + frames * ms_p50)` sobre los JSON.
**Datos:** `raw/cheap-pilot/`, `raw/cheap-unpaced/`, `raw/cheap-30/`, `raw/cheap-120/`. Control ya en
disco y nunca re-corrido: `raw/asym-repro/`, `raw/paced-family-30/`, `raw/paced-family-120/`.
**Código:** pre-registro `9845137`, brazos `036d7be`, análisis `analysis/cheap_band.py`.

Ejecución del pre-registro sellado [`PREREG-cheap-family-span.md`](PREREG-cheap-family-span.md). Las
hipótesis, los umbrales y los clips de verificación visual estaban escritos antes de correr nada.

## 1. Por qué existe la tanda

La campaña recomienda `asym_b` porque es el único brazo del catálogo que **sale** del régimen pausado
a 30 fps, y esa recomendación descansaba sobre n=1 arquitecturas: por debajo de 100 ms el catálogo
tenía dos puntos y el segundo (`asym_lt`) es el primero con una máquina de reenganche encima. La
pregunta que la recomendación necesita: cuando se dice *"un tracker barato de ~30 ms"*, ¿se describe
una familia o se describe AsymTrack-B?

Segundo motivo, ya cableado en el panel: la nota 28 §6 midió la fracción perdida de `asym_b` en
**0.000 exacta**, lo que obligó a montar una puerta de pérdida externa sobre un sustituto de
presencia no entrenado. Los dos brazos de OpenCV que entran aquí sí devuelven `ok=False`. ¿Es esa
carencia una propiedad de la banda o de AsymTrack?

## 2. Corrección explícita al pre-registro, §5, H2

Donde el pre-registro dice *"anclaje medido, no supuesto: `asym_b` vale 0.673 pausado contra 0.687
sin pausar, o sea −0.014"*, hay que leer que **−0.014 es la diferencia de dos medianas, no el
estadístico que H2 define**. H2 define Wilcoxon pareado por clip, y la mediana de las diferencias
pareadas de `asym_b` vale **−0.044** (3/30 mejoran, p=5.6e−5). El umbral no es ambiguo — `|d| <= 0.05`
sobre el estadístico pareado, que es lo que se aplica abajo — así que la tanda continúa bajo la regla
7 de §8; lo que estaba mal es la etiqueta del anclaje, y `asym_b` cae dentro de 0.05 con cualquiera de
los dos números. `analysis/cheap_band.py --self-check` re-deriva los dos desde los directorios de
control y falla si alguno se mueve, para que ningún lector tenga que adivinar con cuál es comparable
una celda.

## 3. Lo que se corrió

    S="bike1 bike2 bird1_1 bird1_3 boat3 boat6 building5 car12 car1_3 car16_1 car8_2 car9 \
       group1_2 group2_3 person18 person19_3 person20 person21 person4_1 truck2 truck3 \
       uav1_2 uav2 uav3 uav5 uav7 wakeboard1 wakeboard5 wakeboard7 wakeboard8"
    A="asym_t asym_s cv_nano cv_vit"
    ./jetson.py run --id cheap-pilot   --arms $A --seqs bike1
    ./jetson.py run --id cheap-unpaced --arms $A --seqs $S
    ./jetson.py run --id cheap-30      --arms $A --seqs $S --fps 30
    ./jetson.py run --id cheap-120     --arms $A --seqs $S --fps 120

Todas las tablas de abajo salen de un solo comando:

    analysis/cheap_band.py raw/cheap-unpaced raw/cheap-30 raw/cheap-120 \
        raw/asym-repro raw/paced-family-30 raw/paced-family-120

**Una tanda invalidada y repetida.** El primer `cheap-pilot` y el primer `cheap-unpaced` corrieron con
el panel de CARLA vivo en la Jetson. El autor lo detectó y se tiraron los dos: el piloto contaminado
daba ~20% de más (`asym_t` 32.9 ms contra 27.9 limpio, `asym_s` 36.3 contra 30.3). Todo lo que se
reporta aquí es de la re-corrida con el dispositivo libre.

## 4. H0, control

Ningún brazo devolvió la misma caja en todos los fotogramas de ningún clip. Cero celdas INVÁLIDAS por
esa vía. La aserción vive en `frozen()` dentro del analizador, no en la lectura a ojo.

## 5. H1 — la banda no es estrecha, y tampoco es lo que se predijo

`X − asym_b`, Wilcoxon pareado por clip, n=30 en las ocho celdas, familia Holm de 8.

| brazo | pausa | n | d mediana | gana | p Holm | veredicto |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `asym_s` | sin | 30 | −0.009 | 12/30 | 1.9e−01 | estrecha |
| `asym_t` | sin | 30 | −0.018 | 8/30 | 7.3e−02 | estrecha |
| `cv_nano` | sin | 30 | −0.072 | 4/30 | 1.0e−03 | **intermedia** |
| `cv_vit` | sin | 30 | −0.225 | 1/30 | 1.5e−07 | **FALSADA** |
| `asym_s` | 30 ZOH | 30 | −0.009 | 9/30 | 4.2e−02 | estrecha |
| `asym_t` | 30 ZOH | 30 | −0.018 | 7/30 | 4.2e−02 | estrecha |
| `cv_nano` | 30 ZOH | 30 | −0.035 | 8/30 | 5.2e−03 | estrecha |
| `cv_vit` | 30 ZOH | 30 | −0.202 | 2/30 | 7.2e−07 | **FALSADA** |

Niveles sin pausar, medianas sobre los mismos 30 clips: `asym_b` 0.687, `asym_s` 0.662, `asym_t`
0.626, `cv_nano` 0.596, `cv_vit` 0.312. ms p50 medianos: 29.4 / 26.8 / 11.2 / 11.8.

**La predicción arriesgada sale a medias.** Acertó en los dos AsymTrack: ambos dentro de 0.05, lo que
por la factorización de §2 del pre-registro es acertar dos cosas a la vez — la ventana (`asym_s`) y la
profundidad (`asym_t`) valen cada una menos de 0.05 en esta banda. **Falló en `cv_nano`**, que se
predijo fuera de 0.10 por debajo y queda en −0.072 sin pausar y en −0.035 **dentro de 0.05** bajo
pausa a 30 fps, que es el punto de operación recomendado. Un ONNX de 1.8 MB de 2021 corriendo en CPU
a 11 ms se queda a 0.035 de un modelo de 2025 en GPU a 29.8 ms, en el régimen en el que la campaña
recomienda desplegar.

**Cómo no sobreleer esta tabla.** No es una banda con dos poblaciones: es un gradiente con un brazo
roto en el extremo. `cv_vit` no está midiendo *"arquitectura peor"*, está midiendo un fallo (§8). Y
`asym_b` no ganó por ser AsymTrack: ganó por ser el mejor de cuatro por márgenes de 0.009 a 0.072,
tres de ellos por debajo de lo que este diseño puede resolver como diferencia práctica.

## 6. H2 — pausar sigue sin ser una variable por debajo de 33 ms

Pausada 30 ZOH menos sin pausar, mismo conjunto, mismo estadístico. Familia Holm propia de 4.

| brazo | n | d mediana | gana | p Holm | tasa a 30 | veredicto |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `asym_s` | 30 | −0.037 | 4/30 | 2.8e−05 | 0.97 | no-op |
| `asym_t` | 30 | −0.040 | 3/30 | 1.8e−07 | 0.97 | no-op |
| `cv_nano` | 30 | −0.022 | 2/30 | 1.4e−07 | 1.00 | no-op |
| `cv_vit` | 30 | −0.006 | 4/30 | 4.6e−05 | 1.00 | no-op |
| `asym_b` (ancla) | 30 | −0.044 | 3/30 | — | 0.97 | no-op |

Los cuatro dentro de 0.05: **el protocolo de pausa es un no-op en esta banda**, y no por casualidad —
las tasas van de 0.97 a 1.00, o sea que estos brazos responden prácticamente todos los fotogramas a
30 fps. Léase el signo, no la magnitud: todos los deltas son negativos y todos con p Holm minúsculo,
así que el nulo aquí es **acotado**, no equivalencia. Pausar cuesta algo, medible, y ese algo cabe
dentro de 0.05.

## 7. H3 — la curva de la nota 28 aguanta un orden de magnitud fuera de muestra

`mIoU = +0.101·log(tasa) + 0.433`, ajustada con brazos SAM2 a tasas 0.023-0.046, predicha aquí a
tasas 0.24-0.80.

| brazo | tasa | predicho | medido | error | |
| --- | ---: | ---: | ---: | ---: | --- |
| `asym_s` | 0.25 | 0.293 | 0.292 | −0.001 | dentro de 0.05 |
| `asym_t` | 0.27 | 0.301 | 0.313 | +0.012 | dentro de 0.05 |
| `cv_nano` | 0.80 | 0.410 | 0.430 | +0.020 | dentro de 0.05 |
| `asym_b` | 0.24 | 0.291 | 0.311 | +0.021 | dentro de 0.05 |
| `cv_vit` | 0.70 | 0.398 | 0.298 | −0.100 | **fuera** |

Cuatro de cinco dentro de ±0.05 extrapolando un orden de magnitud en tasa. **Lo que el pre-registro
marcó como noticia — que la curva sature, o sea que los cuatro quedaran por debajo de lo predicho —
no pasó**: tres de los cuatro sanos quedan por encima. El único fuera es `cv_vit`, y su error tiene
la misma causa que su −0.225 en H1, no la curva.

Esto refuerza la nota 28: la curva pausada es ciega a la familia y ahora también a la banda de tasa y
al dispositivo de cómputo (dos de estos brazos corren en CPU). Sigue siendo un ajuste descriptivo sin
contraste propio.

## 8. H4 — el canal de pérdida existe, apunta, y falla dos de cada tres veces

Descriptiva, sin umbral pre-registrado. `None%` sobre fotogramas contestados; cobertura = fracción de
huecos de GT que el `None` cubre; falsa alarma = fracción de los `None` que cae donde el objetivo
**sí** estaba. Sobre los mismos 30 clips, 10 de ellos con hueco de GT.

| brazo | pausa | None% | cobertura hueco | falsa alarma |
| --- | ---: | ---: | ---: | ---: |
| `asym_s`, `asym_t`, `cv_nano`, `asym_b` | sin / 30 / 120 | 0.00% | 0.000 | — |
| `cv_vit` | sin | 9.27% | 0.701 | 0.683 |
| `cv_vit` | 30 | 9.27% | 0.701 | 0.683 |
| `cv_vit` | 120 | 11.07% | 0.728 | 0.716 |

**`cv_nano` devuelve `ok=False` en la API y nunca lo usa: 0.000 exacta, igual que `asym_b`.** La
esperanza de §1 del pre-registro — que exista un brazo barato que traiga de fábrica la señal que hubo
que fabricar — se cumple en **un solo brazo de cuatro**, y ese brazo es el que H1 falsó. Un canal que
cubre el 70% de los huecos pero en el que **el 68% de los avisos son falsos** no es una puerta de
pérdida utilizable: es ruido correlacionado con la dificultad. La puerta externa del panel sigue
siendo necesaria.

## 9. Verificación visual

Hecha, obligatoria por §7 del pre-registro y con los clips elegidos antes de mirar resultados. PNG
abiertos con la herramienta Read.

**`truck3`, 120 fps, FOH, fotograma 360, los cuatro brazos.** `cv_nano` es el único con la caja sobre
el objetivo (ZOH 0.61 / FOH 0.71). `asym_s` tiene la caja abajo a la izquierda sobre **otro vehículo**
(0.00/0.00), `asym_t` sobre suelo vacío a media altura (0.00/0.00) y `cv_vit` sobre suelo vacío arriba
a la izquierda (0.00/0.00). Los tres perdidos exhiben el mismo modo que la nota 27 §6 documentó en
`asym_b`: **pérdida de identidad sin redetección**, caja plausible en tamaño y forma, sobre lo que no
es.

**`person20`, sin pausar, fotograma 892/1783, los cuatro brazos.** `asym_s` IoU 0.76, `asym_t` 0.72,
`cv_nano` 0.74 — los tres con la caja ceñida al peatón. **`cv_vit` 0.06, con la caja predicha
ocupando el fotograma entero.** El clip donde todo brazo sano debe estar sano separa tres sanos de un
roto, que es exactamente para lo que se eligió.

## 10. Qué le pasa a `cv_vit`: explosión de escala

Medido a partir del hallazgo visual, no antes de él — o sea, **exploratorio y no pre-registrado**.
Escala máxima alcanzada por la caja de un brazo dentro de un clip, contra su caja del fotograma 0,
como `sqrt(w·h)` (sin pausar):

| brazo | n clips | máx. escala mediana | p90 | clips con >3x |
| --- | ---: | ---: | ---: | ---: |
| `cv_vit` | 28 | 5.02 | 57.53 | 17 |
| `asym_t` | 30 | 4.69 | 39.86 | 19 |
| `asym_s` | 30 | 3.13 | 25.04 | 17 |
| `asym_b` | 123 | 2.08 | 12.63 | 49 |
| `cv_nano` | 30 | 2.04 | 11.18 | 11 |

`cv_vit` crece hasta 57x su caja inicial en el decil malo. Es la dirección espejo del colapso de
escala que la nota 10 midió en SAM2 (`car9`, 647 px a 52): la ventana de búsqueda se dimensiona con la
propia caja del brazo, así que una caja que crece agranda la ventana, que mete más contexto, que
agranda la caja. `cv_vit` sale con n=28 y no 30 porque en dos clips emite menos de 10 cajas.

**Interpretación, marcada como tal.** Los −0.225 de H1 y los −0.100 de H3 son un fallo de control de
escala, no una afirmación sobre lo que un ViT diminuto puede seguir. Esta tanda **no** mide "ViT malo
en esta banda"; mide "esta implementación de vittrack en OpenCV se descontrola en escala sobre
UAV123". La misma patología ya tiene un acote implementado y probado en la campaña
(`AsymClampArm`, commit `6dbc735` en `fix/asym-box-clamp`, que acota el lado de la caja a
`[0.5x, 2x]` del designado), sin correr sobre `cv_vit`.

## 11. Estimación contra realidad

| tanda | corridas | coste estimado | coste real |
| --- | ---: | ---: | ---: |
| `cheap-pilot` | 4 | ~0.01 h | 0.07 h |
| `cheap-unpaced` | 120 | ~0.57 h | 0.72 h |
| `cheap-30` | 120 | ~1.00 h | 0.70 h |
| `cheap-120` | 120 | ~0.25 h | 0.33 h |
| **total** | **364** | **~1.83 h** | **1.82 h** |

El total clava la estimación (~1.83 h contra 1.82 h) con las partes desplazadas: `cheap-30` costó
menos de lo estimado y las otras tres, más. Reloj de pared por debajo de las ~2.9 h estimadas de punta
a punta.

Números esperados contra medidos, sin pausar: `asym_t` ~0.68 estimado contra 0.626, `asym_s` ~0.68
contra 0.662, `cv_nano` ~0.50 contra 0.596, `cv_vit` ~0.52 contra 0.312. Los dos AsymTrack se
sobreestimaron por poco; **`cv_nano` se subestimó en casi 0.10 y `cv_vit` se sobreestimó en 0.21**, o
sea que la intuición de §5 sobre los dos brazos de OpenCV estaba equivocada en las dos direcciones a
la vez. Las tasas estimadas a 120 fps (0.29-0.79) casi aciertan las medidas (0.24-0.80).

## 12. Qué no se midió

- **`cv_vit` con acote de escala.** El diagnóstico de §10 es una hipótesis con un mecanismo medido y
  un arreglo ya escrito; no se corrió porque no estaba pre-registrado y `cv_vit` es una celda sellada
  de H1. Es la tanda que sigue si a alguien le importa el brazo.
- **Cualquier brazo por debajo de 11 ms.** La banda sigue vacía por abajo.
- **Reenganche.** Ningún brazo de esta tanda lo tiene; los tres modos de fallo vistos en `truck3` son
  pérdidas sin recuperación y nadie midió cuánto duran.
- **120 fps en H1 y H2.** Los contrastes pre-registrados son sin pausar y a 30 fps; los 120 fps entran
  solo en H3 y H4.
- **Multi-semilla.** Una corrida por celda, como toda la campaña. La reproducibilidad entre sesiones
  se midió en la nota 26 §5 (rho 0.995/0.999) y por eso el control no se re-corrió.

## 13. Respuesta a la RQ

*Por debajo de 33 ms, ¿cuánto varía la calidad y cuánto de lo medido en `asym_b` es de la banda?*

La banda **no es una familia**: hay 0.375 de mIoU entre el mejor y el peor de cinco brazos que caben
todos en 33 ms (medianas sin pausar, 0.687 contra 0.312). Pero **tampoco es AsymTrack**: quitando el
brazo roto, los cuatro restantes caben en 0.091 sin pausar y 0.117 pausados a 30 fps **como diferencia
de medianas**, y el peor de ellos está a 0.072 / **0.035** de `asym_b` **en el estadístico pareado de
H1** — que son dos estadísticos distintos y hay que decir cuál se lee, que es la corrección de §2.
Dentro de ese margen hay dos arquitecturas y dos dispositivos de cómputo distintos.

La recomendación de `asym_b` se sostiene, y se sostiene más floja de lo que la campaña creía: en el
punto de operación recomendado su ventaja pareada sobre un ONNX de 1.8 MB corriendo en CPU es de
0.035, **dentro** de la banda que este propio pre-registro definió como estrecha.
