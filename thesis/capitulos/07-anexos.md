## Anexos

### Anexo A. La reproducibilidad

Este anexo dice qué hace falta para repetir los experimentos, con qué programa se obtuvo cada resultado y qué no se puede repetir.

#### El entorno

El código, los informes de cada experimento y el catálogo de afirmaciones están en el repositorio del trabajo, `https://github.com/jfdg01/jetson`. El catálogo es `thesis/claims.json`. El ordenador con la RTX 3090 usa Python 3.12.10. Las versiones exactas de todos los paquetes están en `requirements-ft.lock.txt`. El [[code-7-1]] crea el entorno y pasa las pruebas automáticas. Necesita `uv` en `~/.local/bin`, y usa la versión de Python que tenga el sistema.

<!-- caption: Preparación del entorno en el ordenador con la RTX 3090. -->

```bash
make env-ft
make sync
make dev
make test
```

El servidor de CARLA 0.9.16 se descarga aparte. En la Jetson, PyTorch viene de un índice de paquetes compilados para JetPack, porque el índice habitual no ofrece una versión con CUDA para esta placa. El [[code-7-2]] fija la potencia y los relojes, y arranca el servidor del VLM, `llama-server`, compilado en la placa desde el *commit* `57fe1f0` de llama.cpp, con los parámetros de todas las medidas finales. El modelo se consulta con temperatura 0, sin reutilizar la memoria de la petición anterior y con 64 *tokens* de respuesta como máximo.

<!-- caption: Preparación de la Jetson antes de medir. Los dos archivos GGUF son el modelo y su parte visual. -->

```bash
sudo nvpmodel -m 0
sudo jetson_clocks
llama-server -m modelo-q8_0.gguf --mmproj mmproj-f16.gguf \
  -ngl 99 -c 4096 -np 1 --cache-ram 0 --no-cache-idle-slots
```

#### El programa de cada resultado

La [[tab-7-1]] relaciona los resultados principales con el programa que los produce. Las rutas parten de la raíz del repositorio. Cada carpeta de `experiments` tiene un `README.md` con las órdenes completas, sus opciones y sus resultados.

<!-- caption: Programa que produce cada resultado principal. -->

| Resultado | Sección | Programa |
|---|---|---|
| Ajuste fino del VLM | 5.2 | `grounding/train/trainer.py` |
| Exportación a GGUF | 5.2 | `grounding/export/to_gguf.py` |
| Acierto en la Jetson | 5.2 | `grounding/eval/run.py` |
| Recorte en la Jetson | 5.3 | `experiments/2026-07-21-roi-ondevice/run_r14.py` |
| En frío frente a la caja verdadera | 5.4 | `experiments/2026-07-23-e18-n25-replication/run_e18_n25.py` |
| En caliente frente a en frío | 5.5 | `experiments/2026-07-04-warm-start-generalization/run_matrix.py` |
| Seguimiento de 24 s | 5.5 | `experiments/2026-07-19-carry-horizon/carry_horizon_p515.py` |
| Dos objetos, con rescate | 5.5 | `experiments/2026-07-20-late-entry-rescue/rescue_p519.py` |
| Vuelo simulado | 5.6 | `runners/run_p62_matrix.py` |
| Consumo del seguimiento | 5.6 | `experiments/2026-07-25-maintain-cost/run_p66.py` |
| Pruebas estadísticas | Anexo B | `thesis/run_stats.py` |

#### Las secuencias de UAV123

La [[tab-7-2]] da las 25 secuencias de las secciones 5.4 y 5.5 con la frase que recibe el modelo. Las cuatro que acaban en `_s` son del simulador del propio conjunto, y no vídeos reales. UAV123 [@mueller2016uav123] y RefDrone [@refdrone] se descargan de las páginas de sus autores. Las cajas anotadas del segundo objeto están en `experiments/2026-07-20-n25-select/scenes_p518.json`.

<!-- caption: Las 25 secuencias de UAV123 y su frase. -->

| Frase | Secuencias | Número |
|---|---|---|
| «the car» | car3, car7, car9, car10, car14, car17, car18, car1_s, car3_s, car4_s | 10 |
| «the person» | person1, person6, person10, person13, person15, person18, person20, person1_s | 8 |
| «the wakeboarder» | wakeboard2, wakeboard3, wakeboard6, wakeboard8 | 4 |
| «the boat» | boat2, boat3 | 2 |
| «the cyclist» | bike1 | 1 |

