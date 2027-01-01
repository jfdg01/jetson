# Tracker capacity sweep — catálogo de candidatos

Sin preregistrar. Experimento para analizar el comporamiento de la placa dado un conjunto de modelos estilo sam2. Creado: 2026-07-28T18:41Z

## Estado

Estado del dispositivo verificado el 2026-07-28T18:41Z tras matar `llama-server`: cero procesos

> 100 MB, 5.9 GB de RAM disponibles de 7.6, 126 GB de disco libre.

## Modelos a probar

Catálogo inicial, 27 candidatos (de estos solo llegaron a correr SAM2.1-tiny, SAMURAI, AsymTrack-B
y DAM4SAM; el resto quedó descartado por la revisión de literatura más abajo):

1. SAM2.1-hiera `tiny` / `small` / `base-plus` / `large`
2. EdgeTAM, EfficientTAM-ti, EfficientTAM-s
3. SAMURAI y SAM2Long, ambos sobre tiny
4. OpenCV: `TrackerNano`, `TrackerVit`, `TrackerDaSiamRPN`, `TrackerGOTURN`, `TrackerMIL`
5. PyTracking: ATOM, DiMP-18, DiMP-50, PrDiMP-50, ToMP-50, KeepTrack
6. Transformer: OSTrack-256, MixFormerV2-S, HiT-Small
7. Detector + asociación: YOLO11n/YOLO11s + ByteTrack, YOLO11n + BoT-SORT, ByteTrack con
   detecciones oráculo

## Clips

30 secuencias de las 123 de UAV123, elegidas por max-min voraz sobre features z-normalizadas
(duración, área mediana, rango y tendencia de escala, fracción y número de huecos sin GT,
velocidad relativa al tamaño, contacto con el borde, aspect ratio y su variación, los 12
atributos UAV123 a peso 0.5) con tope de 5 por categoría. Selector: `analysis/select_sequences.py`.

```
bike1       bike2       bird1_1     bird1_3     boat3       boat6
building5   car12       car16_1     car1_3      car8_2      car9
group1_2    group2_3    person18    person19_3  person20    person21
person4_1   truck2      truck3      uav1_2      uav2        uav3
uav5        uav7        wakeboard1  wakeboard5  wakeboard7  wakeboard8
```

n=30, 27276 frames (24% del total), media 909 frames — la media poblacional es 915, así que el
subconjunto no queda sesgado en duración pese a no balancearla explícitamente. Rango 133
(`uav2`) a 3085 (`bike1`). Área mediana del objeto de 104 px (`uav2`) a 57962 px (`person20`),
557×. Tendencia de escala de −0.96 (`wakeboard1`, encoge monótono) a +0.90 (`person4_1`, crece).
10 de las 33 secuencias con huecos de GT. 25 clips a 1280×720 y 5 a 720×480 (los `uav*` son el
único grupo de baja resolución). Las 10 categorías presentes, los 12 atributos cubiertos; los
más flojos son BC (7 de 21) y FM (8 de 28).

Orden de columnas de atributos en `anno/UAV123/att/`: `SV ARC LR FM FOC POC OV BC IV VC CM SOB`,
según la cabecera de `DatasetAnnotation.pdf` — **no es alfabético**. Verificado: FOC concuerda
1.00 con "tiene frames NaN", que es su definición.

## Variables controladas

Sensores verificados en dispositivo el 2026-07-28: INA3221 en `1-0040` (raíles `VDD_IN`, `VDD_CPU_GPU_CV`, `VDD_SOC`), 8 zonas térmicas en `/sys/devices/virtual/thermal/`, zram activo (6 × 634 MB), 6 cores, governor `schedutil`, L4T R36.5.0. Nota: en esta placa
`jetson_clocks` **no** cambia el governor, que sigue en `schedutil` después de aplicarlo; lo que
fija son las frecuencias, y eso es lo que se comprueba, no el nombre del governor. El manifest
registra ~422 MB de swap en uso de forma residual (repartidos por igual entre los 6 zram, ya
presentes antes de arrancar); la invalidación por swap se juzga por el *delta* durante el arm.

**Fijas.** *Plataforma:* 15 W mode 0 y `jetson_clocks` (sin DVFS), 6/6 cores, ventilador en perfil
fijo, escritorio apagado (`multi-user.target`), red inactiva durante la medida, todo en NVMe, cero
procesos >100 MB. Se verifica por arm; **un arm que toca swap o entra en throttle se invalida**.
*Software:* venv propio `~/tracker-sweep/.venv` congelado (Python 3.10.12, torch 2.8.0+cu126,
cv2 4.11.0), **precisión bf16 vía `torch.autocast`** en todos los arms SAM2 (es la que despliega
el resto del proyecto; en fp32 el mismo arm va 3.4× más lento, ver smoke test),
hilos, `cudnn.benchmark`, TF32 y semillas fijados, `torch.compile` desactivado,
**un proceso nuevo por arm** (sin contaminación de allocator ni de caché cuDNN). *Tarea:* mismas
30 secuencias en el mismo orden, caja inicial = GT del frame 0, frames pre-decodificados a disco
con el decode **fuera** del bucle medido, 1 objeto por secuencia, pasada única sin re-init tras
pérdida, salida = caja por frame (máscara → bbox del contorno en SAM2 y derivados). *Protocolo:*
warm-up descartado, `time.monotonic` con `torch.cuda.synchronize()`, latencia por frame y no media
global, k repeticiones con mediana entre ellas, **orden de arms aleatorizado** para descorrelacionar
la deriva térmica de la identidad del arm, mismo sampler de recursos para todos.

**Manipuladas.** Arm (27 modelos, eje primario); resolución 512/640/768/1024, backend torch fp16 vs
TRT fp16 y objetos simultáneos 1/2/4 solo sobre los supervivientes del primer corte.

**Medidas.** FPS en régimen; latencia p50/p95/p99 por frame; latencia de inicialización aparte (es
un coste distinto); RAM host pico (RSS) y memoria GPU pico; potencia media y **energía por frame
(J/frame)** vía INA3221 — métrica de hardware edge, no derivada; temperatura máxima y eventos de
throttle; exactitud por IoU + AUC del success plot.

**Confusores declarados.** Deriva térmica → orden aleatorizado, gate de enfriamiento y temperatura
registrada por arm. Fragmentación de memoria → proceso nuevo por arm. Dificultad desigual entre
secuencias → mismo conjunto para todos y análisis **pareado** por secuencia. Datos y receta de
entrenamiento distintos entre modelos → **irreducible**, se declara: el sweep compara modelos tal
como se publican, no arquitecturas en igualdad de entrenamiento.

**Aviso estadístico.** 27 arms no pueden ser todos inferenciales: con la familia Holm del proyecto,
corregir sobre 27 contrastes deja cualquier diferencia sin poder a `n>=25`. Postura propuesta para
cuando esto se pre-registre — el sweep es **caracterización descriptiva** de la placa, no una claim
gating, con **uno o dos contrastes inferenciales declarados de antemano**; lo demás es exploratorio
y se etiqueta como tal.

## Rig y comunicación con la Jetson

Todo el experimento es autocontenido en este directorio, sin reutilizar scripts ni entornos de
campañas anteriores. El repo es la fuente de verdad; `~/tracker-sweep` en la Jetson es un espejo
que nunca se edita a mano.

| Pieza | Rol |
| --- | --- |
| `jetson.py` | único punto que habla con el dispositivo: `setup`, `sync`, `stage`, `run`, `status`, `fetch` |
| `device/driver.py` | escribe el manifest, luego un **proceso nuevo por (arm, secuencia)**, orden barajado |
| `device/run_arm.py` | un arm sobre una secuencia; decode cronometrado aparte y excluido de la latencia |
| `device/trackers.py` | registro de arms con API uniforme `init(frame, box)` / `step(frame)` |
| `device/stream_carry.py` | copia vendorizada byte a byte de la de Part V |
| `analysis/uav123.py` | acceso a UAV123 (solo host): `configSeqs.m`, cajas, atributos |
| `analysis/select_sequences.py` | selección de las 30 secuencias |
| `analysis/render_overlay.py` | puntúa contra GT y renderiza el overlay |

Decisiones del rig y su porqué:

- **Venv nuevo desde cero** en el dispositivo (`~/tracker-sweep/.venv`, Python 3.10) en vez de
  reusar `~/sam2-bench/.venv`: el objetivo es aislar de contaminación previa. Los wheels CUDA
  aarch64 solo existen en `https://pypi.jetson-ai-lab.io/jp6/cu126`.
- **Streaming obligatorio, nunca el camino batch.** `init_state` sobre un directorio precarga el
  clip entero a GPU (535 frames a 1024 ≈ 6.7 GB) y en 8 GB compartidos muere con
  `NVML_SUCCESS == r INTERNAL ASSERT FAILED at CUDACachingAllocator.cpp:1131`. Además el camino
  streaming es el que se despliega en el resto del proyecto.
- **Runs desacoplados** (`setsid nohup`): un ssh caído no puede matar un sweep de horas.
- **El dispositivo nunca ve GT más allá de la caja del frame 0.** La puntuación ocurre en el host,
  así que es estructuralmente imposible que un arm consulte GT que no debería tener.

## Bitácora: un fichero por evento

El detalle completo de cada tanda vive en `notes/`. Aquí queda el resumen y el puntero; los números
de cada tabla, las verificaciones visuales y los tropiezos están en el fichero enlazado. Cada fichero
abre con su fecha, su rango horario y su coste de dispositivo.

**Coste total del barrido: ~69.6 h de dispositivo** sobre la Jetson a 15 W, 2905 corridas (las
notas 18, 32 a 50 y 52 a 58 no añaden ninguna: son reanálisis; la 51 añade 33 corridas y 0.31 h). Es una
estimación, `sum(init_ms + frames * ms_p50)` sobre los JSON de `raw/`; no incluye el tiempo muerto
entre etapas ni los renders de overlay, así que el reloj de pared es mayor.

### 1. bf16 y la geometría de la ventana — [`notes/01-bf16-y-geometria-de-ventana.md`](notes/01-bf16-y-geometria-de-ventana.md) · 0.80 h

`torch.autocast` faltaba y no fallaba: fp32 1449.9 ms contra bf16 432.6 ms p50, 3.4x regalado. Tres
pilotos de una secuencia fijaron la geometría del barrido antes de gastar horas: recortar gana a
subir resolución, la ventana se **desliza** para caber (no se recorta), 704 en vez de 720 porque
Hiera exige múltiplo de 32, y la regla de provenance `win_checked`. Diagnóstico de fuga de máscara
por el HUD en `bird1_1`.

### 2. Barrido 30x7: `c640` es el punto de operación — [`notes/02-barrido-30x7-punto-de-operacion-c640.md`](notes/02-barrido-30x7-punto-de-operacion-c640.md) · 11.50 h

210/210 corridas, 12.1 h. **`sam2_c640` es el punto de operación**: mIoU 0.759 a 159.4 ms, por
encima de `t1024` (0.752) a 2.7x menos latencia. Recortar deja de pagar por encima de 640. Contra:
`c640` es el peor en falsos positivos en hueco (576) y nunca se abstiene.

### 3. El tercil difícil, diseñado y cancelado — [`notes/03-tercil-dificil-disenado-y-cancelado.md`](notes/03-tercil-dificil-disenado-y-cancelado.md) · 0 h

