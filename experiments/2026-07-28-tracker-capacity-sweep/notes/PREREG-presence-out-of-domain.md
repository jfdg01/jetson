# Pre-registro: la presencia fuera de dominio, y el AND de dos verificadores en datos de reserva

Parte de [`../README.md`](../README.md). Se sella antes de correr nada.

**Sellado:** 2026-08-05T04:20Z, hora local de Madrid.
**Estado:** PRE-REGISTRADO, sin correr.
**Datos previstos:** `raw/tlp-presence28/`. Control ya en disco, nunca re-corrido: `raw/asym-lt/`
y `raw/lt-presence33/`.

## 1. Por qué existe

La nota 30 partió el techo de presencia de la nota 09 en dos: el pico del corner-softmax es de la
**geometría de ventana** (−0.229 con solo cambiarla, hasta 0.456, por debajo del azar) y el coseno a
la plantilla sí es del **sustituto** (0.714 / 0.727 / 0.715 a través de ventana y profundidad). Dejó
dos cabos, y su §12 los ordenó:

- **G4 quedó sin poder decidir nada — y además estaba mal leída.** Ver §1bis: la corrección se hizo
  antes de correr esta tanda y cambia lo que O1 puede preguntar.
- **Todo lo anterior es UAV123.** Las 33 secuencias con hueco son toda la reserva que UAV123 tiene:
  las otras 90 no tienen un solo fotograma ausente, así que no admiten AUC de presencia. Dentro de
  UAV123 **no queda con qué validar fuera de muestra**.

Y el síntoma que abrió toda esta rama —la puerta de pérdida desplegada, calibrada sobre UAV123,
permanentemente en banda UNSURE sobre otro dominio— nunca se ha medido como transferencia.

TLP (*Track Long and Prosper*) resuelve las dos cosas a la vez: dataset distinto, dominio distinto,
secuencias de 4k a 28k fotogramas, y **bandera de ausencia explícita** en la sexta columna de
`groundtruth_rect.txt`. El adaptador `Tlp` ya está implementado y cableado en `analysis/data.py`; el
rig del dispositivo es ciego al dataset (el aparato solo lee el orden de `spec.json` y la caja del
fotograma 0). Esta tanda es la primera de la campaña sobre datos que no son UAV123.

## 1bis. Corrección a la nota 30 §8, hecha antes de correr nada

El `--self-check` de `analysis/presence_ood.py` re-deriva las anclas de la nota 30 desde los
directorios de control y **falló en una de las cuatro**, antes de gastar un minuto de dispositivo.

Donde la nota 30 §8 dice que `min(z, z)` da *"una ganancia de +0.101 sobre el mejor canal suelto"*,
hay que leer que **+0.101 es la diferencia de medianas** (0.816 menos 0.714) y no la mediana de las
diferencias pareadas, que es la que decide. Pareado por secuencia sobre las mismas 33:

| contraste | n | mediana pareada | gana | p |
| --- | ---: | ---: | ---: | ---: |
| `min(z,z)` − `conf` sola | 33 | **+0.055** | 22/33 | 1.8e-02 |
| `min(z,z)` − `cos` solo | 33 | **−0.005** | 16/33 | 7.6e-01 |
| `min(z,z)` − el mejor canal de cada secuencia | 33 | **−0.044** | 6/33 | 2.5e-05 |

Es **exactamente la trampa que la propia nota 30 §6 documenta** para `f_lt`, cometida dos secciones
más abajo en la misma nota. La lección se repite: la tabla de niveles y la de contrastes no son
comparables celda a celda, ni siquiera cuando las escribe quien acaba de avisar de ello.

Lo que queda en pie y lo que no:

- **En pie:** `min(z, z)` bate a `conf` sola, +0.055 con 22/33 y p 0.018. Modesto, pero real.
- **Cae:** que el AND rompa el techo. **No bate al coseno solo** (−0.005, ns). La lectura de que
  "el techo de 0.71 era el techo de leer cada canal por separado" no se sostiene: el techo es el del
  coseno, y el AND lo iguala, no lo supera.
- **La tercera fila (−0.044) no se usa para nada**, y se imprime solo para que nadie la confunda con
  las otras dos: el "mejor canal de cada secuencia" es un máximo de dos estimaciones ruidosas y por
  tanto está sesgado al alza por construcción. Comparar contra él castiga a cualquier combinador.