#### Lo que no se puede repetir

- **Los modelos ajustados no están publicados.** El entrenamiento se puede repetir, pero no da los mismos pesos bit a bit. Un modelo nuevo puede cambiar algunos aciertos.
- **Los datos más pesados no están en el repositorio.** Son los vídeos, las imágenes y los pesos. El repositorio guarda la configuración y los resultados de la mayoría de las ejecuciones. Faltan los de los 50 vuelos de la sección 5.6 y los del tiempo de SAM2 con TensorRT, que solo están en el ordenador del autor. Sin ellos, la comparación entre 23 y 2 vuelos no se puede recalcular desde el repositorio.
- **Los tiempos dependen de la máquina.** Las latencias, el consumo y los ritmos solo se pueden comprobar con una placa igual, a 15 W y con los relojes fijados.
- **Las pruebas contra el reloj varían.** Entre dos ejecuciones cambia la imagen que está disponible cuando un modelo termina, y con ella puede cambiar el resultado.

<style>
table:has(.registro) { break-inside: auto; font-size: 8.5pt; }
table:has(.registro) tr { break-inside: avoid; }
table:has(.registro) td, table:has(.registro) th { padding: 3px 5px; white-space: nowrap; }
table:has(.registro) code { font-size: 7pt; padding: 0; background: none; }
table:has(.registro) td:first-child, table:has(.registro) td:first-child code { white-space: normal; }
</style>

### Anexo B. El registro estadístico completo

Las 77 afirmaciones del catálogo, también las retiradas, están en seis tablas, una por Parte: [[tab-7-3]], [[tab-7-4]], [[tab-7-5]], [[tab-7-6]], [[tab-7-7]] y [[tab-7-8]]. La sección 4.7 explica las pruebas y la corrección de Holm. Se leen así:

- **Afirmación.** Es una descripción corta, con el identificador que tiene en el catálogo. Allí están el diseño, los recuentos y las reservas de cada una. Los intentos fallidos y los defectos conocidos aparecen con sus números originales.
- **Máquina.** «Las dos» indica que unas piezas se ejecutaron en la Jetson y otras en la RTX 3090.
- **Casos (*n* ef.).** Es el número de filas de datos y, entre paréntesis, el de casos independientes con el que se hace la prueba.
- **Prueba.** «Intervalo» y «descriptiva» no llevan valor de *p*, porque no comparan. «Ninguna» indica que no quedan datos por caso con los que hacer la prueba. Una prueba de McNemar sin *p* no tiene ningún par discordante.
- ***p* y Holm.** Se da el valor sin corregir, el corregido dentro de su Parte y el corregido en toda la tesis. La negrita marca los menores de 0,05 dentro de su Parte. El signo † marca las pruebas en las que ningún resultado posible habría sido significativo.

Una *p* mayor de 0,05 no demuestra que dos condiciones sean iguales. Los «mínimos» son los criterios fijados en cada experimento. Cuando la prueba usa menos casos independientes que filas, los aciertos se reducen en la misma proporción.

<!-- caption: Afirmaciones de la primera Parte. -->