El barrido difícil se **mató** antes de correr; sobrevive su diseño de dataset (41 clips del tercil
difícil + 4 MEDIO + 4 FÁCIL pareados por categoría, 49 clips / 41.461 frames) y sus limitaciones
declaradas. Incluye las heurísticas de recuperación implementadas y nunca corridas, y la auditoría
del índice de dificultad.

### 4. Rejilla de stride 16: el objetivo es subcelular — [`notes/04-rejilla-stride-16-objetivo-subcelular.md`](notes/04-rejilla-stride-16-objetivo-subcelular.md) · 0 h

El defecto común a los seis brazos, en una cuenta: la atención de memoria solo recibe
`current_vision_feats[-1]`, stride 16, así que la decisión "¿sigue aquí?" corre sobre una rejilla de
`image_size/16`. Un objetivo de 28 px es **subcelular** en `t640`, 1.75 celdas en `c640`, y serían 8
celdas con el factor 5 de la literatura.

### 5. Literatura: tracking en edge y contra-UAS — [`notes/05-literatura-edge-y-contra-uas.md`](notes/05-literatura-edge-y-contra-uas.md) · 0 h

Qué se descarta y por qué (FocusTrack solo IR y RTX 3090, SRRT sin código, LAF-YOLOv10 otra tarea,
SAM2Long demasiado pesado, EdgeTAM sin portar), qué sí resuelve la literatura, y los huecos
confirmados: **ningún tracker SOT publicado tiene número en Orin Nano**, no hay curva publicada de
resolución/precisión/latencia, y las regresiones INT8 en Jetson.

### 6. AsymTrack-B: elección e integración — [`notes/06-asymtrack-b-eleccion-e-integracion.md`](notes/06-asymtrack-b-eleccion-e-integracion.md) · 0 h

Por qué él: 66.5 de AUC en UAV123 con 3.36 M de parámetros, MIT, 192/384. Instalación, dos
tropiezos de integración (`rsync --delete` se llevó el clon; numpy 2.2.6 contra la rueda de torch de
jetson-ai-lab, pineado a 1.26.4), humo parcial sin pesos y los cambios de arnés que trajo.

### 7. Réplica de AsymTrack: AUC 67.1 contra 66.5 — [`notes/07-replica-asymtrack-auc-67-1-vs-66-5.md`](notes/07-replica-asymtrack-auc-67-1-vs-66-5.md) · 1.14 h

Peldaño 2 de la escalera de replicación, sobre UAV123 completo. **AUC 67.1 contra 66.5 publicado,
delta 0.6 <= 1.0: arnés validado.** Lo que decidió el veredicto fue la convención de la métrica, no
el modelo — la convención de la casa daba 68.9; `auc_ope()` copia la de `pytracking` y la diferencia
(1.3 puntos) es mayor que la tolerancia. p50 29.3 ms, por debajo de la estimación 30-60. Determinismo
verificado: 0 cajas distintas de 3561.

### 8. Preregistro: separar geometría, modelo y reenganche — [`notes/08-preregistro-geometria-modelo-reenganche.md`](notes/08-preregistro-geometria-modelo-reenganche.md) · 0 h

El diseño de cuatro brazos que separaba geometría, modelo y reenganche. Se ejecutó por partes y
`asym_b_redet` nunca se corrió; sobrevive el razonamiento: re-detección agnóstica de clase estilo
SiamSTA (0.9/0.1), el factor 5 fijado a priori desde la ablación de OSTrack, y las métricas de
contra-UAS que el mIoU no ve.

### 9. Presencia por `conf`, borde de ventana y `asym_lt` — [`notes/09-presencia-conf-borde-de-ventana-y-asym-lt.md`](notes/09-presencia-conf-borde-de-ventana-y-asym-lt.md) · 3.11 h

Q1: `conf` como señal de presencia da `presence_auc` 0.711 — zona gris del preregistro. Q2: deslizar
o rellenar el borde es **indiferente** (`c640` contra `c640_pad`), luego lo que separa a `f5` es el
tamaño de ventana. Q3: `asym_lt` es **negativo en todo** — precisión de abstención 26.7%, de
reenganche 24.7%, por debajo de lo que los brazos SAM2 recuperaban pasivamente. El verificador coseno
llega al mismo techo: falta una cabeza de score entrenada, no otra heurística.

> **Corregida por la nota 30.** Donde esta nota lee "dos verificadores independientes, el mismo techo
> mediocre", hay que leer que solo el coseno tiene ese techo: el pico del corner-softmax se mueve
> −0.229 con solo cambiar la geometría de ventana y cae a 0.456, por debajo del azar.

### 10. Ventana escalada al objeto: colapso y suelo — [`notes/10-ventana-escalada-al-objeto-colapso-y-suelo.md`](notes/10-ventana-escalada-al-objeto-colapso-y-suelo.md) · 2.85 h

Ventana `5*sqrt(w*h)` escalada al objeto: pierde 7.1 puntos de AUC pero saca los mejores @0.25, @0.5
y falsos positivos en hueco del barrido. La causa es **colapso de escala con realimentación
positiva** (`car9` 647 px a 52 px). Con suelo en el lado del frame 0 recupera 4.1 de los 7.1 puntos y
emite 115 FP en hueco contra 542 del incumbente, a la misma latencia y la misma mIoU.

### 11. DAM4SAM: integración y perilla de resolución — [`notes/11-dam4sam-integracion-y-perilla-de-resolucion.md`](notes/11-dam4sam-integracion-y-perilla-de-resolucion.md) · 1.70 h

SAM2.1 con memoria consciente de distractores (DRM): mismo checkpoint, cero entrenamiento. Venv
propio, `vot-toolkit` pineado a 0.7.1, y el tamaño de entrada abierto como perilla (640 corre a 198
ms contra 431 a 1024). Lectura a n=5: 640 empata al incumbente en mIoU con mejor perfil de error,
1024 es el techo de calidad. El autor lo declara **candidato principal**, con la advertencia de que
n=5 no es una muestra con potencia.

### 12. Escalera 640/768/960: el recorte gana — [`notes/12-escalera-640-768-960-el-recorte-gana.md`](notes/12-escalera-640-768-960-el-recorte-gana.md) · 7.06 h

90 corridas, 7 h 20 min, y **corrige a la baja** la lectura a n=5. La escalera es monótona y
significativa, pero la ganancia es bimodal: en 22 de 30 secuencias subir a 960 vale +0.036 por 203
ms, y toda la señal está en las 8 que colapsan a 640. 768 es el codo. Ningún brazo se abstiene
jamás. Frente al incumbente recortado, DAM4SAM a frame completo no gana hasta 960 y a 2x la
latencia: **el recorte compra más que los píxeles**. `bike2` es geometría, no resolución.

### 13. Señal de presencia, DRM y umbral relativo — [`notes/13-senal-de-presencia-drm-y-umbral-relativo.md`](notes/13-senal-de-presencia-drm-y-umbral-relativo.md) · 12.66 h

`object_score_logits` — la cabeza de oclusión entrenada — sacada del wrapper para DAM4SAM y SAMURAI.
**El DRM no mejora la señal de presencia a 640** (mediana pareada 0.000, p = 0.61); baraja qué
secuencias funcionan. El control `sam2_t768` cierra el confundido: **píxeles compran cajas, no saber
si el objeto está**. El lazo abierto hace que barrer políticas LT no cueste GPU (`lt_sim.py`), y el
umbral **relativo** (`mu - a*sigma`, causal) gana al fijo por la peor secuencia, no por la mediana.
Aquí vive también el error del `--id` repetido y las tres formas en que `pgrep` ha mentido.

### 14. Base pareada a 123 secuencias y el brazo LT — [`notes/14-base-pareada-123-secuencias-y-brazo-lt.md`](notes/14-base-pareada-123-secuencias-y-brazo-lt.md) · 4.72 h

90 corridas nuevas en cuatro etapas encadenadas. **El titular sobrevive al pareado** sobre 123
secuencias: a igual resolución el recorte gana (`c640_pad` bate a `t640` 32/45, p = 0.0005), y
`t768`/`t1024` son indistinguibles del recorte a 640 que cuesta 159 ms. Los brazos DAM4SAM son un
**nulo acotado**, no equivalencia. Paridad de `dam4sam_lt` exacta (0 frames, 0 cajas de 30.747). El
brazo LT sube `gm_ox` +0.105 y baja mIoU -0.016, las dos con p < 0.001: **propuesta medida, no
resultado**. Sin verificación visual de esta tanda. El +0.105 queda corregido en la sección 15, y el nulo de los brazos DAM4SAM frente al recorte, matizado en la 17.

### 15. Validación cruzada de las constantes LT — [`notes/15-validacion-cruzada-de-las-constantes-lt.md`](notes/15-validacion-cruzada-de-las-constantes-lt.md) · 0 h

Leave-one-sequence-out sobre los 312 candidatos de umbral relativo, sin GPU (la política se simula
sobre la traza grabada). **Fuera de muestra el brazo LT es un nulo: p = 0.058**, contra el 0.0005 de
la sección 14, que estaba inflado por reportar en parte sobre las secuencias que fijaron las
constantes. Solo `b = 2` y la ventana móvil son estables entre pliegues; `k` y `w` bailan, o sea que
**la mitad de los parámetros no está determinada por los datos**. El efecto es de cola — tres clips
concentran la ganancia — así que es una palanca condicionada, no un comportamiento por defecto. El
mismo sesgo afecta a `asym_lt`, que **no** se puede validar así porque cierra el lazo.

### 16. Paridad DAM4SAM/SAMURAI: precisión y resolución — [`notes/16-paridad-dam4sam-samurai-dtype-y-resolucion.md`](notes/16-paridad-dam4sam-samurai-dtype-y-resolucion.md) · 6.38 h

92 corridas que matan los dos confundidos de la comparación entre familias. **La precisión no
importa**: bf16 contra fp16 dentro de SAMURAI es nulo en mIoU, AUC y falsos positivos (p = 0.48,
0.58, 0.69), así que no hizo falta el 2x2 completo. **Pareando la resolución, la ventaja de DAM4SAM
existe solo a 960** (mediana +0.008, 21/30, p = 0.0087, sobrevive a Holm); a 640 y 768 las dos
políticas de memoria son indistinguibles. Cuesta un 7% más de latencia y el peldaño entero está a
2.6x del incumbente `c640`. Sin verificación visual de esta tanda.

### 17. Reenganche tras hueco: lo que mIoU esconde — [`notes/17-reenganche-tras-hueco-lo-que-miou-esconde.md`](notes/17-reenganche-tras-hueco-lo-que-miou-esconde.md) · 0 h

Reanálisis sin GPU de las trazas ya grabadas, pareado **por hueco** en vez de por secuencia: se
puntúan los K frames siguientes a cada regreso del objetivo. **La objeción al recorte no se sostiene
en UAV123** — el frame completo no reengancha mejor que el recorte a igual resolución (p = 0.14 /
0.12 / 0.08 a K = 30/60/120), porque el dron sigue al objetivo y este vuelve por donde se fue. Lo que
sí aparece es que **mIoU escondía a DAM4SAM**: `t768` y `t960` baten al incumbente en IoU tras hueco
(+0.011 y +0.016 a K=60, p = 0.003 y 0.0007, sobreviven a Holm) donde mIoU decía nulo. Por debajo de
640 el brazo directamente no redetecta. Los huecos no son independientes, así que los p son
optimistas. Sin verificación visual.

