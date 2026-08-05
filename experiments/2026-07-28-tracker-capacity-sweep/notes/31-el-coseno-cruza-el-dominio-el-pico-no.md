# El coseno cruza el dominio, el pico no

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T05:15Z -> 2026-08-05T07:55Z
**Coste:** 54 corridas, **2.96 h de dispositivo**
**Datos:** `raw/tlp-presence27/`; control UAV123 sin re-correr, `raw/lt-presence33/` y `raw/asym-lt/`
**Código:** pre-registro `a2170fc`, `analysis/peek.py` en `3c69c7e`

## 1. Por qué existe la tanda

La nota 30 midió los dos sustitutos de presencia (`conf`, el pico del mapa de respuesta; `conf_cos`,
el coseno contra la plantilla del fotograma 0) sobre las 33 secuencias de UAV123 que tienen algún
fotograma ausente. Salieron dos conclusiones que la propia nota marcó como no generalizables: que la
conjunción `min(z, z)` gana a cada canal por separado, y que el pico depende fuertemente de la
ventana de búsqueda (`asym_b` 0.711 contra `asym_s` 0.456 de AUC de presencia).

Las 90 secuencias restantes de UAV123 tienen **cero** fotogramas ausentes, así que no admiten AUC de
presencia: UAV123 ya no tiene datos reservados para esta pregunta. TLP (Track Long and Prosper, 50
secuencias largas con bandera `lost`) es el conjunto fuera de dominio disponible y ya estaba cableado
en el aparejo como `Tlp(Dataset)`.

La pregunta, pre-registrada en [`PREREG-presence-out-of-domain.md`](PREREG-presence-out-of-domain.md)
y sellada antes de tocar el dispositivo: **¿cuál de las dos lecturas de la nota 30 sobrevive a un
conjunto que no se usó para construir nada?**

## 2. Qué corrió

Dos brazos, `asym_b` (ventanas 192/384) y `asym_s` (128/256). Son **la misma red** — 237 claves
idénticas, mismas formas — así que su diferencia aísla la geometría de la ventana y nada más.
`asym_t` y los `cv_*` quedaron fuera por las razones del §2 del pre-registro.

    T="Aquarium1 Badminton1 Bike Billiards1 Billiards2 Boxing1 Boxing2 BreakfastClub CarChase1 \
       CarChase2 CarChase3 DriftCar1 DriftCar2 Drone2 Elephants IceSkating ISS Jet1 Jet2 Jet3 \
       Jet5 KinBall1 KinBall2 KinBall3 MotorcycleChase PolarBear2 Sam"
    ./jetson.py stage --max-frames 6000 $T
    ./jetson.py run --id tlp-presence27 --arms asym_b asym_s --seqs $T
    ./jetson.py fetch tlp-presence27

156 746 fotogramas por brazo, 313 492 en total, `lost 0` en las 54 corridas.

## 3. Dos desviaciones del pre-registro, ambas antes de correr

**`Violinist` fuera, n = 27 y no 28.** Su `groundtruth_rect.txt` salta el fotograma 34 (la línea 33
dice fotograma 33, la 34 dice fotograma 35) con 6838 líneas y 6838 imágenes, de modo que a partir de
ahí el índice de línea y el de imagen no coinciden. `analysis/data.py:83` lo rechaza con un `assert`,
y hace bien: la alineación es genuinamente ambigua — no se sabe si falta la imagen 34 o si todo lo
posterior está desplazado. Un barrido sobre las 28 confirmó que es la única afectada. **No se parcheó
`data.py`**: tolerar huecos de índice para salvar una secuencia es editar código compartido en
silencio para que un caso pase.

**Los umbrales en cuentas absolutas no se reescalaron.** El pre-registro fijó `>= 19` y `>= 20` sobre
n = 28. Con n = 27 se mantienen los mismos números absolutos, lo que los hace **más estrictos**, no
menos. Esto importa para leer O1 (§4).

El identificador de la tanda es por tanto `tlp-presence27`, no `tlp-presence28`.

## 4. O1 — la conjunción sí generaliza, pero el veredicto pre-registrado dice "intermedio"

    analysis/presence_ood.py raw/tlp-presence27 --uav raw/lt-presence33 raw/asym-lt

| id | contraste | métrica | n | mediana pareada | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| O1 | `asym_b` min(z,z) − conf | `gain_conf` | 27 | **+0.104** | 18/27 | 1.1e-03 | **3.4e-03** | intermedio |

La regla pre-registrada pedía las tres cosas a la vez: mediana `>= 0.03`, **gana `>= 19`** y
`q < 0.05`. Se cumplen la primera y la tercera con holgura; la segunda falla **por una secuencia**.