| <span class="registro">Afirmación</span> | Máquina | Casos (n ef.) | Prueba | p | Holm, Parte | Holm, tesis |
|---|---|---|---|---|---|---|
| SmolVLM sin ajuste no localiza en imágenes aéreas: 0 de 50.<br>`P1-S1.2-zeroshot-smolvlm` | Jetson | 50 (47) | intervalo | — | — | — |
| El primer ajuste fino acierta 2 de 200, frente a un mínimo del 30 %.<br>`P1-S2.1-stage2-mode-collapse` | las dos | 200 (200) | binomial | 1 | 1 | 1 |
| La exportación a Q8_0 baja el acierto de 85 a 55 de 100.<br>`P1-S3.3-export-parity-catastrophe` | las dos | 100 (100) | McNemar | 1,3·10⁻⁴ | **5,4·10⁻⁴** | 0,0048 |
| F16 y Q8_0 no se distinguen: 62 y 55 de 100.<br>`P1-S3.3-quantisation-is-not-the-cost` | las dos | 100 (100) | McNemar | 0,248 | 0,743 | 1 |
| Un modelo ajustado con RefCOCO acierta 1 de 50 en imágenes aéreas.<br>`P1-S3.4-coco-to-aerial-domain-shift` | las dos | 50 (47) | intervalo | — | — | — |
| El tercer ajuste acierta 39 de 200, frente a un mínimo del 20 %.<br>`P1-S4.1-stage4-narrow-miss` | RTX 3090 | 200 (200) | binomial | 0,598 | 1 | 1 |
| El lazo de control sigue la posición verdadera en 3 de 3 vuelos simulados.<br>`P1-S1.3-phaseB-control-stack` | RTX 3090 | 3.597 (1) | intervalo | — | — | — |
| El lazo con el VLM: retirada, porque la cámara apuntaba al cielo.<br>`P1-S1.4-phaseC-vlm-closed-loop` | las dos | 0 (0) | ninguna | — | — | — |

<!-- caption: Afirmaciones de la segunda Parte. -->

| <span class="registro">Afirmación</span> | Máquina | Casos (n ef.) | Prueba | p | Holm, Parte | Holm, tesis |
|---|---|---|---|---|---|---|
| Qwen2-VL-2B sin ajuste acierta 15 de 100 en RefCOCO, y SmolVLM-500M, 0.<br>`P2-RQ0.3-spine-selection` | RTX 3090 | 100 (100) | intervalo | — | — | — |
| 439 de las 1.421 expresiones de validación señalan un solo objeto.<br>`P2-RQ1.1-dataset-well-posedness` | RTX 3090 | 1.421 (1.421) | descriptiva | — | — | — |
| Sin ajuste y a 1.024 píxeles, 133 de 439, frente a un mínimo del 20 %.<br>`P2-RQ2.1-resolution-ladder-1024` | RTX 3090 | 439 (316) | binomial | 7,8·10⁻⁶ | **1,6·10⁻⁵** | 3,1·10⁻⁴ |
| Con ajuste, 261 de 439, frente a un mínimo del 20 %.<br>`P2-RQ3.1-lora-aerial-gate` | RTX 3090 | 439 (316) | binomial | 3,7·10⁻⁵³ | **1,1·10⁻⁵²** | 1,7·10⁻⁵¹ |
| En la Jetson, 275 de 439, frente a un mínimo del 57,5 %.<br>`P2-RQ4.1-deploy-fidelity` | las dos | 439 (316) | binomial | 0,036 | **0,036** | 1 |

<!-- caption: Afirmaciones de la tercera Parte. -->