### 18. Ejes de diseño para objetivos pequeños y rápidos — [`notes/18-ejes-de-diseno-objetivos-pequenos-y-rapidos.md`](notes/18-ejes-de-diseno-objetivos-pequenos-y-rapidos.md) · 0 h

Diseño, no tanda: el espacio de configuraciones a barrer bajo el protocolo paced y en qué orden.
Lleva dentro un resultado medido que reordena el resto — **la retención de primer orden recupera el
85% del desplome** que el paced había atribuido a la latencia (`truck3` 0.297 -> 0.699, `car9` 0.763
-> 0.819 con `aggregate.py --foh`), a coste cero, porque cambia el consumidor y no el tracker. Con
eso, "ser lento" cuesta mucho menos y el óptimo de resolución vuelve a subir, así que ese eje se fija
antes de barrer nada. Los otros ejes: máscara contra caja (`cv_*` y `asym_b` nunca corridos en
paced), los tres modos de feed de los que la ventana escalada al objeto sigue sin cruzarse, y la
población objetivo cuantificada — 28 clips de UAV123 bajo `<=40 px` y `>=0.06` anchuras/fotograma,
con TLP descartado por no tener el fenómeno. n = 2 en lo medido; el resto es predicción. Sin
verificación visual.

### 19. El barrido a ritmo real, y la retención de primer orden — [`notes/19-paced-sweep-30-retencion-de-primer-orden.md`](notes/19-paced-sweep-30-retencion-de-primer-orden.md) · 1.66 h

155 corridas a 30 fps con caída al último fotograma. Bajo stream **el orden de paridad se invierte**:
`c704`/`c640` ganaban (0.762/0.759) y ahora pierden contra `c512` (0.439 contra 0.302/0.344), porque
la resolución que compra máscara compra retraso. El resultado que manda es otro: **navegar la caja
retenida en vez de congelarla vale +0.069 de mIoU mediana pareada sobre los 155 pares** (121/155
ganan, p = 4.9e-19, los seis brazos pasan Holm) **a coste cero de dispositivo**, más que cualquier
salto de resolución de la rejilla. Pierde en 34 pares y en ninguno por más de 0.042: objetivo casi
quieto (`boat3`), peatón que cambia de dirección (`person18`) o caja ya perdida (`bird1_*`). Cierra
dos suposiciones de la nota 18: `ms_p50` es idéntico entre paridad y paced, y el modelo de
`sweetspot.py` ajusta k = 1.20 con RMSE 0.075 sin sesgo creciente con la resolución. `sam2_t1024`
no aparece: la puerta `upscales` lo tumbó en los 30 clips. Vale solo si el consumidor real puede
cambiarse — pregunta abierta. Sin verificación visual.

### 20. `lead`: la predicción de movimiento en la entrada no compra nada — [`notes/20-lead-prediccion-en-la-entrada.md`](notes/20-lead-prediccion-en-la-entrada.md) · 0.27 h

La misma estimación de velocidad que la nota 19 gasta en la salida (FOH), puesta ahora en la
**entrada**: `sam2_c512_lead` centra la ventana de recorte donde se predice que estará el objetivo.
**Nulo en las dos políticas de salida** — ZOH +0.001 (15/25, p=0.31), FOH −0.001 (11/25, p=0.63),
n=25 (los cinco `uav*` los veta la puerta `upscales`). Tampoco aparece el envenenamiento del banco
de memoria que se temía: déficit por tercio de clip +0.000 / +0.002 / +0.000, pendiente 3º−1º
p=0.31. El hallazgo real es por qué: el salto mediano entre respuestas es de 5.9 px contra ~230 px
de margen de recorte, y `salto` contra `delta` da rho=+0.027, p=0.90 — `bird1_1`, que mueve 62 px
por paso (26% del margen), da −0.003. **A SAM2 le da igual dónde caiga el objetivo dentro de la
ventana mientras caiga dentro.** La corrección de movimiento va en la salida, no en la entrada.
Nulo acotado a este régimen, y sin verificación visual.

### 21. Los tres clips difíciles: FOH no es la causa de ninguno — [`notes/21-los-tres-clips-dificiles.md`](notes/21-los-tres-clips-dificiles.md) · 0 h

La verificación visual de la nota 19 se cerró con el mejor caso (`truck2`, +0.258) y una pérdida
trivial (`boat3`, −0.020). Aquí se miran los tres donde FOH pierde de verdad, y los fotogramas
**contradicen la taxonomía de la nota 19 §4**: `person18` (−0.016) no es un cambio de dirección sino
un error de escala — alto pred/GT mediano **0.45**, ancho 0.91, la caja cubre solo las piernas
durante 990 fotogramas; `bird1_1` (−0.012) tiene la máscara reventada a **7.63×** el ancho del
objetivo, una banda que cruza el fotograma; `bike2` (−0.014) mantiene el tamaño correcto (1.14,
0.97) sobre un objeto a **12.94 anchuras** de distancia. Tres modos de fallo distintos con tres
arreglos distintos, donde la nota 19 veía dos. Lo que sí sobrevive: en los tres, FOH resta entre
0.012 y 0.016 sobre una base ya rota — **no causa ninguno de los fallos**, y el +0.069 agregado no
depende de ellos. Clips en `proof/foh__{person18,bird1_1,bike2}.mp4`. Sin cubrir: `person20`.
Corregida en parte por la nota 22.

### 22. `person18` no falla en SAM2: falla en `c512` — [`notes/22-person18-es-un-fallo-de-c512-no-de-sam2.md`](notes/22-person18-es-un-fallo-de-c512-no-de-sam2.md) · 0 h

El fallo de escala de la nota 21 se midió sobre `sam2_c512` y se le atribuyó a SAM2. Descompuesto
por brazo: **cinco de seis siguen a ese señor con la caja exacta 1393 fotogramas** (alto pred/GT
1.00, mIoU 0.64-0.71); solo `c512` se queda en la mitad inferior (0.238, razón 0.45). No es un
desplome progresivo — cae en la **primera respuesta propagada** (0.82 en `i=0` con la caja GT dada,
0.61 en `i=1`) y se queda en 0.58 el resto del clip: un equilibrio estable equivocado. Es una
**patología de capacidad del brazo de 512**, que es el objeto de la campaña, y no un fallo de SAM2;
llega justo cuando la nota 19 coronaba a `c512` como el mejor brazo de recorte pausado. Hipótesis
sin probar: el objetivo ocupa el 59% del alto de la ventana de 512 y el 47% de la de 640, y el
recorte apretado deja a SAM2 sin contexto. Cierra de paso `person20`, que `c512` hace bien (0.750) —
la clase "persona" no es el problema. Verificado en píxeles contra la nota 21, mismo fotograma f697.

### 23. De qué está hecho el déficit: pausar cuesta posición, no forma — [`notes/23-de-que-esta-hecho-el-deficit.md`](notes/23-de-que-esta-hecho-el-deficit.md) · 0 h

mIoU dice cuánto salió mal, no de qué. `analysis/errors.py` descompone cada fotograma en pérdida,
traslación y escala con dos contrafactuales (la caja recentrada en el GT, y una caja del tamaño del
GT en el centro de la predicha). Pareado sobre 25 clips, `c512`: pausar a 30 fps cuesta **−0.194** de
solape condicional (23/25, p=8e−06) y **−0.004** de solape recentrado (no significativo). El déficit
de pausar es casi todo **posición**: la caja entregada es la correcta con retardo. FOH recupera
+0.071 de esos y deja el recentrado invariante hasta el tercer decimal (`max |d| = 0.000`), que es la
comprobación interna de que solo mueve centros; el nulo de `lead` (nota 20) queda además explicado —
la palanca del retardo está en el consumidor, no en la entrada del modelo. Corrobora por cálculo las
tres lecturas a ojo de la nota 21 y añade una cuarta: `car12` puntúa 0.087 con solape condicional
**0.783** sobre el 11% de fotogramas en que contesta — pérdida, no caja mala. Y con `--lag`: la caja
entregada puntúa 0.485 contra el GT del fotograma que se consume y **0.811 contra el del fotograma
que miró**, con 5 de retardo; `c640` da 0.368 / **0.816** con 8. Los dos brazos producen cajas
igual de buenas y solo difieren en cuándo llegan, así que la ordenación pausada de la nota 19 es
retardo, no calidad. Sin verificación visual: no hay aquí ninguna afirmación sobre píxeles.

### 24. El consumidor está agotado con FOH — [`notes/24-el-consumidor-esta-agotado-con-foh.md`](notes/24-el-consumidor-esta-agotado-con-foh.md) · 0 h

Si el déficit pausado es retardo (nota 23), la mejora más rentable de la campaña sería una regla de
consumidor mejor: no cuesta ni un milisegundo de Jetson. Cinco reglas causales contra el techo
`GT(i)`, n=25, `c512` a 30 fps: FOH recupera **51%** del hueco (+0.097, 21/25), promediar la
velocidad sobre 3 huecos +0.003 más, sobre 5 huecos **menos**, y extrapolar también el tamaño resta
0.017. Subir el orden es peor: `acc` (aceleración constante, el límite sin ruido de un Kalman) se
queda en **10%** del techo y ni es significativo. Mismo codo en `c640` (45%) y en `c512_lead` (48%):
**FOH está en el codo y la familia obvia está barrida en las dos direcciones** — el cuello de botella
es que el movimiento no es predecible a 5 fotogramas, no el orden del estimador. Efecto secundario
con consecuencias: `c640 − c512` vale −0.043 bajo ZOH, −0.018 bajo FOH y **+0.037 bajo el techo**, o
sea que el punto de operación pausado es propiedad de la pareja seguidor+consumidor, no del
seguidor. El cambio de signo es débil (mediana +0.003, p=4.5e−02) y no despliega nada.

### 25. La rejilla de fps — [`notes/25-la-rejilla-de-fps.md`](notes/25-la-rejilla-de-fps.md) · 3.30 h

Las notas 2 y 19 tenían los dos extremos (sin pausar y una sola velocidad pausada) y ningún eje entre
ellos. Siete brazos a 15, 30, 60 y 120 fps, n=25: **la ordenación de brazos es idéntica en las cuatro
columnas** (`c512_lead` ~ `c512` > `c640` > `c704` > `t640` > `t768`) mientras la tasa de respuesta
cae 0.663 -> 0.084. El punto de operación pausado no se mueve entre 15 y 120 fps. H1 (`c512 − c640`)
sale significativa en las cuatro velocidades (+0.054 / +0.060 / +0.071 / +0.035, p <= 1.3e−03), o sea
que la nota 19 **no** era un corte de ruido; normalizada por el nivel crece hasta 60 fps y se satura,
y a 15 fps se estrecha pero no invierte — el cruce hacia `c640` está por debajo de 15 fps. H2 (FOH
sobre ZOH) crece con fps como se predijo pero **no tiende a cero a 15 fps** (+0.047, 57/75,
p=1.2e−08): la parte pre-registrada que falla. Y H3 cierra la nota 20: `lead` sigue nulo de 15 a 120
fps mientras el salto entre respuestas crece 2.2 -> 16.9 px, así que **su nulo acotado pasa a ser un
resultado**. Sin verificación visual de esta tanda.
**Alcance corregido por la nota 27:** "la ordenación es por coste" está medida dentro de la familia
SAM2; el brazo más barato de la placa no es `c512` y no estaba en esta rejilla.