**Esto es un fallo de proceso y se anota, no se resuelve a posteriori.** El umbral de 19 no se baja a
18 porque el resultado haya salido cerca. Dos cosas que sí se pueden decir sin tocarlo:

- La caída de n = 28 a n = 27 **no es la causa**. El umbral era 19 en ambos casos y las victorias son
  18 de las secuencias corridas; `Violinist` habría tenido que ganar para llegar a 19, y eso no se
  sabe.
- La cuenta de victorias y el tamaño del efecto discrepan porque son estadísticos distintos: 18/27 es
  débil como signo, +0.104 de mediana pareada es grande. Una regla que exige las dos cosas es una
  regla conservadora, y aquí está funcionando como tal.

**Segundo fallo de proceso, de la misma familia.** La tabla de resultados del pre-registro dice que
el umbral de la mediana es `>= +0.05`; `analysis/presence_ood.py` dice `m >= 0.03`. Da igual aquí
(+0.104 pasa los dos) pero es la tercera vez en el barrido que la prosa y el código discrepan, y las
dos anteriores están en las notas 29 y 30. La lección ya no es "revisar mejor": el umbral debería
vivir en un solo sitio y el pre-registro citarlo, no reescribirlo.

Interpretación, marcada como interpretación: la conjunción probablemente generaliza y el veredicto
formal es el que es. La forma limpia de cerrarlo sería una réplica pre-registrada sobre las
secuencias TLP no usadas aquí, no una relectura de esta tabla.

## 5. O3 — el efecto de la ventana sobre el pico NO replica

| id | contraste | métrica | n | mediana pareada | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| O3 | `asym_s` − `asym_b` | `presence_auc` | 27 | −0.029 | 12/27 | 5.6e-01 | 6.5e-01 | **NO replica** |
| O3 | `asym_s` − `asym_b` | `cos_auc` | 27 | +0.011 | 16/27 | 3.2e-01 | 6.5e-01 | **estable** |

Sobre UAV123 la ventana pequeña hundía el pico: 0.456 contra 0.711, una brecha de −0.255. Sobre TLP
la brecha es −0.029 y no separa de cero. **El hallazgo de la nota 30 sobre la ventana era de UAV123,
no del método.** La estabilidad del coseno, en cambio, sí cruza: +0.011 aquí, y era −0.005 allí.

Este es el resultado con más contenido de la tanda, y es negativo respecto de lo que se esperaba.

## 6. Niveles, y el techo del coseno (O2)

Medianas por secuencia, nunca agrupadas sobre fotogramas.

| conjunto | brazo | n | huecos | `presence_auc` | `cos_auc` | min(z,z) |
| --- | --- | --- | --- | --- | --- | --- |
| TLP | `asym_b` | 27 | 279 | 0.663 | **0.781** | 0.791 |
| TLP | `asym_s` | 27 | 279 | 0.640 | **0.844** | 0.762 |
| UAV123 (control) | `asym_b` | 33 | 70 | 0.711 | 0.714 | 0.816 |
| UAV123 (control) | `asym_s` | 33 | 70 | 0.456 | 0.727 | 0.690 |

Sobre UAV123 los dos sustitutos empataban (0.711 contra 0.714). Sobre TLP el coseno se despega del
pico en los dos brazos. O2 pedía comprobar si el coseno se queda en la banda [0.65, 0.79] fuera de
dominio: `asym_b` cae dentro (0.781) y **`asym_s` la supera** (0.844). O2 no lleva p — compara
poblaciones de secuencias distintas — y se reporta como descriptivo.

Cómo no sobreleer esta tabla: las filas de TLP y las de UAV123 **no son el mismo conjunto de
secuencias ni el mismo número de huecos** (279 contra 70 de mediana), así que la comparación entre
conjuntos es de nivel, no un contraste. Los únicos contrastes de la tanda son los tres de la familia
Holm (O1 y las dos celdas de O3); O2 y O4 quedaron fuera de la familia por construcción, no por
conveniencia.

## 7. O4 — la puerta desplegada no transfiere

Aplicando la puerta calibrada sobre UAV123 (`tau_lo` 0.3920, `tau_hi` 0.7293, `k` 3) tal cual a TLP:

| brazo | n | < `tau_lo` | UNSURE | > `tau_hi` |
| --- | --- | --- | --- | --- |
| `asym_b` | 27 | 0.114 | **0.703** | 0.143 |
| `asym_s` | 27 | 0.111 | **0.708** | 0.107 |

Siete de cada diez fotogramas caen en la banda de indecisión. La puerta está calibrada para UAV123 y
fuera de ese dominio no decide. Descriptivo, sin umbral pre-registrado: no hay veredicto, hay
constancia de que **cualquier despliegue sobre material distinto necesita recalibrar, no heredar**.

## 8. Verificación visual