| <span class="registro">Afirmación</span> | Máquina | Casos (n ef.) | Prueba | p | Holm, Parte | Holm, tesis |
|---|---|---|---|---|---|---|
| Imagen completa: 63,1 % a 1.024 píxeles y 31,4 % a 512.<br>`P3-wholeframe-resolution-knee` | Jetson | 439 (316) | descriptiva | — | — | — |
| El recorte acierta 374 de 439, frente al 62,6 % de la imagen completa.<br>`P3-ROI-M2.0-512` | las dos | 439 (316) | binomial | 7,2·10⁻¹⁹ | **3,6·10⁻¹⁸** | 3,2·10⁻¹⁷ |
| En la Jetson, el recorte acierta 374 de 439, y la imagen completa, 277.<br>`P3-ROI-M2.0-512-ondevice` | Jetson | 439 (404) | McNemar | 6,4·10⁻¹⁸ | **2,6·10⁻¹⁷** | 2,7·10⁻¹⁶ |
| El VLM acierta 277 de 439, y OWLv2, 208.<br>`P3-R13-owlv2-vs-vlm` | Jetson | 439 (417) | McNemar | 2,2·10⁻⁹ | **6,6·10⁻⁹** | 9,3·10⁻⁸ |
| Con la caja desviada, el recorte acierta entre 326 y 367 de 439.<br>`P3-ROI-drift-robustness` | las dos | 439 (316) | descriptiva | — | — | — |
| La superresolución no mejora la interpolación: 337 y 344 de 429.<br>`P3-SR-swin2sr-accuracy` | RTX 3090 | 429 (412) | McNemar | 0,296 | 0,296 | 1 |
| Fracción media de imágenes acertadas por objeto con SAM2: 0,830 a 768 píxeles, y 0,849 a 1.024. La prueba compara en cuántos objetos gana cada tamaño.<br>`P3-carry-OP768-accuracy` | las dos | 186 (135) | McNemar | 0,030 | 0,060 | 0,991 |
| TensorRT sube SAM2 de 4,89 a 6,15 imágenes por segundo, a 768 píxeles y sin el VLM en marcha.<br>`P3-E1-TRT-fps` | Jetson | 1 (1) | descriptiva | — | — | — |
| Las máscaras con TensorRT y sin él coinciden (IoU de 1,000).<br>`P3-E1-TRT-mask-parity` | las dos | 100 (1) | descriptiva | — | — | — |
| Un *tracker* sin memoria de la apariencia confunde la identidad en un cruce.<br>`P3-T1-memoryless-baseline` | RTX 3090 | 2 (1) | descriptiva | — | — | — |
| La memoria de la apariencia evita esa confusión: retirada, sin datos.<br>`P3-T2-permanence-reid` | — | 2 (1) | ninguna | — | — | — |
| La memoria de la apariencia sube la cobertura: retirada, sin datos.<br>`P3-T3-closedloop-coverage` | — | 1 (1) | ninguna | — | — | — |
| El VLM responde cada 2,26 s a 512 píxeles.<br>`P3-T0a-anchor-cadence` | las dos | 8 (1) | descriptiva | — | — | — |
| Una actualización de ByteTrack tarda 0,143 ms.<br>`P3-T4a-tracker-cost` | las dos | 1.180 (1) | descriptiva | — | — | — |

<!-- caption: Afirmaciones de la cuarta Parte. -->

| <span class="registro">Afirmación</span> | Máquina | Casos (n ef.) | Prueba | p | Holm, Parte | Holm, tesis |
|---|---|---|---|---|---|---|
| En frío, 1 de 6 secuencias, y con la caja verdadera, 6 de 6.<br>`E18-cold-acquire-vs-warm-oracle` | las dos | 12 (6) | McNemar | 0,063 | 0,500 | 1 |
| En frío, 3 de 25 secuencias, y con la caja verdadera, 23 de 25.<br>`E18-cold-acquire-vs-warm-oracle-n25` | las dos | 25 (23) | McNemar | 4,0·10⁻⁵ | **3,6·10⁻⁴** | 0,0015 |
| En frío, 1 de 6, frente a un mínimo de 4 de 6.<br>`E18-A-vs-gate` | las dos | 12 (6) | binomial | 0,999† | 1 | 1 |
| El recorte indicado por el operador sube de 1 a 3 de 6.<br>`E20-operator-crop-hint` | las dos | 12 (6) | McNemar | 0,500 | 1 | 1 |
| Ese recorte baja la adquisición de 4,84 a 1,83 s (medianas).<br>`E20-acquire-latency` | las dos | 12 (6) | ninguna | — | — | — |
| Desplazar la caja con el movimiento medido sube de 1 a 2 de 6.<br>`E19-motion-compensated-acquire` | las dos | 12 (6) | McNemar | 1 | 1 | 1 |
| Buscar primero en una imagen pequeña da 1 de 6, y el recorte indicado, 3.<br>`E21-coarse-to-fine` | las dos | 12 (6) | McNemar | 0,500 | 1 | 1 |
| La zona propuesta por movimiento y color acierta 2 de 6.<br>`E22-cv-prior-phase0` | RTX 3090 | 6 (6) | binomial | 0,982† | 1 | 1 |
| Un recorte mayor da 1 de 6, y el indicado, 3.<br>`E23-tolerant-cells` | las dos | 12 (6) | McNemar | 0,500 | 1 | 1 |
| La comprobación del color en la máscara vuelve al coche correcto en 6 de 8.<br>`E16-relock-replication` | las dos | 8 (8) | binomial | 0,933† | 1 | 1 |
| Seguir en movimiento durante la readquisición: 0 de 10.<br>`E17-reground-chase` | las dos | 10 (1) | intervalo | — | — | — |
| La comprobación en la máscara rechaza el señuelo en 3 de 3.<br>`E14-identity-hole` | las dos | 4 (1) | intervalo | — | — | — |
| Un filtro de color sobre la caja no lo rechaza: 0 de 3.<br>`E13-colour-gate` | las dos | 3 (1) | intervalo | — | — | — |
| El cambio de objetivo por orden funciona en 3 de 3.<br>`E9-retarget-switch` | las dos | 3 (1) | intervalo | — | — | — |
| El seguimiento funciona a 2,5 m/s (3 de 3), y no a 3,0 (0 de 2).<br>`E10-fast-follow-ceiling` | las dos | 9 (4) | descriptiva | — | — | — |
| SAM2 a 1.024 píxeles procesa 2,69 imágenes por segundo.<br>`P4-R16-carry-rate-1024` | Jetson | 100 (1) | descriptiva | — | — | — |