### 26. Ventana contra entrada — [`notes/26-ventana-contra-entrada.md`](notes/26-ventana-contra-entrada.md) · 3.17 h

Toda la campaña comparaba `c512` contra `c640` moviendo dos cosas a la vez. El 2x2 las desata
(`sam2_w640_i512`, `sam2_w512_i640`) y el resultado pausado es claro: **el eje `c512`-`c640` es un
eje de coste, no de contexto**. Mover solo los píxeles reproduce −0.059 del hueco de −0.068 (Holm
1.5e−03); mover solo la ventana deja −0.016 sin significación, y W3 nulo dice que suman. Sin pausar
el plano es plano (25 puntos entre la mejor celda y la peor). **W4 es falsa como se escribió**:
`w640_i512` gana a `c640` pausado (+0.049, 23/25) pero **pierde** sin pausar (−0.024, Holm 4.6e−02)
y nunca bate a `c512`; gana porque `c640` es caro, no porque él sea bueno. El punto de operación no
se mueve. La celda de cheque de reutilización de controles **falló**, se recorrieron los dos
controles pausados enteros y los cuatro contrastes coinciden — el fallo era la celda (cayó sobre
`person18`, bimodal), no la reutilización: dos sesiones dan rho 0.995/0.999 y \|d\| mediana 0.002.
Añadido el mismo día (§8, coste cero): **bajo FOH el plano se aplana y ningún contraste sobrevive
Holm** — W2 pasa de −0.059 a −0.019, W4 de +0.049 a +0.019 y el hueco de referencia se parte por la
mitad. El titular del eje de coste lleva "bajo ZOH" pegado; con un consumidor que interpola, la
ventaja de ser barato vale la mitad, justo lo que la nota 24 predecía.
**Verificación visual hecha** sobre `person18` f697: la ventana de 512, centrada en una caja ya
desviada, se lleva la cabeza fuera de su propio campo de visión (IoU 0.37, máscara solo en las
piernas) mientras `w640_i512` con la **misma entrada de 512** cubre la persona entera (IoU 0.91) —
confirma la hipótesis de contexto de la nota 22 en ese clip, y solo en ese clip.
**Alcance corregido por la nota 27:** el eje de coste se descompone aquí dentro de SAM2; cruzando de
familia el mismo eje da un efecto 2.8x mayor que cualquier celda de este 2x2.

### 27. La familia barata bajo pausa — [`notes/27-la-familia-barata-bajo-pausa.md`](notes/27-la-familia-barata-bajo-pausa.md) · 0.85 h

Toda la rejilla pausada compara SAM2 contra SAM2, así que "bajo pausa la ordenación es por coste"
nunca se probó contra otra familia. AsymTrack-B empata sin pausar (−0.009, 14/30) y cuesta 3.4x
menos, y pausado gana en las ocho celdas: **+0.068 / +0.168 / +0.151 / +0.167 bajo ZOH** a
15/30/60/120 fps, seis de ocho con Holm < 0.05, y el mayor es **2.8x el efecto más grande que la
campaña había medido en ningún eje** (+0.060 de `c512` sobre `c640`, nota 19). **Y aun así A1 no
gana:** la regla congelada pedía >=3 de 4 en cada salida y FOH sale 2/4 (15 fps 16/25 y 60 fps
18/25, Holm 0.073 los dos). FOH aplana la ventaja al 47-74% de su valor ZOH — la predicción de la
nota 26 §8 confirmada en otro eje. A2 falla como estaba escrita: la ventaja no crece con fps, es un
escalón entre 15 y 30, y el codo está donde `asym_b` deja de estar topado a tasa 1.0, no donde
empieza a tirar fotogramas. A3 cumplido (desvío máximo 0.048, explicado: el p50 sube 29.3 a 30.4 ms
bajo pausa). **El contra es de construcción:** n=25 porque la puerta `upscales` quita los cinco
clips de 720x480, y cuatro de los cinco peores de `asym_b` son justo esos — se reportan aparte y sin
control. **Verificación visual hecha** sobre `truck3` f360 a 120 fps: `sam2_c512` es puro retraso
(ZOH 0.00, FOH 0.79, la caja azul alcanza al camión) y `asym_b` es pérdida de identidad (ZOH 0.00,
FOH 0.00, las dos cajas aparcadas en otro vehículo) — por eso FOH le come la mitad de la ventaja al
brazo barato: no hay velocidad que extrapolar cuando lo que se pierde es el objeto.

### 28. La curva pausada es ciega a la familia — [`notes/28-la-curva-pausada-es-ciega-a-la-familia.md`](notes/28-la-curva-pausada-es-ciega-a-la-familia.md) · 2.41 h

La nota 27 deja dos lecturas de la ventaja de AsymTrack —ley de coste o ley de familia— y solo se
separan con brazos de otra familia **al coste de SAM2**, no por debajo. SAMURAI y DAM4SAM sobre
`tiny` lo son. Pareados contra `sam2_c704` a 30 y 120 fps, ZOH y FOH: **8 de 8 celdas dentro del
margen registrado**, |d| máxima 0.039 contra los 0.168 que costaba cambiar de coste. Y la prueba
dura, D3: la curva `mIoU = a·log(tasa)+b` ajustada **solo con los seis brazos SAM2** predice los
tres brazos nuevos fuera de muestra con errores de −0.009 a +0.017, seis de seis dentro del ±0.05.
**Corrección explícita:** D3 se registró como medianas por brazo y así cruza poblaciones —los `c*`
puntúan sobre 25 clips, los nuevos sobre 30—; corrido tal cual daba −0.068/−0.065/−0.062, mismo
signo y magnitud, la firma de un sesgo de construcción. Se reportan las dos versiones. **D4
secundaria, `asym_lt` pausado:** pierde en las cuatro celdas (−0.076 / −0.096 / −0.003 / −0.001) y
la predicción registrada falla en la magnitud —se dijo que |d| crecería con fps y encoge 25x—; el
hueco entero es `asym_lt` emitiendo `None` (puntúa 0) donde `asym_b` emite una caja posiblemente
mala, y a más pausa menos ocasiones de declararse perdido. **Dos contras y un hallazgo lateral:**
el ajuste son 6 puntos y 2 parámetros, lo que pesa es la predicción fuera de muestra; los brazos
nuevos ya perdían sin pausar (−0.026 y −0.016), y con los 10 clips que faltaban la mIoU sin pausar
de `samurai_t640` cae de **0.761 (n=20) a 0.699 (n=30)** — aquel número era el subconjunto fácil.
`asym_lt` tiene **dos regímenes de coste**: 29-37 ms en 29 clips y 178.9 ms con 429/553 fotogramas
perdidos en `bike2`, o sea que un brazo con re-detección rompe el supuesto de coste constante sobre
el que se apoya toda la ley. **Sin verificación visual de esta tanda** — el pre-registro la exigía
solo si D1 o D2 salían falsadas, y no salieron; sí corrió la aserción de caja congelada, limpia.

### 29. La banda barata no es una familia, pero tampoco es AsymTrack — [`notes/29-la-banda-barata-no-es-una-familia.md`](notes/29-la-banda-barata-no-es-una-familia.md) · 1.82 h

La recomendación de `asym_b` descansaba sobre n=1 arquitecturas por debajo de 100 ms. Cuatro brazos
nuevos en la banda (`asym_s`, `asym_t`, `cv_nano`, `cv_vit`) contra `asym_b`, pareados sobre 30 clips,
familia Holm de 8. **La predicción arriesgada sale a medias:** acierta que los dos AsymTrack quedan
dentro de 0.05 (o sea que ventana y profundidad valen cada una menos de 0.05 en esta banda) y **falla
en `cv_nano`**, que se predijo fuera de 0.10 y queda en −0.035 bajo pausa a 30 fps — un ONNX de 1.8 MB
de 2021 en CPU a 11 ms, a 0.035 de un modelo de 2025 en GPU, en el punto de operación recomendado.
`cv_vit` sí queda FALSADA (−0.225 / −0.202) y la verificación visual dice por qué: **explosión de
escala**, la caja crece hasta 57x la inicial en el decil malo, dirección espejo del colapso que la
nota 10 midió en SAM2. **H2:** pausar sigue siendo no-op en la banda, los cuatro dentro de 0.05 a
tasas 0.97-1.00 — nulo acotado, no equivalencia. **H3:** la curva de la nota 28 predice a tasas
0.24-0.80 (un orden de magnitud fuera de muestra, y dos brazos en CPU) con errores de −0.001 a +0.021
en cuatro de cinco; lo que se marcó como noticia —que saturara— no pasó. **H4:** la esperanza de
encontrar un brazo barato con canal de pérdida de fábrica se cumple en **uno de cuatro**, y es el
falsado: `cv_vit` cubre el 70% de los huecos de GT pero **el 68% de sus avisos son falsos**;
`cv_nano` tiene `ok=False` en la API y nunca lo usa (0.000 exacta, igual que `asym_b`). **Corrección
al pre-registro §5:** el anclaje de H2 llamaba −0.014 a una diferencia de medianas mientras definía
Wilcoxon pareado, que vale −0.044; el umbral no era ambiguo y `asym_b` cae dentro con los dos.
**Con verificación visual** (`truck3` 120 fps FOH y `person20` sin pausar, los cuatro brazos). Una
tanda invalidada y repetida por contaminación con el panel de CARLA vivo (~20% de coste de más).

### 30. El pico es de la ventana; el coseno sí es del sustituto — [`notes/30-el-pico-es-de-la-ventana-el-coseno-es-del-sustituto.md`](notes/30-el-pico-es-de-la-ventana-el-coseno-es-del-sustituto.md) · 0.80 h

La nota 09 midió dos verificadores de presencia independientes en el mismo techo (0.711 y 0.714) y
lo leyó como propiedad del sustituto. Los dos leían la misma red. La banda barata da la
factorización: `asym_s` es `asym_b` con solo la ventana cambiada, `asym_t` con solo la profundidad.
Sobre las 33 secuencias de UAV123 con hueco de GT, familia Holm de 4, **el techo se parte en dos**.
El pico del corner-softmax **no** es del sustituto: cae **−0.229** (Holm 1.5e-05) cambiando solo la
geometría de ventana, hasta 0.456, **por debajo del azar**. El coseno a la plantilla **sí** lo es:
0.714 / 0.727 / 0.715 a través de ventana y profundidad (+0.001 y −0.014, ninguno significativo).
Predicción arriesgada **acertada** — ventana movería más que profundidad, 0.229 contra 0.064 — y
espejo de la nota 29, que midió esas mismas aristas empatadas en mIoU: presencia y calidad de caja
no dependen de lo mismo. **G3:** `cv_vit` empata con la puerta desplegada (−0.048 y −0.016, 14/33,
p 0.13/0.45) — nulo acotado; `cv_nano` no tiene canal (0.000 exacta). De paso: el `LOSS_GATE`
desplegado opera en `maxgm` 0.283 sobre una señal cuyo mejor punto vale 0.482. **Con verificación
visual**, y falsa mi propia hipótesis del pre-registro: `uav6` no es fallo de etiqueta sino oclusión
real por el arco; en `bird1_3` el control explota la caja al encuadre entero y `asym_s` se engancha
a los glifos del OSD con `conf` plana. **Fallo de proceso anotado:** la prosa del pre-registro dijo
`+0.10` y el código `abs(d) > 0.10`; no se resuelve a posteriori, se registra.