Cuatro rejillas, `ISS` y `Elephants` por los dos brazos, generadas con `analysis/peek.py` y **abiertas
con la herramienta de lectura**, no inferidas del log. GT en verde, caja del brazo en magenta,
`conf` y `cos` en el pie de cada celda.

    analysis/peek.py raw/tlp-presence27/asym_b__ISS.json 450 460 690 700 --out /tmp/iss_asym_b.png
    analysis/peek.py raw/tlp-presence27/asym_b__Elephants.json 748 760 858 870 --out /tmp/ele_asym_b.png

Lo que muestran, y es lo que sostiene el §5:

- **`ISS`, f690, objetivo ausente y el brazo derivado a una bolsa del fondo.** `asym_b` marca
  `conf` 0.318 y `cos` −0.307; `asym_s`, sobre una caja prácticamente igual, marca `conf` **0.771** y
  `cos` −0.266. El pico se invierte entre brazos sobre los mismos píxeles; el coseno no.
- **`ISS`, f450, objetivo presente y bien encajado.** `asym_b` `conf` 0.721, `asym_s` `conf` 0.348.
  Otra vez escalas distintas, y otra vez `cos` idéntico (+0.050 en los dos).
- **`Elephants`** es el régimen contrario y ahí el pico sí funciona: el rinoceronte sale de cuadro y
  `conf` cae 0.673 -> 0.250 en `asym_b`. Las dos secuencias juntas dicen que el pico acierta cuando
  la ausencia es salida de cuadro y se rompe cuando es oclusión o ambigüedad del anotador.
- **`ISS` f460 tiene la cara del astronauta perfectamente visible y GT dice AUSENTE.** La bandera
  `lost` de TLP **no significa "fuera de cámara"**. Esto es una limitación de comparabilidad con
  UAV123 que no estaba en el pre-registro y que se descubrió mirando (§10).

## 9. Estimación contra realidad

| | estimado | real |
| --- | --- | --- |
| secuencias | 28 | 27 |
| corridas | 56 | 54 |
| horas de dispositivo | ~2.9 h | 2.96 h |
| fin previsto | ~09:15 Madrid | ~07:47 Madrid |

El tiempo de dispositivo acertó dentro del 2%. El reloj de pared se adelantó ~1.5 h porque la
estimación usó 23.6 fps, la cifra que imprimía el arranque de la primera secuencia, y el ritmo
sostenido fue de 28-34 fps. Estimar con el primer minuto de una corrida larga la subestima.

## 10. Qué no se midió

- **La semántica de `lost` en TLP.** Se tomó como ausencia sin comprobar contra la documentación del
  conjunto qué marca exactamente. El §8 muestra que al menos a veces marca algo que sigue visible.
  Todo lo que se llama "ausente" aquí es "TLP puso 1 en la última columna".
- **Las 6000 primeras.** Las secuencias se recortaron a 6000 fotogramas para no gastar ~30 GB de
  disco. Ninguna baja del mínimo de 10 ausentes pre-registrado, pero la más pobre es `Aquarium1` con
  **12**: su AUC de presencia se apoya en 12 positivos y es la fila más ruidosa de la tabla. La cola
  de las secuencias largas (hasta 28 k fotogramas) no se ha visto.
- **`asym_t` y los `cv_*`.** Excluidos en el pre-registro; nada aquí dice nada sobre ellos.
- **Cualquier cosa sobre IoU o seguimiento.** Esta tanda mide sustitutos de presencia y nada más.
- **Réplica del veredicto de O1.** Ver §4.

## 11. Interpretación (marcada como interpretación)

Lo medido es lo de arriba. Lo que yo leo, que no es medida:

El coseno contra la plantilla inicial es el sustituto de presencia que se comporta igual en dos
conjuntos distintos y bajo dos geometrías de ventana distintas; el pico del mapa de respuesta vive en
una escala que cambia con la ventana y con el conjunto, y su ventaja aparente en la nota 30 era una
propiedad de UAV123. Si hay que elegir **un** sustituto para desplegar, la evidencia apunta al
coseno, no al pico, y la conjunción `min(z, z)` hereda del pico exactamente la fragilidad que el
coseno no tiene.

Nada de esto autoriza a cambiar la puerta desplegada: el §7 dice que la puerta actual no transfiere,
no que otra sí lo haría.

## 12. Qué responde

**RQ:** de las dos lecturas de la nota 30, ¿cuál sobrevive fuera de dominio? — **La conjunción
sobrevive en magnitud (+0.104 de mediana pareada, p Holm 3.4e-03) pero no alcanza el veredicto
pre-registrado por una secuencia; el efecto de la ventana sobre el pico NO replica (−0.255 sobre
UAV123 contra −0.029 aquí, ns), y la estabilidad del coseno sí. La puerta calibrada sobre UAV123 deja
el 70% de los fotogramas de TLP sin decidir.**
