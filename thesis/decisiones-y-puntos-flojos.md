# Decisiones y puntos flojos del borrador

Lo que el autor mira antes de leer el borrador. Cada línea nombra su sección.

## Decisiones del autor

Fuente: grilling, 2026-12-27.

- El borrador sigue el índice de la EPSJ, sin esperar al tutor, con una sección de arquitectura y casos de uso.
- El borrador va en Markdown con `md-to-pdf`.

## Decisiones del agente

Cada una lleva su razón y la alternativa.

- 5.1: la energía por *token* es la de la placa entera, porque el dron alimenta la placa entera. La alternativa era restar el reposo.
- 5.1: el 1/50 aéreo se compara con el 55/100 del mismo GGUF, y no con el 82,5 % del modelo sin exportar, para no mezclar el dominio con la exportación.
- 5.1: el 19,5 % se cuenta como no superado, con su intervalo, que contiene el umbral. La alternativa era llamarlo un empate.
- 5.1: las cifras del lazo con la cámara al cielo no se citan, porque no miden al modelo. El fallo sí se cuenta.
- 5.1: `2026-06-15-toy-demo` queda fuera, porque no aporta un resultado.
- 5.1: la preparación de la imagen entra como hipótesis de la pérdida de exportación, porque ninguna prueba la aísla.
- 5.1 y 5.2: los intervalos de Wilson están recalculados. `claims.json` da otro extremo en 1/50 y en 39/200.
- 5.2: la pérdida de exportación no cuenta como criterio para elegir Qwen2-VL-2B, aunque el registro la da como motivo: son 1 o 2 ejemplos de 100.
- 5.2: los intervalos usan la *n* efectiva de 316 imágenes, y no los 439 ejemplos.
- 5.2: el paso de 19,5 % a 59,5 % no se atribuye a una causa. La alternativa era atribuirlo a la resolución.
- 5.2: la referencia de la caja fija (13/439) y el acierto sin los 27 ejemplos de secuencia compartida (258/412) son cálculos nuevos sobre datos del repo. Se añadieron porque el tribunal los pediría.
- 5.2: la exportación a la Jetson se cuenta como «no se aprecia una pérdida», y no como mejora ni como equivalencia.
- 5.3: el 85,2 % del recorte va junto a la respuesta trivial de la caja central (430/439), que lo supera. Es un cálculo nuevo sobre datos del repo. Sin él, la cifra parece un mérito del modelo. La alternativa era citarla solo como cota superior.
- 5.3: la utilidad del reanclaje se apoya en la prueba de deriva, comparada con la caja previa sin modelo, y no en el 85,2 %.
- 5.3: los dos experimentos retirados se nombran sin cifras, con su razón (R-31).
- 5.3: la demo del sistema y la de la interfaz quedan fuera, porque son cualitativas.
- 5.3: `P3-carry-OP768-accuracy` y `P3-E1-*` van en la 5.4, como dice el índice.
- 5.3: la imagen de la medida de cadencia es de 1.024×768, como dice el código. El README de `2026-06-18-t0-cadence` dice 640×480.
- 5.3: la cota de OWLv2 con diez propuestas es 390/439, la del sintagma con adjetivos. El 397/439 del registro junta las propuestas de los tres textos.
- 5.4: la cifra principal es la caja del VLM: 25 de 25 secuencias en la imagen enviada y 4 de 25 al llegar. Es un cálculo nuevo sobre los `results.json`. La alternativa era apoyarse solo en 3 frente a 23, que depende de dónde empieza SAM2.
- 5.4: el desglose de 21 secuencias grabadas y 4 de simulador (sufijo `_s`) es un cálculo nuevo, y va marcado como posterior.
- 5.4: la prueba `P5.2` da la misma comparación en otro instante del vídeo, y se cuenta en la 5.5.
- 5.4: el límite de velocidad es 2,5 m/s, y no 3,0 ni 3,5, porque la prueba con la orden tardía no sostiene los dos últimos.
- 5.4: E15 (tres ocultaciones) queda fuera, porque su propio control falló.
- 5.5: la Parte se abre con el arranque en caliente, y no con la anticipación, porque el sistema conoce el objetivo antes de la orden.
- 5.5: la selección entra como propuesta, con todas sus pruebas en una tabla. La alternativa era citar solo el 20 de 26.
- 5.5: el *p* = 0,031 de person13 se cuenta como retirado, porque su caja anotada está sobre el suelo vacío.
- 5.5: el 5 de 5 de `P5.14` no se da como un resultado, porque con 5 escenas nada llega a la significación.
- 5.5: el desglose de 21 secuencias grabadas y 4 de simulador es posterior, y el texto lo dice.
- 5.5: el fallo de la figura de la entrega es del banco sin rescate, y el texto lo dice.
- 5.6: el texto contradice al README de `2026-07-23-p62-delivery`, a `claims.json` y a `docs/decisions/part6-flight.md`. Dicen que en frío el objetivo no sale de la imagen (`cold_target_exits_frame=0`). El programa solo comprobaba que la caja verdadera existiera, y no que cayera dentro del cuadro. Con las cajas de `rows.json`, el objetivo está fuera en 22 de las 25 entregas. El veredicto (23 frente a 2) no cambia, y su explicación sí.
- 5.7: la discusión compara tres diseños en una tabla, y dice que las dos primeras filas comparten las 25 secuencias. La alternativa era sumar los casos, que daría una *n* falsa.
- 5.7: se defiende la dirección de la diferencia entre caliente y frío, y no su tamaño, porque la condición en frío es la más sencilla posible.
- 5.8: las amenazas van por tipos (estadística, interna, de las medidas y externa), con una tabla que dice a quién favorece cada una.
- 5.6: «0 pérdidas de pista» y `slave_err=0` no se citan, porque sus comprobaciones no podían fallar.
- 5.6: las medidas de consumo, resolución y memoria entran como medidas de ingeniería, porque están fuera de `claims.json`.
- 5.6: la búsqueda de candidatos con el recorte (`EXP-4`, `EXP-5` y `EXP-7`) queda fuera, porque no da un resultado: una no pasó su criterio, otra se detuvo y la última no se ejecutó.