> **§8 corregida antes de usarse.** El +0.101 de `min(z,z)` es diferencia de medianas; pareado da
> +0.055 contra `conf` y **−0.005 contra el coseno**, o sea que el AND no rompe el techo.
> Ver `notes/PREREG-presence-out-of-domain.md` §1bis.

> **G2 no generaliza.** Donde esta nota dice que la ventana manda sobre el pico (0.229 de brecha),
> hay que leer que eso es de UAV123: sobre TLP la misma arista da −0.029 y no separa de cero.
> Ver `notes/31-el-coseno-cruza-el-dominio-el-pico-no.md` §5.

### 31. El coseno cruza el dominio, el pico no — [`notes/31-el-coseno-cruza-el-dominio-el-pico-no.md`](notes/31-el-coseno-cruza-el-dominio-el-pico-no.md) · 2.96 h

Primera salida del barrido fuera de UAV123: 27 secuencias de TLP recortadas a 6000 fotogramas,
`asym_b` contra `asym_s`, con el pre-registro sellado antes de tocar el dispositivo. **El hallazgo
de la ventana de la nota 30 no replica**: −0.255 de brecha en `presence_auc` sobre UAV123 contra
−0.029 aquí (12/27, p Holm 0.65). La estabilidad del coseno sí cruza (+0.011). La conjunción
`min(z,z)` gana en magnitud (+0.104 de mediana pareada, p Holm 3.4e-03) pero **falla el veredicto
pre-registrado por una secuencia** (18/27 contra el umbral de 19) — se anota como fallo de proceso,
no se rebaja el umbral. Descriptivo y sin p: el coseno sube fuera de dominio (0.781 / 0.844 contra
0.714 / 0.727) y **la puerta desplegada deja el 70% de los fotogramas de TLP en UNSURE**, o sea que
no se hereda, se recalibra. **Con verificación visual** (`ISS` y `Elephants`, los dos brazos): sobre
los mismos píxeles y con cajas casi idénticas, `conf` vale 0.318 en un brazo y 0.771 en el otro
mientras `cos` coincide. Dos desviaciones del pre-registro, ambas anteriores a correr: `Violinist`
fuera por GT desalineado (n = 27, sin parchear `data.py`) y umbrales absolutos sin reescalar.

> **§7 corregido.** La puerta tampoco decide dentro de su propio dominio de calibración (78% de
> UNSURE sobre UAV123 contra 70% sobre TLP), así que la banda no es del traspaso.
> Ver `notes/32-la-banda-de-indecision-es-de-la-receta.md` §5.

### 32. La banda de indecisión es de la receta, no del canal ni del dominio — [`notes/32-la-banda-de-indecision-es-de-la-receta.md`](notes/32-la-banda-de-indecision-es-de-la-receta.md) · 0 h

Reanálisis sin dispositivo: umbrales calibrados sobre las 33 secuencias de UAV123 con hueco,
congelados y puntuados sobre las 27 de TLP, para tres canales (`conf`, `cos`, `min(z,z)`).
**La predicción arriesgada del pre-registro falla**: el coseno no decide más que el pico (−0.006 de
mediana pareada, 12/27, p 0.77) y la conjunción decide menos que el coseno solo (−0.047). La ventaja
del coseno en exactitud balanceada (+0.075, n = 25) no separa de cero — nulo acotado, no equivalencia.
**El control es el resultado y corrige a la nota 31 §7**: la puerta decide el 22.4% de los fotogramas
sobre el conjunto con el que se calibró y el 31.2% sobre el que nunca vio, o sea que la banda de
indecisión no viene del traspaso entre conjuntos sino de la receta de percentiles 10/95, y recalibrar
mueve los umbrales tres diezmilésimas. Sin verificación visual de esta tanda. Cuarto y quinto fallo
de prosa contra código del barrido, anotados.

> **§10 matizado por la nota 33.** "La palanca es la regla de decisión y no la señal" sigue en pie,
> pero moverla hacia un umbral único cuesta la clase ausente: la anchura de la banda viene de la
> receta y su **colocación** compra +0.522 de exactitud sobre los ausentes.
> Ver `notes/33-la-banda-compra-en-la-clase-ausente.md` §6.

### 33. La banda de abstención sí compra, y compra en la clase ausente — [`notes/33-la-banda-compra-en-la-clase-ausente.md`](notes/33-la-banda-compra-en-la-clase-ausente.md) · 0 h

Segundo reanálisis sin dispositivo, sobre los mismos JSON: ¿aporta algo la banda una vez se descuenta
la tautología de "los extremos son fáciles"? Se compara la banda desplegada contra un umbral único en
el punto de Youden **forzado a decidir el mismo número de fotogramas por secuencia**. La predicción
arriesgada del pre-registro falla otra vez, ahora en la dirección contraria: **la colocación
asimétrica compra +0.522 de exactitud sobre los ausentes decididos (23/24)** y +0.090 de exactitud
balanceada (17/24) — las dos celdas descriptivas por caer a n = 24, bajo el mínimo del barrido, con
`Jet3`, `CarChase3` y `DriftCar1` sin `acc_bal`. El mecanismo está medido: el umbral único gasta el
99.6% de sus llamadas por encima del umbral y sólo alcanza al 18.2% de los fotogramas ausentes,
contra el 36.8% de la banda. Control post-hoc sin p: el mismo umbral sin abstención decide todo pero
baja la exactitud sobre ausentes de 0.856 a 0.424. Sin verificación visual de esta tanda.

### 34. El umbral alto está al borde de un acantilado: la regla elige el statu quo — [`notes/34-el-umbral-alto-esta-al-borde-de-un-acantilado.md`](notes/34-el-umbral-alto-esta-al-borde-de-un-acantilado.md) · 0 h

Cierra el arco de la puerta de presencia con la palanca que nombraba la nota 33 §10: dejar `tau_lo`
quieto y bajar sólo `tau_hi`. **No se puede mover.** La regla pre-registrada —el percentil más bajo
de la población ausente que mantenga `acc_abs >= 0.85` dentro de muestra— selecciona el percentil 95,
que es el desplegado, así que la regla nueva sale idéntica a la vieja y los dos contrastes son
degenerados (+0.000, 0/27). Lo que informa es la rejilla: `acc_abs` cae en escalón, 0.895 -> 0.810
entre los percentiles 95 y 90 dentro de muestra, y 0.856 -> 0.667 fuera. Descriptivo post-hoc y sin
p, con la trampa nombrada: entre el 90 y el 95 la exactitud balanceada no se mueve (0.668 las dos)
mientras la cobertura cae del 46% al 31%. **El arco de tres notas acaba absolviendo a la receta
10/95**, que no está mal calibrada sino al borde del acantilado y del lado bueno. Sin verificación
visual de esta tanda.

> **§8 sin apoyo tras la nota 35.** El mecanismo que esa sección atribuye a la señal —el pico casa el
> fondo donde se perdió el objetivo— se intentó medir y el instrumento no sirve.
> Ver `notes/35-mirar-la-imagen-tumba-la-metrica.md` §9.

### 35. Mirar la imagen tumba la métrica: el desplazamiento es ciego al tamaño de la caja — [`notes/35-mirar-la-imagen-tumba-la-metrica.md`](notes/35-mirar-la-imagen-tumba-la-metrica.md) · 0 h

Intento de medir el mecanismo que la nota 34 §8 dejaba como hipótesis: cuando `conf` es alta y el
objetivo no está, ¿la caja está anclada donde se perdió o ha derivado a un distractor? El instrumento
pre-registrado —desplazamiento del centro en diagonales de la última caja presente— **no distingue**
(−0.21 diagonales en TLP contra un umbral de media diagonal, −0.01 en UAV123), y las dos celdas son
descriptivas por caer a n = 15 y n = 10: 12 secuencias de TLP no llegan a 3 fotogramas en algún grupo,
contra las 2-6 estimadas. Los niveles por grupo (0.326 contra 1.309) sugerían un titular de anclaje
que **el pareado deshace**, la trampa de siempre. Y la verificación visual obligatoria lo remata: en
`Billiards2`, elegida por el propio criterio pre-registrado, la caja no está anclada sino **reventada
a 286 veces el área inicial**, cubriendo la mesa entera con `conf` 0.83 también en fotogramas
presentes. El desplazamiento del centro es ciego al tamaño, y el criterio de selección estaba sesgado
hacia ese fallo. Post-hoc y sin p: 6 de 24 secuencias de TLP tienen cajas del grupo ALTA por encima
de 4x el área inicial.

### 36. El falso "presente" es deriva a otro objeto, no anclaje al fondo — [`notes/36-el-falso-presente-es-deriva-no-anclaje.md`](notes/36-el-falso-presente-es-deriva-no-anclaje.md) · 0 h

La nota 35 dejó el mecanismo sin separar y nombró el instrumento que lo haría: IoU contra la última
caja presente, que penaliza a la vez desplazamiento y reventón. Con tres clases excluyentes en orden
fijo —REVENTÓN `ratio > 4`, ANCLAJE `iou >= 0.5`, DERIVA el resto— sobre los fotogramas ausentes que
superan `tau_hi`, la clase mayoritaria es **DERIVA**: 61.3% de los 416 falsos-presentes de TLP y 79.6%
de los 137 de UAV123, con `iou` mediano 0.228 y **0.000**. El reventón de `Billiards2` existe pero es
el 9.6% y el 5.1%. Los dos contrastes pre-registrados salen "anclaje no domina" (4/14 y 1/8) y son
**descriptivos** por caer a n = 14 y n = 8. Las **dos** verificaciones visuales obligatorias confirman
la clase de la tabla, al revés que en la nota 35: `PolarBear2` f683 tiene la caja aparcada sobre la
roca donde estuvo el oso y encogida a una décima parte del área inicial; `CarChase1` f2442 la tiene
sobre un todoterreno negro distinto del sedán objetivo, con `conf_cos` subiendo a +0.390. Lectura: el
arco 32-35 buscaba dónde cortar y el corte no era el problema — nada comprueba la **identidad** del
objeto seguido. Esta nota corrige además los sellos de hora de las notas 34 y 35, que iban por delante
del reloj real (§2).

### 37. El veto de continuidad no compra, y la métrica de presencia no puede saber si eso es verdad — [`notes/37-el-veto-de-continuidad-no-compra-y-la-metrica-no-lo-sabe.md`](notes/37-el-veto-de-continuidad-no-compra-y-la-metrica-no-lo-sabe.md) · 0 h