**Consecuencia para el diseño.** La pregunta original —"¿generaliza el +0.101?"— **no se puede
hacer**, porque el +0.101 no existía. O1 se reformula abajo a la única versión honesta que queda: si
la ventaja del AND sobre `conf` sola, que sí es real y sí es modesta, aparece también fuera de
dominio. Es una pregunta más pequeña y se dice que lo es.

**RQ-1 (reformulada).** La ventaja de `min(z, z)` sobre `conf` sola (+0.055 en UAV123), ¿aparece
también en TLP, o era de UAV123?

**RQ-2.** Los niveles de la nota 30 —`presence_auc` ~0.71 y `cos_auc` ~0.71 en `asym_b`, y el
desplome de la ventana en `asym_s`— ¿son de UAV123 o del sustituto?

## 2. Brazos

Dos, y ninguno nuevo. Se corren tal cual están en el dispositivo, sin tocar `device/trackers.py`.

| brazo | qué es | por qué está |
| --- | --- | --- |
| `asym_b` | AsymTrack-B, ventana 192/384 | el único que emite los dos canales; RQ-1 se decide aquí |
| `asym_s` | el **mismo** peso, ventana 128/256 | replica el hallazgo titular de la nota 30 en otro dominio |

`asym_t` (profundidad) se deja fuera: la nota 30 lo midió en −0.115 contra −0.229 de la ventana, o
sea que la arista de profundidad es la mitad de informativa por el mismo coste. `cv_nano` y `cv_vit`
se dejan fuera: no emiten `conf` y sus canales binarios ya se cerraron en G3.

## 3. Secuencias, tope y comandos

**28 secuencias de TLP**, las que tienen **>= 10 fotogramas ausentes dentro de los primeros 6000**.
n=28, tres por encima del mínimo de 25 de la campaña, y la holgura es deliberada: si una corrida se
cae, la celda sigue siendo decidible.

**El tope de 6000 fotogramas por secuencia se pre-registra aquí y no se toca después.** TLP entero
son ~460k fotogramas en estas secuencias, unas 4.5 h de dispositivo por brazo y ~30 GB de puesta en
escena; la pregunta no necesita el clip entero. Truncar es un prefijo legítimo: el aparato solo lee
el orden de `spec.json` y el análisis empareja filas con GT por índice de fotograma. Lo que **sí**
cambia es que las secuencias largas se juzgan por su primer tramo, y eso se dice en la nota.

    Aquarium1 Badminton1 Bike Billiards1 Billiards2 Boxing1 Boxing2 BreakfastClub CarChase1
    CarChase2 CarChase3 DriftCar1 DriftCar2 Drone2 Elephants IceSkating ISS Jet1 Jet2 Jet3 Jet5
    KinBall1 KinBall2 KinBall3 MotorcycleChase PolarBear2 Sam Violinist

162746 fotogramas, 5891 ausentes (3.6%). Reparto muy desigual —`ISS` aporta 1066 y `Aquarium1` 12—
así que **toda mediana va por secuencia y nunca agrupada**, igual que en la nota 30.

    T="Aquarium1 Badminton1 Bike Billiards1 Billiards2 Boxing1 Boxing2 BreakfastClub CarChase1 \
       CarChase2 CarChase3 DriftCar1 DriftCar2 Drone2 Elephants IceSkating ISS Jet1 Jet2 Jet3 \
       Jet5 KinBall1 KinBall2 KinBall3 MotorcycleChase PolarBear2 Sam Violinist"
    ./jetson.py stage --max-frames 6000 $T
    ./jetson.py run --id tlp-presence28 --arms asym_b asym_s --seqs $T
    ./jetson.py fetch tlp-presence28

Sin pausar (`--fps 0`), que es como se midieron los dos controles. 15 W, `jetson_clocks`, escritorio
apagado, cero procesos > 100 MB — verificado antes de lanzar y anotado en la nota.

Análisis, con el combinador **congelado tal cual quedó en la nota 30** (`score_combo` de
`analysis/presence_band.py`, sin un solo parámetro que reajustar):

    analysis/presence_ood.py raw/tlp-presence28 --uav raw/lt-presence33 raw/asym-lt

## 4. Hipótesis, con umbrales numéricos

Una familia Holm de **3** para lo confirmatorio: O1 y las dos celdas de O3, que son los tres
contrastes que producen un valor p. **O2 no entra en la familia** porque no es un contraste pareado
sino una comprobación de banda entre dos poblaciones distintas de secuencias, y no genera p; meterla
en Holm habría sido corregir un número que no existe. O4 es descriptiva y tampoco entra.