## Decisiones por tomar

- 1.3 y 5.7: la frase que resume la tesis central, dentro de *maintain-and-deliver*.
- 2.3 y 5.4: si `2026-07-28-tracker-capacity-sweep` entra en los resultados. Las notas 29 en adelante están en la rama `experiment/cheap-family-span`, y ninguna está en `claims.json`.
- 4.8 o anexos: si `2026-07-14-autoresearch-run`, la carta de una ejecución desatendida, entra como método de trabajo.

## Datos que faltan

- 5.3: `P3-T2-permanence-reid` y `P3-T3-closedloop-coverage` no tienen datos.

## Puntos flojos

- 5.3: la permanencia, que da título a la Parte, no tiene un resultado defendible. La señal de la apariencia tampoco se midió.
- 5.3: el reanclaje no se midió con cajas reales de un *tracker*, y la deriva es una sola extracción aleatoria.
- 5.3: el lado mínimo de 384 píxeles no se volvió a probar en la placa. La demo usaba margen 4 sin ampliar, y el acierto se midió con margen 2 ampliado a 512 píxeles y sin mínimo.
- 5.3: el margen del recorte se eligió con los mismos 439 ejemplos que lo evalúan.
- 5.3: pregunta de defensa sin respuesta: cómo sabe el sistema en vuelo cuánto se ha desviado su caja, y por tanto cuándo reanclar.
- 5.3: el 11 % de elegir al azar entre las diez propuestas de OWLv2 es un cálculo nuevo sobre `raw/owlv2.jsonl`, sin el redondeo de coordenadas del registro.
- 5.3: la tabla de la cadencia no confirma los relojes fijados.
- 5.3: OWLv2 se usó sin ajuste, frente a un VLM ajustado con RefDrone.
- 5.4: SAM2 empieza en la imagen enviada en la primera prueba de UAV123, y en la de llegada, con la caja vieja, en la repetición con 25 secuencias, en el brazo frío de `P5.1` y `P5.2` y en el de `P6.2`. La cobertura del brazo frío sale perjudicada. Nadie midió las 25 con el inicio en la imagen enviada.
- 5.4: el límite de 6,15 imágenes por segundo es 2,3 veces mayor que el ritmo de la placa a 1.024 píxeles. La combinación de 1.024 con TensorRT está sin medir, y ningún registro dice por qué el programa no usa 768.
- 5.4: los modelos candidatos no se compararon con la misma *n* ni en la misma máquina. La caída de Qwen2.5-VL-3B con el recorte no tiene explicación.
- 5.4: los remedios de la latencia tienen *n* = 6, sin potencia para una mejora parcial.
- 5.4: el límite de velocidad sale de repeticiones casi iguales, y 2,5 m/s no se probó con la orden tardía ni con SAM2 en la placa.
- 5.4: el filtro de color se probó con un solo par de grises y sin cambios de luz.
- 5.4: `claims.json` agrupa car3 con car3_s y person1 con person1_s como trozos de un mismo vídeo, y los `_s` son de simulador. La *n* efectiva de 23 queda como un valor prudente.
- 5.4: pregunta de defensa sin respuesta: qué hace el sistema con una caja del VLM de tamaño plausible sobre otro objeto.
- 5.4: `claims.json` da para E16 un intervalo de Wilson de 0,36 a 0,89. El correcto, el del texto, es de 0,41 a 0,93.
- 5.4: los tiempos en la placa de Qwen2-VL-2B y Qwen2.5-VL-3B salen de campañas distintas. La de modelos medía 4.400 y 2.000 ms para el primero.
- 5.5: SAM2 trabaja sin límite de tiempo antes de la orden. La placa necesitaría unos 12 s de margen, y no 8.
- 5.5: las dos condiciones no puntúan las mismas imágenes, porque los 10 s de la fría empiezan en su propia entrega.
- 5.5: el rescate se evalúa con las escenas en las que se diseñó, y las 26 escenas salen de 13 vídeos. Agrupado por vídeo, pasa de 8 a 10 de 13.
- 5.5: la entrega directa compara frases letra por letra, y no hay una prueba con otra redacción de la orden.
- 5.5: la tercera escena que recupera el rescate cambió por el tiempo de respuesta, y no por el rescate, como dice `2026-07-20-carry-capacity`. Sin ella serían 19 de 26, por debajo del criterio. El README de `2026-07-20-late-entry-rescue` se la atribuye al rescate.
- 5.5: la nota de `R-38` en `claims.json` dice que comparte el banco con `R-36`. Coinciden 13 de las 14 escenas, y la otra es la retirada.
- 5.6: `claims.json` y los docs de la Parte VI siguen con el dato erróneo del objetivo en la imagen. Corregirlos queda fuera del encargo.
- 5.6: la condición en frío deja al dron inmóvil los 8 s previos. En dos escenas el objetivo ya no se ve al llegar la orden, y en frío solo se supera con el objetivo parado. Falta una condición intermedia: seguir al objetivo antes de la orden y entregar tarde.
- 5.6: pregunta de defensa: qué queda del 23 frente a 2 contra una condición en frío mejor, con el dron en movimiento o con SAM2 puesto al día sobre las imágenes guardadas. No hay datos.
- 5.6: el peso del consumo en un dron usa una potencia supuesta de 200 W, sin una referencia. El rango de 150 a 400 W de la campaña no tiene fuente comprobada.
- 5.6: **el simulador corrió unas 2,3 veces más rápido que el reloj en los 50 vuelos.** `carla_render.py` fija `fixed_delta_seconds` sin sincronizar, y la documentación de CARLA dice que así avanza tan rápido como puede. El objetivo fue a 5,1 m/s y no a 1,9–2,5. El texto lo cuenta, y estima el efecto con las posiciones guardadas: la caja vieja falla igual en 22 de 25, y el objetivo sale de la imagen en unas 18 y no en 22. El README, `claims.json` y los docs no lo saben. Repetir los vuelos con el paso variable lo cerraría.
- 5.6: un fallo en caliente (`warm_seed13`) es del banco, porque el objetivo nunca está en la imagen. El README lo atribuye a una caja verdadera que abarca la calzada, y esa caja es la del sistema.
- 5.7: preguntas de defensa: cuánto queda del 21 frente a 5 contra un frío que recorra las imágenes guardadas; qué resultado demuestra que la Jetson hace la tarea entera; y qué resultados eran confirmatorios.
- 5.6: 512 píxeles mantiene las mismas 32 secuencias que 640, y es más rápido. La elección de 640 descansa en el IoU mediano.
- 5.6: las 25 escenas son del mismo cruce de una sola ciudad simulada, a una sola altura.
- 5.6: los vuelos usaron 1.024 píxeles, y la configuración final usa 640 con TensorRT. Nadie voló con la configuración final.
- 5.6: el consumo se midió con PyTorch, y no con TensorRT, que es la configuración final.
- 5.6: el único vuelo con SAM2 en la Jetson tuvo una cobertura de 0,495, por debajo del mínimo de 0,5.
- 5.5: pregunta de defensa sin respuesta: de dónde sale la frase del objetivo antes de que el operador la diga.
- 5.1: la calidad de los cinco VLM es una inspección de tres imágenes.
- 5.1: el ancho de banda real de la memoria está sin medir, y la hipótesis de los bytes leídos en Gemma 4 también.
- 5.1: el umbral del primer ajuste tenía un objetivo del 30 % y un mínimo del 20 %, y el tercer intento tomó el mínimo.
- 5.1: la tabla de la exportación compara una elección del *token* más probable con un muestreo aleatorio.
- 5.1: pregunta de defensa sin respuesta: por qué el tercer ajuste empieza en el 12,5 % si el GGUF de partida acertaba 1 de 50.
- 5.2: la validación hizo también de prueba, y no hay un resultado en la partición de prueba de RefDrone.
- 5.2: el *p* = 0,036 de la exportación no resiste la corrección de Holm global.
- 5.2: no hay prueba pareada ni de equivalencia de la exportación, porque el acierto por ejemplo no se conservó.
- 5.2: Qwen2-VL-2B sin ajuste da un 24 % de respuestas legibles en RefCOCO y un 100 % en RefDrone a la misma resolución, sin explicación.
- 5.2: no se midió el acierto con expresiones de varios objetos.
- 5.2: 1.024 píxeles se eligió sin medir la latencia, y 1.280 daba 8,4 puntos más. La 5.3 da el coste en la placa.
- Título: es provisional.
- Formato: falta la carátula de la EPSJ, y la fuente y el interlineado son los de `md-to-pdf`, y no Arial 12 a 1,5.
- Anexos: la herramienta los numera como capítulo 7, y no como A y B.
- Declaración de IA: dice que el autor revisó y editó todo el texto. Es cierta solo después de la lectura del autor.
- 4.8: el cuaderno de `2026-07-23-p62-delivery` entró en git a las 04:25 del 24 de julio, después de los vuelos. Su fecha de cierre previa (`2026-07-23T23:05Z`) no la demuestra el control de versiones. El texto lo dice.