<!-- caption: Afirmaciones de la quinta Parte. -->

| <span class="registro">Afirmación</span> | Máquina | Casos (n ef.) | Prueba | p | Holm, Parte | Holm, tesis |
|---|---|---|---|---|---|---|
| En caliente, 5 de 6 secuencias, y en frío, 1 de 6.<br>`P5.1-warm-vs-cold` | las dos | 12 (6) | McNemar | 0,125 | 1 | 1 |
| En caliente, 21 de 25 secuencias, y en frío, 5 de 25.<br>`P5.2a-warm-generalization` | las dos | 25 (24) | McNemar | 6,1·10⁻⁵ | **0,0013** | 0,0023 |
| No se observa relación entre la ventaja y la velocidad del objetivo (Spearman, −0,06).<br>`P5.2b-speed-sweep` | las dos | 25 (23) | ninguna | — | — | — |
| Elegir entre objetos con un VLM en la orden: 3 y 2 de 5.<br>`P5.3-multi-candidate-select` | las dos | 5 (4) | binomial | 0,973† | 1 | 1 |
| La misma elección con un recorte: 3 y 3 de 5.<br>`P5.4-crop-select` | las dos | 5 (4) | binomial | 0,973† | 1 | 1 |
| La misma elección con los objetos mantenidos: 4 y 3 de 5.<br>`P5.5-select-generalization` | las dos | 5 (3) | binomial | 0,896† | 1 | 1 |
| El generador da 12 de 12 escenas simuladas válidas.<br>`P5.9-kerbsafe-scenebank` | RTX 3090 | 16 (15) | intervalo | — | — | — |
| Entrega directa y volver a preguntar: 24 de 24 las dos.<br>`P5.10-simbank-select` | las dos | 24 (12) | McNemar | — | — | — |
| Con los umbrales nuevos, el banco pasa de 3 a 12 escenas válidas de 12.<br>`P5.12-bankv21-recal` | RTX 3090 | 12 (12) | Fisher | 3,4·10⁻⁴ | **0,0067** | 0,012 |
| En cruces, entrega directa 24 de 24, y volver a preguntar, 23.<br>`P5.13-dd-vs-rg-tie` | las dos | 24 (15) | McNemar | 1 | 1 | 1 |
| Pedir el objetivo con entrega directa en vídeo: 5 de 5.<br>`P5.14-wsel` | las dos | 5 (3) | binomial | 0,512† | 1 | 1 |
| Pedir el segundo objeto con entrega directa en vídeo: 4 de 5.<br>`P5.14-swap` | las dos | 5 (3) | binomial | 0,896† | 1 | 1 |
| Volver a preguntar no coincide con la entrega directa en 3 de 10.<br>`P5.14-shadow-rg-disagreement` | las dos | 12 (3) | McNemar | 1† | 1 | 1 |
| Desde la caja verdadera, SAM2 sin ayuda está sobre el objetivo a los 16 s en 24 de 25.<br>`P5.15-plain-carry-survival` | las dos | 25 (25) | binomial | 0,0029 | 0,055 | 0,099 |
| Con reanclaje, 22 de 25 a los 16 s, y sin él, 24.<br>`P5.15-maint-vs-plain` | las dos | 25 (25) | McNemar | 0,625 | 1 | 1 |
| Con los dos objetos encontrados por el sistema, pedir el objetivo: 4 de 5.<br>`P5.16-autodisc-wsel` | las dos | 5 (3) | binomial | 0,896† | 1 | 1 |
| Pedir el objetivo: 22 de 26.<br>`P5.18-n25-wsel` | las dos | 26 (15) | binomial | 0,398 | 1 | 1 |
| Pedir el segundo objeto: 17 de 26, frente a un mínimo de 20.<br>`P5.18-n25-swap` | las dos | 26 (16) | binomial | 0,973 | 1 | 1 |
| El rescate sube el segundo objeto de 17 a 20 de 26.<br>`P5.19-swap-late-entry-rescue` | las dos | 26 (15) | McNemar | 0,500 | 1 | 1 |
| El rescate no cambia el objetivo: 22 de 26 con él y sin él.<br>`P5.19-wsel-no-regression` | las dos | 26 (13) | McNemar | — | — | — |
| La entrega provisional del rescate acierta 2 de 4.<br>`P5.19-grace-precision` | las dos | 4 (4) | intervalo | — | — | — |
| Volver a preguntar habría acertado como máximo 38 de 48.<br>`P5.18-shadow-rg-ceiling` | RTX 3090 | 48 (25) | intervalo | — | — | — |
| Volver a preguntar habría acertado como máximo 42 de 50.<br>`P5.19-shadow-rg-ceiling` | RTX 3090 | 50 (23) | intervalo | — | — | — |
| Un SAM2 mayor no recupera ningún fallo: 41 de 52, frente a 42.<br>`P5.20-carry-capacity` | las dos | 52 (37) | McNemar | 1 | 1 | 1 |
| La repetición de la condición de control da lo mismo en 52 de 52.<br>`P5.20-replication-of-P5.19` | las dos | 52 (13) | McNemar | — | — | — |
| Entrega directa 56 de 56, y volver a preguntar, 55.<br>`P5.17-dd-vs-rg-tie-n56` | las dos | 56 (41) | McNemar | 1 | 1 | 1 |
| Mantener funciona en 13 de 14 escenas, y elegir, en 8.<br>`R-36-maintain-vs-select` | las dos | 14 (14) | McNemar | 0,063 | 1 | 1 |
| En la imagen de la orden, el VLM localiza el objetivo en 13 de 14, y el segundo objeto, en 12.<br>`R-38-REG-grounding-isolation` | las dos | 14 (14) | McNemar | 1 | 1 | 1 |
| El reanclaje con recorte da 26 de 34, y SAM2 sin ayuda, 28.<br>`P5.21-roi-carry` | las dos | 34 (34) | McNemar | 0,625 | 1 | 1 |