**O1 — la ventaja del AND sobre `conf` sola, fuera de dominio.** Ganancia = `auc(min(z,z))` menos
`presence_auc`, pareada por secuencia, en `asym_b`. El ancla en muestra es **+0.055 (22/33,
p 0.018)**, no el +0.101 retirado en §1bis.

- **GENERALIZA** si la mediana pareada es **>= +0.03** con **>= 19 de 28** y Holm < 0.05. El umbral
  baja de 0.05 a 0.03 respecto al que este mismo fichero llevaba antes de la corrección, porque el
  efecto que hay que replicar es +0.055 y no +0.101; pedir 0.05 sería pedir que el efecto salga
  igual o mayor fuera de dominio, que no es replicar sino mejorar.
- **SOBREAJUSTE** si la mediana cae dentro de **±0.01**. Era de UAV123, y la nota lo dirá así.
- **INTERMEDIO** en cualquier otro caso, y se llama intermedio, no se redondea a ninguno de los dos.

Aunque O1 generalice, **no reabre el techo**: §1bis ya cerró que el AND no bate al coseno solo. O1
solo dice si `conf` sola es siempre la peor opción o solo lo es en UAV123.

**O2 — el techo del coseno fuera de dominio.** `cos_auc` de `asym_b` sobre TLP contra su nivel
UAV123 (0.714), Wilcoxon pareado no procede —son secuencias distintas—, así que es un contraste de
**nivel contra nivel** y se juzga por banda, no por p:

- **techo del sustituto CONFIRMADO** si la mediana TLP cae en **[0.65, 0.79]**, o sea dentro de
  ±0.065 del nivel UAV123, el doble de la mayor diferencia pareada que la nota 30 midió al cambiar
  arquitectura (0.027, de 0.714 a 0.727 y a 0.715 -> rango 0.013; se dobla dos veces para no
  castigar el cambio de dominio).
- **techo era de UAV123** si cae fuera de esa banda. Sería una corrección directa a la nota 30 §4.

**O3 — el desplome de la ventana se replica.** `asym_s` − `asym_b`, pareado por secuencia, en
`presence_auc` y en `cos_auc`, dos celdas.

- **REPLICA** si `presence_auc` da mediana **<= −0.10** con **>= 20 de 28** y Holm < 0.05, **y**
  `cos_auc` se queda dentro de **±0.05**. O sea el patrón entero de la nota 30, no solo el signo.
- **NO REPLICA** si `presence_auc` se queda dentro de ±0.05.
- **INTERMEDIO** en lo demás.

Se predice, antes de correr, que **O3 replica**: si el pico mide lo picuda que es la respuesta
dentro de la ventana y no si el objetivo está, el dominio no debería importar. Es la predicción
arriesgada de esta tanda — si falla, el mecanismo que la nota 30 propuso en §9 es falso y hay que
buscar otro.

**O4 — transferencia del umbral desplegado (descriptiva, sin umbral).** El `LOSS_GATE` desplegado
(`tau_lo` 0.3920, `tau_hi` 0.7293, calibrado sobre UAV123) evaluado tal cual sobre TLP: fracción de
fotogramas en cada banda, y `maxgm` en el punto contra `maxgm` barriendo tau. Es el síntoma original
y no tiene predicción numérica pre-registrada, así que **no decide nada**; se mide porque es barato y
porque nadie lo ha mirado.

## 5. Estimaciones (etiquetadas como estimaciones)

| | estimado |
| --- | --- |
| coste de dispositivo | **~2.9 h** (162746 fotogramas x (35.0 + 29.4) ms) |
| reloj de pared | ~4 h, incluyendo ~15 min de puesta en escena de 6.6 GB |
| `asym_b` ms p50 | 35.0 |
| `asym_s` ms p50 | 29.4 |
| `asym_b` `presence_auc` | 0.65 — algo por debajo de UAV123: TLP tiene oclusiones más largas |
| `asym_b` `cos_auc` | 0.70, o sea O2 confirma |
| `asym_s` `presence_auc` | 0.48, o sea O3 replica |
| ganancia de `min(z,z)` sobre `conf` sola | **+0.05**, o sea O1 GENERALIZA justo |

La estimación de O1 es la que más me importa fallar. Y la de `presence_auc` también: si sale por
encima de 0.71 en un dominio con oclusiones más largas, el problema del pico no es el que creo.

