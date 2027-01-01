# Pre-registro: el techo del sustituto de presencia, ¿es del sustituto o del modelo?

Parte de [`../README.md`](../README.md). **Sellado: 2026-08-05T02:40Z** (hora local de Madrid).
**Estado: PRE-REGISTRADO, sin correr.**

## 1. Por qué existe

La campaña quiere medir reenganche —que un brazo barato recupere el objetivo tras perderlo— y no
puede, porque **antes del reenganche está el disparador y el disparador no funciona**. Las tres
piezas del problema ya están medidas por separado y ninguna se ha cruzado:

1. **Nota 09.** El sustituto de presencia de `asym_b` (pico del corner-softmax) da `presence_auc`
   **0.711** mediana sobre las 33 secuencias de UAV123 con hueco de GT, dentro de la zona gris del
   pre-registro de entonces (0.65-0.75). El verificador coseno independiente da **0.714**. Frase
   literal de aquella nota: *"dos verificadores independientes, el mismo techo mediocre"*.
2. **Nota 29 §8.** En la banda barata, el canal de pérdida de fábrica existe en **uno de cuatro**
   brazos y es el falsado: `cv_vit` cubre el 70% de los huecos con 68% de falsas alarmas, y
   `cv_nano` tiene `ok=False` en la API y jamás lo usa (0.000 exacta, igual que `asym_b`).
3. **El panel.** La puerta de pérdida desplegada (`LOSS_GATE`, `tau_lo=0.3920`, `tau_hi=0.7293`,
   calibrada en UAV123) se queda permanentemente en banda UNSURE sobre vista aérea de CARLA, donde
   la `conf` vive entre 0.30 y 0.70 y nunca cruza `tau_hi`.

**El agujero del razonamiento.** Los "dos verificadores independientes" de la nota 09 son
independientes entre sí pero leen **la misma red**: el pico del corner-softmax y el coseno a la
plantilla salen los dos de AsymTrack-B. Que ambos topen en 0.71 es compatible con dos explicaciones
que aquella nota no podía separar:

- **(A) el techo es del sustituto** — leer presencia de una red entrenada solo para regresar una caja
  da ~0.71 y da igual qué red sea. Entonces ningún brazo de esta banda tendrá disparador utilizable
  y el reenganche por envoltorio está muerto en la banda barata, que es un negativo fuerte y
  publicable;
- **(B) el techo es de AsymTrack-B** — otra geometría o otra profundidad da una señal mejor, y el
  envoltorio LT hay que reconstruirlo sobre ese brazo, no sobre `asym_b`.

La nota 29 dejó por primera vez el material para separarlas, y lo dejó **ya en disco**: `asym_s` y
`asym_t` graban `conf` y `conf_cos` en todos los fotogramas, y su factorización es exacta —
`asym_s` − `asym_b` varía **solo la geometría de ventana** (misma red, las 237 claves con las mismas
formas), `asym_t` − `asym_s` varía **solo la profundidad** (−62 tensores, misma ventana 128/256).

**RQ.** El techo de ~0.71 del sustituto de presencia, ¿es una propiedad del sustituto —leer presencia
de una red de regresión de caja— o de AsymTrack-B en concreto? Y en la banda barata, ¿hay algún canal
de pérdida que bata a `asym_b` sobre el eje de OxUvA?

**Qué NO pregunta.** No mide reenganche. Mide si existe el disparador que el reenganche necesita.
Construir el envoltorio LT es la fase 2 y está condicionada al resultado (§8).

## 2. Los brazos y de dónde sale cada número

| brazo | qué aporta | canal de presencia | procedencia |
| --- | --- | --- | --- |
| `asym_b` | **control**, nunca re-corrido | `conf` + `conf_cos` continuos | `raw/asym-lt/`, ya en disco |
| `asym_s` | contraste de **ventana** (128/256 vs 192/384) | `conf` + `conf_cos` continuos | esta tanda |
| `asym_t` | contraste de **profundidad** (vs `asym_s`) | `conf` + `conf_cos` continuos | esta tanda |
| `cv_nano` | canal binario que la API ofrece y el brazo no usa | `box=None` únicamente | esta tanda |
| `cv_vit` | el único canal binario que dispara | `box=None` únicamente | esta tanda |