<!-- caption: Afirmaciones de la sexta Parte. -->

| <span class="registro">Afirmación</span> | Máquina | Casos (n ef.) | Prueba | p | Holm, Parte | Holm, tesis |
|---|---|---|---|---|---|---|
| El banco de vuelo pasa su comprobación.<br>`P6.0-flight-rig-gate` | RTX 3090 | 1 (1) | descriptiva | — | — | — |
| CARLA dibuja 48,1 imágenes por segundo con 40 vehículos.<br>`P6.1-carla-renderer` | RTX 3090 | 1 (1) | descriptiva | — | — | — |
| En vuelo simulado y con la caja inicial verdadera, 23 de 25 en caliente y 2 de 25 en frío.<br>`P6.2-DELIVERY-warm-vs-cold-closedloop` | RTX 3090 | 25 (25) | McNemar | 9,5·10⁻⁷ | **2,9·10⁻⁶** | 3,9·10⁻⁵ |
| Pilotar con la caja de SAM2 no cambia de forma apreciable su error.<br>`P6.2-COUPLING-warm-carry-coupled-vs-decoupled` | RTX 3090 | 25 (25) | Wilcoxon | 0,597 | 0,597 | 1 |
| Con SAM2 ya cargado, la entrega baja de 6,31 a 0,52 s.<br>`P6.7-HANDOFF-warm-vs-cold-bridge` | Jetson | 25 (25) | Wilcoxon | 1,2·10⁻⁵ | **2,5·10⁻⁵** | 4,8·10⁻⁴ |