Primera regla del arco que **cambia decisiones**: R4 = la banda de la nota 33 más un veto que
convierte PRESENTE en AUSENTE cuando el salto del centro sobre 5 fotogramas supera `J` = 0.6510
diagonales, ajustado en UAV123 antes de mirar TLP. **No compra**: mediana pareada +0.000 en `acc_abs`
(10/26, umbral +0.02), y la p de 1.0e-02 es degenerada por construcción —un veto nunca puede bajar
`acc_abs`— así que no se lee. `acc_bal` +0.000, nulo acotado. El veto dispara 171 veces en TLP y
acierta 25: el **6.0%** de los falsos-presentes que contó la nota 36, contra el 20-50% estimado. La
verificación visual del caso "vetado con acierto" (`DriftCar2` f5096) enseña la caja saltando al
recuadro de imagen incrustada, tal como se diseñó. La del "vetado por error" (`KinBall1` f2803)
enseña algo mejor: el fotograma está etiquetado PRESENTE, pero la caja está sobre **otro jugador** y
el balón está en otro sitio — el veto detecta una deriva real y la métrica lo castiga. Consecuencia:
la métrica de presencia con la que se han puntuado las notas 31 a 37 es ciega a "sigo al objeto
equivocado con el objetivo a la vista". Siguiente tanda propuesta: cambiar el marcador a IoU contra
la verdad fundamental. Octavo fallo de proceso del barrido anotado en el §2 (la prosa llamaba a R0
"banda desplegada" y "referencia de la nota 33", que no son la misma banda). **La nota 38 corrige la
frase "ciega a la mitad del fallo" del §7: el sesgo medido es del 25% en TLP y del 10% en UAV123.**

### 38. El marcador aguanta mejor de lo que dije, y `conf` sigue siendo ciega a la identidad — [`notes/38-el-marcador-aguanta-mejor-de-lo-que-dije-y-conf-sigue-siendo-ciega.md`](notes/38-el-marcador-aguanta-mejor-de-lo-que-dije-y-conf-sigue-siendo-ciega.md) · 0 h

Primera tanda del arco que **audita el marcador** en vez de proponer otra regla: IoU de la caja contra
la verdad fundamental sobre los fotogramas que hoy cuentan como acierto. El §7 de la nota 37 exageró —
fuera de objetivo (`iou_gt` < 0.5) están el **25.0%** de los 27594 aciertos de TLP y el **10.5%** de
los 3627 de UAV123, no la mitad; `iou_gt` mediano 0.781 y 0.799. **Z1 sale "intermedio"** (18/27
secuencias por encima de la mitad, contra un requisito de 19; p Holm 0.24), así que el marcador tiene
un sesgo acotado a su favor, no un agujero. El resultado firme es **Z2: `conf` es ciega a la
identidad**, `auc_id` mediano 0.549 sobre n = 27, indistinguible del azar — ningún umbral sobre esa
señal podía haber atacado la deriva, lo que cierra el arco 31-37 de la puerta. Las dos celdas con
n = 27, las primeras desde la nota 33 por encima del mínimo de 25. La verificación visual matiza el
25%: en `Sam` f2178 la caja está sobre la persona correcta y falla de **extensión** (cuerpo entero
contra anotación de torso), no de identidad, y las dos clases no se han separado. Noveno fallo de
proceso anotado en el §1. Única vía viva: apariencia contra la última caja presente, que sí cuesta
píxeles. **La nota 39 mide el otro lado del marcador: el 69.7% de lo que la puerta descarta en TLP
llevaba la caja en objetivo.**

### 39. El corte de identidad falla su propio ancla, y la puerta tira cajas buenas — [`notes/39-el-corte-de-identidad-falla-y-la-puerta-tira-cajas-buenas.md`](notes/39-el-corte-de-identidad-falla-y-la-puerta-tira-cajas-buenas.md) · 0 h

Ataca los dos agujeros que dejó la nota 38 §7. **W1 se reporta fallida**: el corte pre-registrado
(centro de la caja a más de 0.5 diagonales de la verdad fundamental = deriva de identidad) clasifica
`Sam` f2178 como deriva cuando la imagen enseña al seguidor sobre la persona correcta con una caja del
doble de tamaño (escala mediana 2.24 en esa clase), el autocomprobante aborta y la regla del §8
prohíbe retocar el corte, así que sus números —16/23, mediana 0.872— **no se leen**. Un criterio que
sirva tiene que mirar contención, no distancia entre centros, y probarlo aquí sería elegirlo después
de ver el resultado. **W2 sí**: de los 28145 fotogramas presentes que la puerta descarta en TLP, el
**69.7%** llevaba la caja sobre el objetivo (UAV123: 45.7%); el veredicto sale "intermedio" porque
sólo 15 de 27 secuencias pasan de la mitad —distribución bimodal— pese a una mediana de 0.804. La
verificación visual: `PolarBear2` f4632, caja y verdad fundamental superpuestas con `iou_gt` 0.992 y
`conf` 0.379, descartado por la puerta. Junto con la nota 38 el marcador del arco se equivoca en las
dos direcciones. Décimo fallo de proceso anotado en el §2. **La nota 40 corrige la explicación del §7
("el canal mide dificultad de apariencia"): `conf` no correlaciona con el tamaño del objetivo.**

### 40. `conf` no mide tamaño, y controlar la caja no lo arregla — [`notes/40-conf-no-mide-tamano-y-controlar-la-caja-no-lo-arregla.md`](notes/40-conf-no-mide-tamano-y-controlar-la-caja-no-lo-arregla.md) · 0 h

Parte en dos celdas falsables la hipótesis que la nota 39 §7 sacó de una imagen. **Las dos salen
nulas**, con n = 27 cada una: quitar de la clase "presente" los fotogramas mal seguidos no mejora el
canal (`auc_pres_bueno` − `auc_pres` mediano **+0.002**, sube en 17/27) y `conf` no correlaciona con
el área de la verdad fundamental (`rho_area` mediano **−0.001**, positivo en 13/27). Nulos acotados,
nunca equivalencias, y los veredictos van por tamaño de efecto: p Holm 1.0 en las dos. La verificación
visual se hizo donde la hipótesis tenía más a favor —`BreakfastClub`, `rho_area` +0.587, el más alto
de TLP— y sus dos extremos pre-registrados la contradicen: la misma actriz, área 12750 contra 13755
px, `conf` 0.915 contra 0.288, separadas por pose, oclusión y luz. Nivel del canal en datos no vistos:
`auc_pres` mediano **0.663**. Junto con la nota 38 (`auc_id` 0.549), el cuadro es que `conf` lleva poca
información y no se sabe de qué, lo que explica que nueve notas de reglas sobre él no compraran nada.
Cabo suelto nuevo: `conf_cos` va al revés que `conf` en los dos fotogramas mirados. **Su §7 queda
matizado por la nota 41: el techo era del canal, no del problema.**

### 41. Dos canales gratis sí ven la identidad, y `conf` no — [`notes/41-dos-canales-gratis-si-ven-la-identidad-y-conf-no.md`](notes/41-dos-canales-gratis-si-ven-la-identidad-y-conf-no.md) · 0 h

Primer positivo del arco desde la nota 31, y sale de dejar de escribir reglas sobre `conf`. Las dos
señales que el seguidor **ya escribe en cada fila del JSON** ven la identidad bastante mejor que el
pico: sobre las 27 de TLP no vistas, `auc_id` mediano 0.549 para `conf`, **0.693** para `conf_cos` y
**0.727** para la deformación de la caja contra la mediana de sus 30 áreas anteriores. Los dos
contrastes pareados pasan sus umbrales pre-registrados con margen (U1 +0.114, gana en 22/27, p Holm
1.2e-03; U2 +0.125, 21/27, 1.2e-03), n = 27 en las dos celdas y familia Holm de 2. Los contras, tres:
ninguno alcanza el **0.75** que el pre-registro fijó como mínimo para construir una regla encima; el
orden de los dos canales **se invierte en UAV123** (0.709 el coseno contra 0.669 la deformación),
donde los objetivos son pequeños y una caja de 20 px se deforma por ruido; y esto es un AUC de canal,
no una puerta —la nota 32 ya midió que un canal mejor no garantiza una regla mejor. La verificación
visual, en `PolarBear2` f1034 contra f1582, enseña el mecanismo limpio: caja **6.4 veces mayor**
tumbada sobre vegetación con el oso lejos y fuera de ella. Fallo de proceso 11 anotado en el §2. **La nota 42 cierra sus dos cabos sueltos: los canales solapan
poco, y combinarlos no sube.**

### 42. Los dos canales solapan poco, y aun así juntarlos no sube — [`notes/42-los-dos-canales-solapan-poco-y-aun-asi-juntarlos-no-sube.md`](notes/42-los-dos-canales-solapan-poco-y-aun-asi-juntarlos-no-sube.md) · 0 h

Cierra los dos cabos sueltos que la nota 41 declaró. `conf_cos` y la deformación de la caja **solapan
poco pero casi siempre** (Spearman mediano +0.135, positivo en 24/27, p Holm 2.9e-04), así que la nota
41 tiene dos hallazgos y no uno. Y aun así **combinarlos no compra nada**: la media de rangos de los
dos no supera al mejor canal **de cada secuencia** (mediana −0.017, gana en 12/27, p Holm 9.5e-02,
"intermedio" con tendencia negativa), y su nivel absoluto se queda en `auc_id` **0.712** sobre TLP no
visto, por debajo del **0.75** que la nota 41 pre-registró —antes de ver nada— como mínimo para
construir una regla encima. Sin ajustar pesos: media de rangos o nada, por la regla 4 del
pre-registro. La verificación visual en `KinBall1` f67 contra f3226 enseña los dos canales delatando
el mismo fallo por vías distintas —coseno −0.249 y caja **5.1 veces** mayor sobre dos jugadores en vez
del balón— mientras `conf` puntúa **más alto el fotograma malo** (0.408) que el bueno (0.272). La vía
de los canales gratis queda explorada hasta el final: techo de identidad en torno a 0.72, muy por
encima del 0.549 de `conf` y todavía insuficiente para una puerta.

### 43. La geometría sí le añade algo al coseno, y rompe el techo de la nota 31 — [`notes/43-la-geometria-si-le-anade-algo-al-coseno-y-rompe-el-techo-de-la-nota-31.md`](notes/43-la-geometria-si-le-anade-algo-al-coseno-y-rompe-el-techo-de-la-nota-31.md) · 0 h

Primer resultado del barrido que **rompe** el techo de la nota 31 en vez de confirmarlo. Las notas 41
y 42 puntuaron los canales contra identidad; ésta los puntúa contra **presencia**, que es lo que la
banda decide. La deformación de la caja sola **empata** con el coseno (Y1, mediana pareada +0.001,
gana en 14/27), pero combinada con él por media de rangos le añade: **+0.043** pareado, gana en 20 de
27, p Holm 2.8e-03, y el nivel sube de **0.781 a `auc_pres` 0.862** sobre las 27 de TLP no vistas,
con UAV123 replicando la dirección (0.709 a 0.758). Ninguna secuencia fuera de los mínimos en ninguno
de los dos conjuntos. El autocomprobante reproduce los dos números de la nota 31 §6 (0.781 y 0.663)
sobre una población construida de cero. La verificación visual en `MotorcycleChase` f106 contra f1887
enseña el mecanismo: con el objetivo fuera de plano la caja **ocupa el fotograma entero**, 13 veces su
área, mientras `conf` sigue en 0.460, por encima de `tau_lo`. Los tres contras, en la nota: es un AUC
de canal y **no** una puerta (aviso vivo de la nota 32), la geometría sola no gana, y el canal **no
existe en los primeros 30 fotogramas**, que es donde vive el problema de la Parte V.
Su lectura como AUC de canal se sostiene, pero **como puerta la geometría no añade nada sobre el
coseno**: lo mide la nota 46 (+0.002, p Holm 7.8e-01).