El control sale de un directorio ya en disco y **no se re-corre**: la nota 26 §5 midió
reproducibilidad entre sesiones en rho 0.995/0.999, y re-correr `asym_b` gastaría 0.25 h para
reproducir un número que ya está. El directorio es `raw/asym-lt/`, no `raw/asym-conf/`, y la
diferencia importa: `asym-conf` fue la primera tanda con `conf` y **no graba `conf_cos`** (0 de 1032
fotogramas en `car7`), así que sobre él `cos_auc` sale NaN y G1 se quedaría a medias. `asym-lt` lleva
las 33 secuencias exactas, sin pausar, con los dos canales. Verificado antes de sellar: el
`--self-check` de `analysis/presence_band.py` re-deriva sobre él las cuatro anclas de la nota 09
—**presence_auc 0.711, cos_auc 0.714, f_lt 0.826, maxgm 0.482**— y peta si alguna se ha movido.

Los dos brazos de cv2 **no graban `conf`** — se verificó sobre `raw/cheap-unpaced/`: 0 de 1879
fotogramas con valor en `car9`. Su canal es binario y por tanto no tiene AUC; entra solo en G3, sobre
el eje que sí admite un canal binario.

## 3. Conjunto y matriz

Las **33 secuencias de UAV123 con al menos un fotograma de GT ausente**, que es el mismo conjunto
sobre el que la nota 09 midió el 0.711 del control. Derivadas del GT, no copiadas a mano:

    bike2 bird1_1 bird1_2 bird1_3 car11 car12 car14 car1_2 car1_3 car2 car7 group2_1 group2_2
    group2_3 group3_2 group3_4 person10 person12_2 person14_1 person16 person17_1 person19_1
    person19_2 person19_3 person7_1 person8_1 person9 uav1_1 uav1_2 uav1_3 uav2 uav6 uav7

30747 fotogramas, 2683 de ellos con el objetivo ausente (8.7%). **n=33 en toda celda que decida
algo**, por encima del mínimo de 25 de la campaña. De estas 33, solo 10 están entre las 30 de la nota
29 — por eso hay tanda de dispositivo y no solo reanálisis: sobre las 10 no se decide nada.

    G="bike2 bird1_1 bird1_2 bird1_3 car11 car12 car14 car1_2 car1_3 car2 car7 group2_1 group2_2 \
       group2_3 group3_2 group3_4 person10 person12_2 person14_1 person16 person17_1 person19_1 \
       person19_2 person19_3 person7_1 person8_1 person9 uav1_1 uav1_2 uav1_3 uav2 uav6 uav7"
    ./jetson.py run --id lt-presence33 --arms asym_s asym_t cv_nano cv_vit --seqs $G

El análisis, con el mismo sello que la tanda:

    analysis/presence_band.py raw/asym-lt --self-check      # las cuatro anclas, antes de nada
    analysis/presence_band.py raw/lt-presence33 raw/asym-lt

`analysis/presence_band.py` se commitea **con el pre-registro y antes de correr nada**, con las
reglas de veredicto de §4 dentro (`verdict_g1`) y no en la lectura de nadie. No se edita después de
ver los resultados; si hace falta tocarlo, se anota como cambio posterior al sellado.

Sin pausar, que es como se midió el control. La pausa no entra: la nota 29 §6 la declaró no-op en
esta banda con los cuatro brazos dentro de 0.05 a tasas 0.97-1.00, así que añadirla multiplicaría el
coste por tres para medir un no-op ya medido.

**Jetson libre.** El panel de CARLA se comprueba apagado antes de lanzar: contaminó y obligó a
repetir la primera tanda de la nota 29 (~20% de coste de más).

## 4. Hipótesis y umbrales

Familia Holm pre-registrada: **G1, cuatro contrastes** (2 brazos x {`presence_auc`, `cos_auc`}),
Wilcoxon pareado por secuencia contra `asym_b`, n=33. G2 y G3 llevan familia propia. Todo lo demás es
descriptivo y se etiqueta como tal.