## Correcciones pendientes de los capítulos 2 y 4

El capítulo 2 no ha pasado ninguna revisión. El capítulo 4 no superó la primera del tribunal, y le falta aplicar esto, tras contrastarlo:

- **El ritmo de SAM2.** 6,15 imágenes por segundo es el de la placa a 768 píxeles con TensorRT. Los vídeos de las Partes IV y V usaron 1.024 sin TensorRT, donde la placa da 2,69: el resultado es optimista. Faltan los tamaños de entrada por Parte, y decir que la configuración final no se probó en vuelo.
- **Los criterios previos.** La frase «Los criterios de éxito estaban escritos desde antes» vale para la mayoría, y no para las 12 afirmaciones sin criterio.
- **Los simuladores.** Falta el programa propio de la Parte IV y Gazebo (8.14.0) en la V. La cámara al cielo fue un fallo del banco con Gazebo, y no del actual con CARLA.
- **El objetivo se conoce antes de la orden.** La sección 4.1 debe decir que se mide el valor de tener la caja, y no el de adivinar la petición.
- **Las seis Partes.** Falta una tabla al inicio: pregunta, sección, máquina y seguidor.
- **El tamaño del modelo.** Falta sumar el codificador de imagen, 1,33 GB en F16.
- **Los 439 ejemplos.** Sirvieron para diseñar y para el resultado final.
- **La caja compartida.** La escribe SAM2, al ritmo de SAM2, y no el VLM. El control la lee a 20 Hz.
- **La latencia.** Falta la mediana de 4,3 s con su condición, y la remisión a su tabla.
- **SAM2 en las dos máquinas.** «Cajas casi iguales» sale de un solo vuelo: IoU mediano de 0,96 en 52 pasos.
- **El controlador.** Faltan la ganancia y el máximo: 0,02 y 3 m/s, y 0,05 y 4 m/s en P6.2.
- **Las pruebas.** McNemar es bilateral, y la binomial es unilateral (`binomial_gate_test`, `greater`). Faltan las citas de McNemar, Wilson, Wilcoxon y Holm, ya en `refs.bib`, y la cuenta: 77 afirmaciones, 45 con *p*.
- **Las dos familias de Holm.** 12 significativas por Parte y 11 en la tesis entera; cambia `P2-RQ4.1-deploy-fidelity`.
- **El umbral de 0,25.** Es una decisión de diseño: no se midió qué IoU inicial necesita SAM2.
- **Las definiciones.** Faltan «adquisición», LoRA, SAM2, F1, la dispersión de centros y las ventanas de cobertura (10 s en UAV123, 12 s en los vuelos). *Carry* y «mantener» necesitan un solo nombre.
- **El recorte.** «Las métricas que no se usan» cabe en una frase.
- **El ejemplo del preregistro.** Falta aclarar el orden: cuaderno del 23 de julio, vuelos de 02:37 a 04:02 y primer commit a las 04:25 del 24.
- **La figura 4.1.** El texto de «Controlador», «MAVLink» y «mantiene la caja» toca su caja: hay que ensancharlas.