### 44. La puerta nueva decide mejor, pero no lo bastante para el listón — [`notes/44-la-puerta-nueva-decide-mejor-pero-no-lo-bastante-para-el-liston.md`](notes/44-la-puerta-nueva-decide-mejor-pero-no-lo-bastante-para-el-liston.md) · 0.00 h

Traducción del AUC de la nota 43 a decisión: `s_nuevo` = `z(conf_cos) + z(deform)` con media y
desviación de UAV123, misma receta de percentiles 10/95 que la banda desplegada, congelado sobre las
27 de TLP. El efecto sobrevive —`acc_bal` mediano +0.092 a favor de la puerta nueva, ganando en 19 de
26, decidiendo un 5% **más** de fotogramas, y por columnas 0.668 a 0.720 con `acc_abs` de 0.856 a
1.000— pero **p Holm 9.3e-02 no pasa el 0.05** de la familia de 2, así que el veredicto mecánico es
**intermedio**, no positivo. Es la primera vez en el barrido que un canal mejor produce una regla
mejor; lo que falta es potencia, no efecto. Contras: fallo de proceso 12 (el §2 y el §5 del
pre-registro eran incompatibles y la resolución se eligió después de ver fallar el autocomprobante),
`acc_abs` 1.000 es un artefacto de mediana con pocos ausentes por secuencia, y el canal no existe en
los primeros 30 fotogramas. Verificación visual en `KinBall3`: con la pelota fuera de plano la caja
se encoge 40 veces contra el borde mientras `conf` marca 0.638, muy por encima de `tau_lo`.
El mecanismo que su §7 propone (la ganancia crece con la proporción de ausentes) queda **desmentido** por el §4 de la nota 45.

### 45. Las constantes transfieren al otro brazo, y el mecanismo que propuse no era — [`notes/45-las-constantes-transfieren-al-otro-brazo-y-el-mecanismo-que-propuse-no-era.md`](notes/45-las-constantes-transfieren-al-otro-brazo-y-el-mecanismo-que-propuse-no-era.md) · 0.00 h

Los cuatro z y las dos bandas de la nota 44, calibrados en `asym_b`/UAV123 y aplicados **congelados**
al brazo `asym_s` sobre las 27 de TLP: `acc_bal` 0.598 a 0.766 por columna, contraste pareado +0.120
ganando en 19 de 27, p Holm 2.2e-02, cobertura +0.031. Las cuatro condiciones del listón — **primer
veredicto positivo del arco**, y en la versión dura de la pregunta (transferencia entre brazos sin
recalibrar), porque `asym_s` no existe en el conjunto de calibración y el pre-registro se enmendó por
escrito antes de correr. Contras: **no es evidencia independiente** (mismas 27 secuencias, mismos
pesos) y parte del +0.120 es que la banda de `conf` decide **peor** en este brazo (R0 0.668 a 0.598).
Dos hechos que la nota deja fijados: la n **no puede crecer** —sólo 27 de las 48 secuencias de TLP
tienen fotogramas ausentes y en UAV123 las 33 son todas, así que el techo de potencia es del conjunto,
no del presupuesto— y el mecanismo propuesto en el §7 de la nota 44 (la ganancia crece con la
proporción de ausentes) **se midió y no es**: rho −0.056, p 7.8e-01.
El positivo sigue en pie tal como está enunciado, pero la nota 46 cambia **a qué se atribuye**: el
aporte de la geometría por encima del coseno es +0.002.

### 46. La geometría no hace falta: basta el coseno — [`notes/46-la-geometria-no-hace-falta-basta-el-coseno.md`](notes/46-la-geometria-no-hace-falta-basta-el-coseno.md) · 0.00 h

Ablación pre-registrada de la puerta: las notas 44 y 45 midieron `s_nuevo` contra `conf`, nunca
contra el coseno solo. Con las mismas constantes congeladas y los mismos fotogramas, cuatro reglas —
R0 (`conf`), RC (`z(conf_cos)`), RD (`z(deform)`), RN (la suma). **V1 = `acc_bal(RN)` − `acc_bal(RC)`
sale +0.002, ganando 13 de 26, p Holm 7.8e-01: el canal geométrico no aporta nada por encima del
coseno.** V2 (`RC` − `R0`) +0.066 pero q 3.8e-01, intermedio. La verificación visual da el mecanismo:
en `Billiards2` la deformación hunde igual un fotograma ausente (f609, RD −7.8) y uno presente
(f812, RD −9.2), o sea es un detector de anomalía sin señal de presencia y sus errores se cancelan.
Contras: es un nulo acotado con n 26 que no puede crecer, y RC se queda sin `acc_bal` en más
secuencias que RN. Corrige la atribución de las notas 43 a 45 — la ganancia sobre `conf` es
compatible con venir entera del coseno. Lo desplegable pasa a ser una puerta sobre `z(conf_cos)`,
que además existe desde el primer fotograma.
Su §7 propone un canal geométrico **con signo** como lo que falta; la nota 47 lo mide y **empeora**
la regla (−0.250 y −0.281, q < 1e-4).

### 47. El signo sí separa los dos fotogramas, y aun así la regla se hunde — [`notes/47-el-signo-si-separa-los-dos-fotogramas-y-aun-asi-la-regla-se-hunde.md`](notes/47-el-signo-si-separa-los-dos-fotogramas-y-aun-asi-la-regla-se-hunde.md) · 0.00 h

La nota 46 dejó escrito que al canal geométrico le faltaba el signo. Se mide: `g_sig` =
`log(area/mediana)` sin valor absoluto, misma receta, mismas constantes. **U1 (`RS` contra `RC`)
−0.250 con q 5.2e-05 y U3 (`RG` contra `RD`) −0.281 perdiendo en 26 de 26**: el signo no rescata la
geometría, la empeora, con el efecto más grande y la p más pequeña del arco. El mecanismo está en el
umbral, no en el canal: `tau_hi` de RG sale **+4.615** porque el percentil 95 sobre los ausentes se
lo lleva la cola de hinchazón, y la regla acaba decidiendo el 10% de los fotogramas (RS el 5.5%), con
`acc_bal` mediana clavada en 0.500. La verificación visual va **a favor** de la hipótesis a nivel de
fotograma y en contra a nivel de regla: en `Billiards2`, `g_sig` +5.042 en el ausente contra −5.880
en el presente, donde el canal sin signo daba −7.8 y −9.2. Corrige el §7 de la nota 46. Deja un
residuo barato y concreto: medir `auc_pres(g_sig)` para separar "el canal no informa" de "la receta
no le vale". Descriptivo aparte (U2): RC se queda sin `acc_bal` en 9 de 87 secuencias contra 1 de RN
— el pero de recomendar el coseno solo, ahora contado.

### 48. El canal informa, la receta no le vale, y la orientación cambia de secuencia — [`notes/48-el-canal-informa-la-receta-no-le-vale-y-la-orientacion-cambia-de-secuencia.md`](notes/48-el-canal-informa-la-receta-no-le-vale-y-la-orientacion-cambia-de-secuencia.md) · 0.00 h

Las notas 46 y 47 medían el canal geométrico **envuelto** en la banda 10/95. Aquí se mide el canal
desnudo, con AUC de presencia y sin umbrales, y las dos preguntas que el arco venía mezclando se
separan. **X2: el canal con signo informa (+0.096 de `abs(auc−0.5)`, q 3.0e-08). X1: informa el
triple menos que el mismo canal sin signo (−0.149, q 3.0e-05).** El descriptivo da el mecanismo: en
**17 de 27 secuencias `auc(g_sig)` cae por debajo de 0.5**, o sea la orientación del canal firmado se
invierte de una secuencia a otra —en unas el fallo típico es hincharse, en otras colapsar— y ninguna
constante global puede aprovecharla; el valor absoluto es justo lo que lo arregla. Reconcilia las
notas 43, 46 y 47 sin tocar ninguna medida: la geometría lleva señal de **anomalía**, no de
**dirección**. Niveles en TLP `asym_b`: `conf_cos` 0.325 de `abs(auc−0.5)`, `deform` 0.306, `conf`
0.181, `g_sig` 0.096. Lo desplegable no cambia (puerta sobre `z(conf_cos)`); el residuo sí: ya no es
"más canales" sino **otra forma de puerta**, y el candidato que señalan estos números es un umbral
relativo a la propia secuencia, que ya no sería reanálisis. Sin verificación visual de esta tanda.

### 49. El nivel del canal era señal, no estorbo — [`notes/49-el-nivel-del-canal-era-senal-no-estorbo.md`](notes/49-el-nivel-del-canal-era-senal-no-estorbo.md) · 0.00 h

El residuo que dejaba la nota 48 —una puerta que no sea una constante global— en su versión causal y
desplegable: centrar cada canal por su mediana sobre los **primeros 100 fotogramas contestados** del
clip (la ventana previa al prompt, que es la premisa de la Parte V) y excluir esos 100 de la
evaluación. **No arregla la puerta: la rompe.** Y2 (geometría centrada contra sin centrar) da
**−0.241 con q 2.6e-06, perdiendo en 25 de 27**; Y1 (coseno) queda **descriptiva por regla 5**, con n
caída de 27 a 21 justo porque la regla centrada deja de decidir una clase entera en 5 secuencias
contra 1 de la sin centrar. `decidido` baja de 0.335 a 0.201 y de 0.253 a 0.103, y `acc_bal` se hunde
a 0.500. El mecanismo lo da un descriptivo: **0 de 27** secuencias tienen la calibración contaminada,
o sea el desplazamiento que se resta es el nivel del canal **con el objetivo presente**, y ese nivel
era señal — la banda global cobraba también la diferencia **entre** secuencias, no sólo la de dentro
de cada una. Matiza el §8 de la nota 48 sin contradecir su tabla. Tres de cuatro estimaciones
falladas. Lo desplegable sigue igual tras cuatro tandas: puerta sobre `z(conf_cos)` con banda global.
Sin verificación visual de esta tanda.

### 50. En vuelo no hay etiquetas, y la ventana previa casi no tiene ausencias — [`notes/50-en-vuelo-no-hay-etiquetas-y-la-ventana-previa-casi-no-tiene-ausencias.md`](notes/50-en-vuelo-no-hay-etiquetas-y-la-ventana-previa-casi-no-tiene-ausencias.md) · 0.00 h

La otra mitad del "umbral relativo" que la nota 49 dejó abierta: no recentrar el canal, sino **fijar
la banda entera por secuencia**. Con la restricción que manda sobre el diseño y que el arco no había
escrito nunca — **en vuelo no hay etiquetas**, así que la banda sólo puede salir de percentiles de la
ventana previa sin clases (10 y 90 sobre los 100 primeros fotogramas contestados). **Pierden las
dos: W1 −0.079 (q 6.6e-04) y W2 −0.088 (q 1.3e-02).** El mecanismo es el contrario al de las notas 47
y 49: aquí la regla **decide de más** (0.780 contra 0.335) y acierta como una moneda, porque el
`tau_lo` mediano por secuencia sale +0.325 contra −1.114 del global — la ventana previa es casi toda
presente, luego su percentil 10 es el borde bajo de los presentes y no el corte entre clases. De ahí
el número más transferible del barrido: **sólo 2 de 27 secuencias (`Jet5`, `Sam`) tienen 5 o más
ausentes entre los 100 primeros**, o sea que en las otras 25 una banda por secuencia **supervisada**
no sería construible ni con etiquetas. La banda global no gana por ser global, gana por ser lo único
calibrado sobre ausencias. La familia "otra forma de puerta" cierra con tres negativos y lo
desplegable sigue igual desde la nota 46. Sin verificación visual de esta tanda.