- **G1 (la principal): el techo es del sustituto, no del modelo.** `presence_auc` y `cos_auc` de
  `asym_s` y `asym_t` menos los de `asym_b`, pareados por secuencia sobre las 33.
  - **Techo del sustituto** si las cuatro celdas dan `|d mediana| <= 0.05`. Lectura: la señal de
    presencia no depende ni de la ventana ni de la profundidad, y el reenganche por envoltorio está
    limitado por leer presencia de una red de caja, no por qué red sea.
  - **Ligado a la arquitectura** si alguna celda pasa de `+0.10` con `>= 22/33` en el mismo sentido y
    Holm < 0.05. Lectura: hay un brazo mejor y la fase 2 se construye sobre él.
  - Entre 0.05 y 0.10 es **intermedio** y se dice así, sin redondear.
  - **Predicción arriesgada, y es direccional, no un nulo:** el sustituto lee el mapa de respuesta
    **dentro de la ventana de búsqueda**, así que lo que decide qué aspecto tiene "ausente" para el
    modelo es la geometría de ventana y no la capacidad. Se predice
    `|d(asym_s − asym_b)| > |d(asym_t − asym_s)|` en `presence_auc` — o sea que **el contraste de
    ventana mueve más la señal de presencia que el de profundidad**, aunque los dos puedan quedar
    dentro de 0.05. Contrapredicción de la nota 29: en mIoU pasa lo contrario de lo que aquí se
    predice en magnitud relativa (ventana −0.009, profundidad −0.009 adicional), o sea que si la
    predicción sale, presencia y calidad de caja **no** dependen de lo mismo, que es exactamente lo
    que un envoltorio LT necesita saber.
- **G2 (secundaria, familia Holm propia de 4): el eje que le importa al despliegue.** `f_lt` (VOT-LT,
  máx sobre tau de 2PR/(P+R)) y `maxgm` (OxUvA, máx sobre tau de `sqrt((1-p)·TPR·((1-p)·TNR + p))`)
  de `asym_s` y `asym_t` contra `asym_b`. Anclas medidas: `asym_b` vale **f_lt 0.826** y **maxgm
  0.482**. Sin predicción direccional: `maxgm` premia abstenerse y ninguno de estos brazos se
  abstiene nunca, así que las tres cifras salen del mismo régimen de "responde siempre" y el
  contraste solo mide la calidad del orden de `conf`.
- **G3 (secundaria, familia propia de 2): el canal binario de los cv2, ahora con n suficiente.** La
  nota 29 §8 lo midió sobre 10 secuencias y no decidió nada. Aquí, sobre las 33: `maxgm` del canal
  `box=None` de `cv_nano` y `cv_vit` contra el 0.482 de `asym_b`, más cobertura de hueco y falsa
  alarma. **Un canal binario no tiene tau que barrer**, así que su `maxgm` es un punto y no un
  máximo — se reporta como tal y se compara contra el `maxgm` del control **evaluado también en un
  solo punto**, el `(tau_lo, tau_hi)` desplegado, además de contra su máximo. Comparar un punto
  contra un máximo sobre tau es la trampa que la nota 13 ya documentó y no se repite.
  - Umbral: el canal binario de `cv_vit` **bate** al control si su `maxgm` de un punto supera al
    `maxgm` de un punto del control en `>= 22/33` secuencias con Holm < 0.05.
- **G4 (descriptiva, sin umbral): ¿suman los dos verificadores?** `conf` y `cos` topan por separado
  en 0.711/0.714 sobre el control. Se reporta el AUC de su combinación más simple posible —el mínimo
  de los dos tras estandarizar cada uno dentro de la secuencia— para los tres brazos AsymTrack. Si dos
  señales mediocres e independientes se suman, el techo era de cada una y no del par; si no se suman,
  la nota 09 tenía razón por una razón más fuerte de la que dio. Sin contraste porque es una señal
  nueva construida a posteriori sobre datos de esta misma tanda, y decirlo es el punto.
- **G0 (control):** la aserción de caja congelada de la nota 29 (`frozen()`), sobre las 33. Caja
  idéntica en todos los fotogramas de un clip = celda INVÁLIDA, no un 0.

## 5. Estimaciones (son estimaciones)

Coste de dispositivo, con los ms p50 sintéticos de la nota 29 §2 sobre 30747 fotogramas por brazo:

| brazo | ms p50 est. | coste est. |
| --- | ---: | ---: |
| `asym_s` | 28.8 | ~0.25 h |
| `asym_t` | 25.9 | ~0.22 h |
| `cv_nano` | 10.5 | ~0.09 h |
| `cv_vit` | 10.9 | ~0.09 h |
| **total** | | **~0.65 h** |

132 corridas. Reloj de pared estimado **~1.2 h** con el arranque por corrida. El control no cuesta
nada: ya está en disco.

Números esperados, **estimados**:

| brazo | `presence_auc` | `cos_auc` | `f_lt` | `maxgm` |
| --- | ---: | ---: | ---: | ---: |
| `asym_b` (medido, no estimado) | 0.711 | 0.714 | 0.826 | 0.482 |
| `asym_s` | ~0.70 | ~0.70 | ~0.82 | ~0.48 |
| `asym_t` | ~0.69 | ~0.69 | ~0.81 | ~0.47 |

O sea, se espera resultado (A) —techo del sustituto— con la asimetría direccional de G1 dentro de él.
Si sale (B) la fase 2 cambia de brazo, y eso valdría la tanda entera por sí solo.

## 6. Verificación visual

**Obligatoria.** Un sustituto de presencia se evalúa contra fotogramas donde el objetivo *no está*, y
"no está" es una afirmación sobre píxeles que hasta ahora esta campaña ha tomado del GT sin mirarla.

- **`uav6`**, la secuencia que la nota 09 reportó **anticorrelada** (`presence_auc` 0.34). Overlay con
  `analysis/render_overlay.py` sobre un tramo con hueco de GT, brazo `asym_s`. Lo que hay que ver: si
  el objetivo está realmente ausente en esos fotogramas o si el GT está marcando ausencia sobre un
  objetivo visible. **Un AUC de 0.34 es tan improbable que la hipótesis por defecto debe ser un
  problema de etiqueta, no un verificador anticorrelado**, y nadie lo ha mirado.
- **`bird1_3`**, que sola concentra el 15% de todos los fotogramas ausentes del conjunto. Overlay del
  mismo tramo para `asym_s` y `asym_t`.

PNG abiertos con la herramienta Read antes de afirmar nada sobre lo que pasa en pantalla. Sin imagen,
no hay afirmación sobre píxeles.

Aserciones baratas en el analizador: caja idéntica en todos los fotogramas = celda INVÁLIDA;
`presence_auc` exactamente 0.500 en una secuencia = `conf` constante, o sea canal muerto y no señal
mediocre, y se reporta aparte.

## 7. Reglas de veredicto

1. Un brazo peta en una secuencia → esa celda es INVÁLIDA con su traza, las demás siguen. Si peta en
   más de 3 de las 33, ese brazo sale de la tanda y se documenta.
2. Una corrida cuelga más de 20 min → se mata, celda INVÁLIDA, la tanda sigue.
3. Falta un `results.json` → celda INVÁLIDA, nunca un 0.
4. `n` efectivo por debajo de 25 en un contraste de G1, G2 o G3 → ese contraste **no se reporta como
   decidido**; se da la mediana y se dice que está por debajo de la n pre-registrada.
5. Los veredictos de §4 se aplican tal cual están escritos. Un umbral ambiguo se anota como fallo de
   proceso y se para, no se dobla a posteriori.
6. Cualquier discrepancia entre un anclaje citado aquí y lo que se re-derive de los datos se documenta
   como **corrección explícita** en la nota, nunca se edita en silencio.

## 8. La fase 2, y qué la autoriza

Pre-registrada aquí para que no se decida mirando los resultados:

- **Si G1 sale "techo del sustituto"** (las cuatro dentro de 0.05): no se construye ningún envoltorio
  LT nuevo sobre estos brazos. El resultado es que **el reenganche por envoltorio en la banda barata
  está limitado por el disparador**, y la fase 2 pasa a ser la pregunta de la lente 3 de la
  literatura: medir la transferencia de umbral entre dominios, que es un hueco que nadie ha medido.
- **Si G1 sale "ligado a la arquitectura"**: se construye `AsymLtArm` sobre el brazo ganador con sus
  propios `tau_lo`/`tau_hi` ajustados en la mitad par y evaluados en la impar (mismo protocolo que la
  nota 09), y se mide reenganche con protocolo de anclas (VOT2020+) sobre las 33.
- **Si G3 sale a favor de `cv_vit`**: el brazo con canal de fábrica entra en la fase 2 aunque G1 salga
  (A), porque un disparador que funciona vale más que un mIoU mejor.
- Si nada de lo anterior, la fase 2 no existe y se dice.

## 9. Resultados (TBD)

| brazo | n | gap | `presence_auc` | `cos_auc` | `f_lt` | `maxgm` | auc<0.5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `asym_b` (control) | | | | | | | |
| `asym_s` | | | | | | | |
| `asym_t` | | | | | | | |

| contraste | n | d mediana | gana | p | p Holm | veredicto |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| | | | | | | |

**Estado:** pendiente.