## 6. Verificación visual obligatoria

Dos secuencias, elegidas ahora y no después de ver los números:

- **`ISS`** — 1066 fotogramas ausentes en el tope, el 18% de todos los huecos de la tanda, y una
  cámara orbital: si algo va a dominar una mediana agrupada, es esta. Cuatro fotogramas con overlay
  de la caja del brazo y de la GT, dos dentro de hueco y dos fuera.
- **`Elephants`** — 20% de ausencia, la tasa más alta del dataset, y objetivo que sale y vuelve a
  entrar. Mismo trato.

Los dos brazos en las dos secuencias, cuatro imágenes mínimo, **abiertas con la herramienta Read**.
Sin imagen abierta no hay afirmación sobre lo que se ve, y la corrida se marca INVÁLIDA para
cualquier claim visual. La nota 30 §9 ya falsó una hipótesis mía por mirar; se mira otra vez.

## 7. Reglas de veredicto

1. Los umbrales de §4 se aplican mecánicamente. Nada se dobla después de ver los números.
2. Un umbral que resulte ambiguo **es un fallo de proceso**: se anota en la nota, no se resuelve a
   posteriori. La nota 30 §5 tuvo uno y así se trató.
3. Un brazo que devuelva siempre la misma caja en una secuencia la marca **INVÁLIDA**, no 0.
4. Si quedan menos de 25 secuencias válidas en una celda, esa celda es **descriptiva**, no
   confirmatoria, y se dice.
5. Abortos: cuelgue > 60 min sin un JSON nuevo, o caída del aparato -> se fotografía el estado, se
   marca INVÁLIDA y se sigue con lo que haya.
6. Nulo acotado, nunca equivalencia probada. "No se distingue con n=28" no es "son iguales".
7. `cos_auc` sobre TLP se calcula igual que en la nota 30 y con el mismo código; si `conf_cos` sale
   vacío en alguna secuencia, esa secuencia sale de la celda de coseno y se cuenta cuántas.

## 8. Ramas ya decididas

- **O1 GENERALIZA** -> `conf` sola queda descartada como canal único en cualquier dominio, y la
  recomendación operativa pasa a ser el coseno (que además §1bis deja como el mejor canal suelto).
- **O1 SOBREAJUSTE** -> el AND se cierra entero como palanca muerta, en dos dominios y con número.
- **O3 NO REPLICA** -> el mecanismo de §9 de la nota 30 es falso; la tanda siguiente es diagnóstica
  del pico, no de envoltorios.
- **O4 fuera de banda de forma grosera** -> justifica una tanda de recalibración de umbral por
  dominio, que es el síntoma con el que empezó todo.

## 9. Restricciones

Los ledgers del proyecto y `proof/` **no se tocan** (regla del `CLAUDE.md` de esta campaña). Nada de
`git push`. `runners/carla_debug_ui.py` lleva trabajo del autor sin commitear y no entra en ningún
commit.

## 10. Resultados (TBD)

| brazo | n | `presence_auc` | `cos_auc` | `min(z,z)` | ganancia |
| --- | ---: | ---: | ---: | ---: | ---: |
| `asym_b` | | | | | |
| `asym_s` | | | | | |

| hipótesis | estadístico | umbral | p Holm | veredicto |
| --- | ---: | --- | ---: | --- |
| O1 | +0.104, 18/27 | >= +0.05 y >= 19/28 | 3.4e-03 | intermedio (falla la cuenta por una) |
| O2 | 0.781 / 0.844 | banda [0.65, 0.79] | — | techo confirmado en `asym_b`, superado en `asym_s` |
| O3 `presence_auc` | −0.029, 12/27 | <= −0.10 y >= 20/28 | 6.5e-01 | NO replica |
| O3 `cos_auc` | +0.011 | dentro de ±0.05 | 6.5e-01 | estable |

Corrido como `tlp-presence27` (n = 27, no 28). Lectura completa en
[`31-el-coseno-cruza-el-dominio-el-pico-no.md`](31-el-coseno-cruza-el-dominio-el-pico-no.md).

**Fallo de proceso, anotado y no resuelto a posteriori:** esta tabla dice `>= +0.05` y
`analysis/presence_ood.py` dice `m >= 0.03`. No cambia el veredicto — +0.104 pasa los dos — pero es
la tercera vez en el barrido que la prosa del pre-registro y el código no coinciden.