La revisión de los datos del capítulo 4 tampoco se superó. Además de lo anterior, encontró esto:

- **El límite de 6,15.** El reanclaje en secuencias difíciles usa 2,69: falta la excepción.
- **El ajuste fino.** La tabla 4.2 dice «Todas las Partes», y son las Partes I a IV. A la tabla le falta la Parte VI en las filas del VLM exportado y de SAM2 con vídeo.
- **Los defectos del banco.** Son más de dos: también el indicador de objetivo en la imagen, la carretera corta y la velocidad máxima baja. El indicador es la cuarta métrica vacía.
- **El vídeo contra el reloj.** SAM2 recorre sin reloj las imágenes anteriores a la orden (5.5).
- **La exportación.** La comparación de la Parte I mezcla el muestreo aleatorio con el motor.
- **El reloj del simulador.** La 5.6 estima su efecto, y no lo mide.
- **El formato JSON.** Se usó en las dos primeras Partes y al inicio de la tercera.
- **La correlación.** `claims.json` tiene 15 afirmaciones con `icc`, y el texto y `01-metodo-estadistico.md` dicen 14.
- **El catálogo.** Las medidas de consumo, resolución y memoria quedan fuera de él.
- **La tabla 4.4.** Falta Gazebo, y RefCOCO sirvió también para medir la exportación.
- **Los formatos.** Los modelos Gemma de la Parte I usan además `q4_0`.
- **ByteTrack.** Se usó en las Partes I y III: la II no tiene seguimiento.
- **El modo de 25 W.** El requisito de *firmware* sale del README de `2026-06-13-llamacpp-upper-bound`, y no de la página de NVIDIA.
- **El archivo compartido de la pregunta.** `florence_loc.py` y `ground_probe.py` llevan su propia versión.
- **La unidad independiente.** En las simulaciones es la escena.