### 51. El clamp de la caja no mueve la mediana, y hunde la cola — [`notes/51-el-clamp-de-la-caja-no-mueve-la-mediana-y-hunde-la-cola.md`](notes/51-el-clamp-de-la-caja-no-mueve-la-mediana-y-hunde-la-cola.md) · 0.31 h

Primera tanda de dispositivo desde la nota 17. Se corre por fin `AsymClampArm` —el brazo que el autor
escribió tras ver en el panel de CARLA una caja pasar de 45x55 a 265x225 px sobre asfalto vacío, y
que nunca se había medido—, acotando el lado de la caja a **[0.5x, 2x]** del lado del fotograma 0
sobre las mismas 33 secuencias de UAV123 donde `asym_b` ya estaba medido. **Los dos contrastes salen
nulos: C1 −0.001 de AUC y C2 −0.000 de `mean_iou`** (q 2.1e-01, 13 de 33 a favor), con `ms` p50 a
+0.1%. Pero la media es −0.040 y −0.045: el clamp no mueve casi ninguna secuencia y hunde tres
(`person19_3` −0.432, `group3_2` −0.302, `uav2` −0.284). **Muerde entre el 14 y el 17% de los
fotogramas**, contra el "menos del 5%" estimado — la escala del mundo casi no cambia en UAV123, la de
la caja del seguidor sí. Lo que sí hace, por construcción y medido: **corta la cola de `g_sig` en
ausentes**, máximo global de +7.522 a +2.796. Con verificación visual: en el fotograma 1047 de
`person19_3`, GT y `asym_b` están sobre la persona y `asym_clamp` está en la esquina del fotograma.
Lectura: defensa contra la cola, no mejora de la media; la pregunta que lo motivó (CARLA, lazo
cerrado) sigue sin contestar.

### 52. Cortar la cola no cuesta canal — [`notes/52-cortar-la-cola-no-cuesta-canal-la-separacion-no-vivia-alli.md`](notes/52-cortar-la-cola-no-cuesta-canal-la-separacion-no-vivia-alli.md) · 0.00 h

Reanálisis de los JSON de la nota 51 para cobrar la sospecha que dejaba abierta: si el clamp corta la
cola de `g_sig` en ausentes, y la nota 47 identificó esa cola como lo que fija `tau_hi` de RG,
¿cuesta canal de presencia? **No: G1 +0.001 y G2 −0.001 de `auc_pres`, los dos nulos** (q 3.2e-01 y
2.8e-01, n 33), medido sin bandas y sin ajuste porque `asym_clamp` sólo existe en UAV123 y cualquier
banda ajustada allí favorecería a un brazo. El mecanismo es que la ROC es un estadístico de **orden**
y la cola era el **valor extremo**: da igual que un ausente esté 7.5 o 2.8 por encima mientras siga
por encima. La media discrepa otra vez de la mediana (+0.044 y −0.048): el clamp redistribuye el
canal entre secuencias — `uav2` gana 0.35 de `auc_pres` mientras pierde 0.284 de AUC de caja. Falló
la predicción arriesgada (esperaba G1 negativo) por tratar un estadístico de orden como si fuera de
valor. Sin verificación visual de esta tanda.

### 53. El modelo no nota el clamp, salvo donde lo pierde todo — [`notes/53-el-modelo-no-nota-el-clamp-salvo-donde-lo-pierde-todo.md`](notes/53-el-modelo-no-nota-el-clamp-salvo-donde-lo-pierde-todo.md) · 0.00 h

Tercera y última mirada al clamp, ahora por lo que **el modelo ve**: `conf` y `conf_cos`, los dos
canales que el dispositivo ya escribe, sobre las mismas 33 secuencias pareadas. **H1 −0.001 y H2
+0.000 de `auc_pres`, nulos** (q 6.2e-01), y el nivel mediano en fotogramas presentes cambia
**+0.0000** en los dos canales pese a que el clamp muerde el 14-17% de los fotogramas: recortar el
lado no reencuadra la ventana. El efecto vive entero en la cola — en `person19_3` el nivel de
`conf_cos` en presentes se desploma de 0.520 a 0.058, la firma de una pérdida y no de un recorte,
coherente con la imagen del §5 de la nota 51. Patrón de las tres notas: el clamp o no hace nada, o
descarrila la secuencia entera. Recomendación para la Parte VI: si entra, entra con salvaguarda de
descarrilamiento, y los canales para detectarlo siguen funcionando con el clamp puesto. Sin
verificación visual de esta tanda.

### 54. El canal sí ve el descarrilamiento que causa el clamp — [`notes/54-el-canal-si-ve-el-descarrilamiento-que-causa-el-clamp.md`](notes/54-el-canal-si-ve-el-descarrilamiento-que-causa-el-clamp.md) · 0.00 h

La nota 53 recomendaba vigilar el clamp con los canales sin haberlo medido; esto lo mide por
fotograma. Etiqueta específica del clamp — el brazo acotado ha perdido el objetivo (IoU < 0.1) en un
fotograma que el libre resuelve (IoU >= 0.5) — sobre 19 745 sanos y 2 123 descarrilados (y 498 al
revés, donde el clamp gana). **`conf_cos` separa con 0.963 de AUC mediano y `conf` con 0.821**, con
el nivel del coseno cayendo de 0.645 a **0.104**: lo que el clamp rompe es justo lo que el canal más
barato detecta, porque un descarrilamiento es la ventana centrada en otra cosa y el coseno compara
contra la plantilla del fotograma 0. **Toda la tabla es descriptiva: n = 12 secuencias**, y la
etiqueta usa GT, así que mide que la señal existe, no que una puerta sin GT la explote. Sin
verificación visual de esta tanda.

### 55. El umbral transfiere; el rendimiento, no — [`notes/55-el-umbral-transfiere-el-rendimiento-no.md`](notes/55-el-umbral-transfiere-el-rendimiento-no.md) · 0.00 h

La nota 54 midió que la señal existe; ésta le pone número. Umbral de `conf_cos` elegido **dejando
fuera la secuencia** (ninguna ve su propio corte), etiqueta congelada de la nota 54. El corte es
notablemente estable —**0.300 a 0.318** en doce ajustes, aunque se quite `person19_3` con sus 921
descarrilados— y el rendimiento no: medianas de 0.981 de recuperación y 0.050 de falsa alarma contra
medias de 0.710 y 0.206, con `bird1_3` en 0.898 de falsa alarma y `uav1_1` en 0.034 de recuperación.
Seis de doce secuencias quedan mal servidas. Los dos veredictos salen "a medias" por falta de
significación, no por la mediana. **Descriptiva entera: n = 12.** Corrige el tono del §8 de la nota
54: el clamp es vigilable por secuencia, no todavía con un número. Sin verificación visual.

### 56. Normalizar el coseno aplana los extremos y cuesta la mitad de la recuperación — [`notes/56-normalizar-el-coseno-aplana-los-extremos-y-cuesta-la-mitad-de-la-recuperacion.md`](notes/56-normalizar-el-coseno-aplana-los-extremos-y-cuesta-la-mitad-de-la-recuperacion.md) · 0.00 h

La nota 55 propuso normalizar `conf_cos` por su nivel reciente; esto lo mide y sale **en contra**.
`rel` = coseno partido por la mediana de los 30 anteriores, misma etiqueta y mismo umbral dejado
fuera de la secuencia: **N1 −0.350 de recuperación** (intermedio) y **N2 +0.021 de falsa alarma** (no
cambia), con 7 de 10 secuencias mal servidas contra 6 de 10 del crudo. Lo que sí hace es aplanar los
extremos —falsa alarma media 0.241 a 0.156, `bird1_3` de 0.898 a 0.309, y las dos secuencias sin
recuperación suben de 0.03-0.05 a 0.21-0.29— a cambio de hundir la recuperación donde funcionaba.
Mecanismo: la mediana de 30 **persigue** al canal, así que `rel` detecta el instante de romperse y no
el estado de roto, y la etiqueta marca todos los fotogramas rotos. **Descriptiva entera: n = 10.**
Cuatro predicciones, cuatro falladas. Sin verificación visual.

### 57. La puerta doble no suma: sólo dispara más — [`notes/57-la-puerta-doble-no-suma-solo-dispara-mas.md`](notes/57-la-puerta-doble-no-suma-solo-dispara-mas.md) · 0.00 h

Último atajo del arco del clamp: disparar si el coseno crudo **o** el normalizado bajan de su umbral,
los dos elegidos fuera de la secuencia. **O1 +0.000 de recuperación y O2 +0.019 de falsa alarma**
(q 0.031, pero por debajo del 0.05 que la regla congelada exige para no llamarlo "no cambia"), y las
mal servidas se quedan en 7 de 10 en los tres canales. La complementariedad que la nota 56 sugería
**existe y está mal repartida**: `person7_1` sube de 0.082 a 0.303 de recuperación y `uav1_1` de
0.069 a 0.241, o sea justo donde el crudo ya era inútil, y en las otras ocho `rel` sólo añade falsas
alarmas. Una disyunción no elige, sólo añade; lo que la tabla pide es un selector por secuencia, que
un sistema en línea no tiene. **Descriptiva entera: n = 10.** Cierra el arco: cuatro notas, ninguna
puerta. Sin verificación visual.

### 58. La palanca más ortogonal disponible es la plantilla — [`notes/58-la-palanca-mas-ortogonal-disponible-es-la-plantilla.md`](notes/58-la-palanca-mas-ortogonal-disponible-es-la-plantilla.md) · 0.00 h

Inventario de ejes sobre las 57 notas, sin números nuevos, en el formato de la nota 18. El barrido
ha movido ocho ejes (modelo, ventana, resolución, ritmo, dtype, canal de presencia, clamp de caja,
re-detección) y **25 de las 57 notas empujan uno solo**, E6, porque era el barato: reanálisis a 0 h.
Quedan tres sin tocar: **E9 plantilla/memoria**, E10 multi-hipótesis, E11 fuente no visual. Criterio
escrito antes de aplicarlo: ortogonal = no mueve ninguna perilla ya medida **y** su modo de fallo no
lo explica ya otro eje; disponible = medible con UAV123 y los brazos que hay. **Gana E9.** E10
hereda el bloqueo de E6 (resolver entre top-k pide la señal de identidad que 25 notas no lograron
umbralizar); E11 es la más ortogonal de todas —cambia la fuente de información, no la perilla— pero
UAV123 no trae telemetría. E9 está congelada **por decisión declarada** (`device/trackers.py:889`,
plantilla del fotograma 0, y `AsymTrack.py:43` no la reasigna nunca), gobierna el fallo que la nota
36 midió (deriva a otro objeto), y cuesta lo que costó el clamp: una subclase de `AsymArm`, 33
secuencias, ~0.31 h estimadas. Confundido obligatorio de diseñar: `conf_cos` se mide contra la
plantilla del fotograma 0, así que la tanda debe separar canal congelado de plantilla actualizable o
invalida las notas 30 a 57. Elegida no es prometedora: el comentario del autor predice que salga
negativo, y esa predicción es justamente lo que no está medido. Sin verificación visual.
