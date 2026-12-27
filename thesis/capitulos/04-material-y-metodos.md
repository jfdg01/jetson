## Material y métodos

Este capítulo describe lo que comparten los experimentos: el sistema, la placa, los programas, los datos, las métricas y el método estadístico. El diseño propio de cada experimento se cuenta junto a su resultado, en el capítulo 5.

El trabajo se divide en seis Partes consecutivas. Cada una parte de lo que la anterior dejó resuelto. La [[tab-4-1]] las presenta.

<!-- caption: Las seis Partes del trabajo experimental. -->

| Parte | Pregunta | Seguimiento | Sección |
|---|---|---|---|
| I | ¿Qué modelos caben en la placa, y alguno localiza sin ajuste? | ByteTrack | 5.1 |
| II | ¿Localiza un VLM ajustado un objetivo en una imagen aérea? | Ninguno | 5.2 |
| III | ¿Cuánto tarda, y cómo se reduce ese tiempo? | ByteTrack | 5.3 |
| IV | ¿Qué cuesta la espera cuando todo funciona junto? | SAM2 | 5.4 |
| V | ¿Qué se gana al tener la caja antes de la orden? | SAM2 | 5.5 |
| VI | ¿Se mantiene la ventaja con un dron que obedece? | SAM2 | 5.6 |

### La arquitectura y los casos de uso

El sistema parte de una situación concreta. Un dron ya está en el aire y envía vídeo a su ordenador de a bordo. Un operador escribe qué quiere seguir, como «the red car near the bridge», y el dron debe seguirlo. Entre la orden y el movimiento hay tres tareas distintas:

- **Localizar.** Un VLM recibe una imagen y la frase, y devuelve la caja del objetivo. Es la única pieza que entiende el lenguaje, y también la más lenta. La primera localización, sobre la imagen completa y sin información previa, se llama adquisición. Una localización nueva de un objetivo que ya se sigue se llama reanclaje, y puede usar un recorte alrededor de la última caja.
- **Mantener.** SAM2 (*Segment Anything Model 2*) [@ravi2024sam2] recibe esa caja y la traslada de una imagen a la siguiente. Esta tarea se llama *carry* en el resto del texto. Las Partes I y III usaron en su lugar ByteTrack [@zhang2022bytetrack], un *tracker* que asocia cajas sin mirar el contenido de la imagen.
- **Controlar.** Un controlador convierte la posición de la caja en una orden de velocidad, y la envía al autopiloto con el protocolo MAVLink.

La [[fig-4-1]] muestra cómo se conectan.

<!-- caption: Piezas del sistema y datos que intercambian. -->

![](../figuras/arquitectura.png)

Las tres tareas tienen ritmos muy distintos. El VLM tarda 4,3 s de mediana en responder con la imagen completa (Jetson a 15 W, modelo cuantizado a 8 bits; [[tab-5-12]]). SAM2 procesa en la placa unas 2 imágenes por segundo si miden 1.024 píxeles de lado, y unas 7 si miden 640. El controlador envía una orden cada 50 ms.

El sistema separa las tareas en hilos para que ninguna detenga a otra. El VLM entrega su caja a SAM2, y SAM2 escribe la caja más reciente en una variable compartida. El lazo de control la lee 20 veces por segundo, y entre dos cajas nuevas repite la última. Una localización lenta no detiene así el control. Su caja, en cambio, describe una imagen que ya ha pasado. Ese desfase es el problema central de la tesis.

El dron lleva un rato volando cuando llega la orden, y durante ese rato el VLM no tiene ninguna petición que atender. La tesis compara dos formas de usar el sistema:

- **En frío.** El sistema empieza a trabajar al recibir la orden.
- **En caliente.** El sistema localiza un objetivo antes de la orden, lo mantiene, y da su caja al controlador cuando la orden llega. Ese momento es la entrega.

En la comparación entre las dos, el objetivo que se mantiene es el mismo que después pide la orden. Se mide así cuánto vale tener la caja a tiempo, y no la capacidad de adivinar qué pedirá el operador. La elección entre dos candidatos se estudia aparte, en la sección 5.5.

#### El formato de la pregunta y de la respuesta

El sistema y el programa de evaluación comparten un mismo archivo, que fija la pregunta, la forma de leer la respuesta y la métrica. Hay dos excepciones: la prueba de detección directa en la placa lleva una copia de la pregunta, y Florence-2 usaría su propio formato, pero no se llegó a ejecutar. En la primera Parte, cada programa llevaba su propia copia, y las copias acabaron siendo distintas. La pregunta es la del [[code-4-1]], con la frase del operador en lugar de `{target}`.

<!-- caption: Pregunta que recibe el VLM en el sistema final. -->

```text
Locate "{target}". Return the bounding box as four
space-separated integers x1 y1 x2 y2, normalized from 0 to 100.
```

Una respuesta válida contiene exactamente cuatro enteros: las esquinas superior izquierda e inferior derecha de la caja, en porcentajes del ancho y del alto de la imagen. Cualquier otra respuesta se considera ilegible y cuenta como fallo. Hasta la tercera Parte se usó un formato JSON, y la sección 5.3 explica por qué se acortó.

### La plataforma

El sistema se ejecuta en una Jetson Orin Nano de 8 GB, un ordenador de tamaño reducido con GPU, pensado para robots y otros equipos con poca energía. La [[tab-4-2]] resume su configuración.

<!-- caption: Configuración de la Jetson en todos los experimentos. -->

| Elemento | Valor |
|---|---|
| Módulo | Jetson Orin Nano 8 GB (p3767-0003), SoC Tegra234 |
| GPU | Arquitectura Ampere, 1.024 núcleos CUDA y 32 núcleos Tensor |
| Memoria | 8 GB LPDDR5, compartida entre la CPU y la GPU |
| Sistema | JetPack 6.2.2 (L4T R36.5.0), Ubuntu 22.04, CUDA 12.6 |
| Modo de potencia | 15 W (`nvpmodel` 0) |
| Relojes fijados | CPU a 1,51 GHz, GPU a 624,75 MHz, memoria a 2.133 MHz |

Dos características condicionan el trabajo. La primera es la memoria: la CPU y la GPU comparten los mismos 8 GB, y en ellos deben caber el sistema operativo, el VLM y SAM2. La segunda es la potencia. La configuración instalada ofrece solo los modos de 7 y 15 W. NVIDIA describe un modo de 25 W para esta placa [@nvidia2026orinpower]. En la instalación usada, activarlo exigía actualizar el *firmware*. No se actualizó, así que ningún resultado de la tesis corresponde a ese modo.

La frecuencia de los relojes varía por defecto con la carga. Los experimentos la fijan al máximo del modo de 15 W con la orden `jetson_clocks`, para que dos medidas sean comparables. El texto llama a ese estado «relojes fijados». Las excepciones se indican junto a su resultado. La potencia y la temperatura se leen con `tegrastats` [@nvidia2026tegrastats]. La potencia es la de la entrada de la placa entera, y no solo la de la GPU.

El entrenamiento y las simulaciones usan un segundo ordenador, con una GPU NVIDIA RTX 3090. Algunos experimentos ejecutan también en él piezas que en el sistema final irían en la Jetson. La [[tab-4-3]] indica el reparto habitual, y cada resultado del capítulo 5 nombra su máquina.

<!-- caption: Reparto habitual de las piezas entre las dos máquinas. -->

| Pieza | Jetson | RTX 3090 |
|---|---|---|
| Ajuste fino del VLM | — | Partes I a IV |
| Acierto y latencia del VLM exportado | Todas las Partes | Comprobaciones |
| SAM2, velocidad y consumo | Partes IV y VI | — |
| SAM2 en los experimentos con vídeo | Parte VI (comprobaciones) | Partes IV y V |
| Simuladores | — | Todas las Partes con vuelo o escenas |
| SAM2 en el vuelo principal | — | Parte VI |

La velocidad de SAM2 es muy distinta en las dos máquinas. Sus cajas se compararon en un solo vuelo de 28 s, y coincidieron casi por completo: el IoU, la medida de coincidencia que define la sección 4.5, tuvo una mediana de 0,96 en 52 pasos.

El tamaño de la imagen que recibe SAM2 y el límite de su ritmo cambian según el experimento, como muestra la [[tab-4-4]]. TensorRT es un compilador de NVIDIA que acelera un modelo en sus GPU, y la sección 4.3 dice qué parte de SAM2 lo usa.

<!-- caption: Tamaño de la imagen de SAM2 y ritmo en cada experimento. -->

| Experimento | Máquina | Lado (píxeles) | Imágenes por segundo |
|---|---|---|---|
| Placa sola, sin TensorRT | Jetson | 1.024 | 2,69 |
| Placa sola, con TensorRT | Jetson | 768 | 6,15 |
| Placa sola, con TensorRT | Jetson | 640 | 6,88 |
| Simulaciones de la cuarta Parte | RTX 3090 | 1.024 | Sin límite, unas 20 |
| Vídeos de las Partes IV y V | RTX 3090 | 1.024 | Limitado a 6,15 |
| Reanclaje en secuencias difíciles (Parte V) | RTX 3090 | 1.024 | Limitado a 2,69 |
| Vuelos de la sexta Parte | RTX 3090 | 1.024 | Limitado a 2,69 |

El 2,69 es la medida más alta que se obtuvo a 1.024 píxeles. Otras dos campañas, con otros programas de medida, dieron 2,34 y 2,37.

El límite de 6,15 no iguala las dos máquinas. Es el ritmo de la placa a 768 píxeles, y los vídeos se procesaron a 1.024, donde la placa alcanza 2,69. Los resultados de vídeo que dependen del *carry* son por eso optimistas. Los vuelos sí usan el ritmo que corresponde a su tamaño. 

La [[tab-4-5]] describe la configuración a la que llega el trabajo. Es la suma de las decisiones de cada Parte, y no un sistema que se haya probado entero.

<!-- caption: Configuración final del sistema y prueba más completa de cada elemento. -->

| Elemento | Valor elegido | Dónde se probó |
|---|---|---|
| VLM | Qwen2-VL-2B ajustado, Q8_0 | Jetson, imágenes sueltas y vídeos |
| Adquisición | Imagen completa, 1.024 píxeles | Jetson, imágenes sueltas y vídeos |
| Reanclaje | Recorte de margen 2, ampliado a 512 píxeles | Jetson, imágenes sueltas y escenas simuladas |
| Cuándo se vuelve a preguntar | Tras una pérdida; sin regla validada para detectarla | Simulación |
| SAM2 | *Tiny*, 640 píxeles, codificador en TensorRT | Jetson, 38 vídeos, sin el VLM a la vez |
| Memoria de SAM2 | 16 imágenes | Jetson, 38 vídeos |
| Control | Velocidad proporcional a la separación | Vuelo simulado, con SAM2 a 1.024 píxeles |

Los vuelos usaron otro tamaño de SAM2, otra máquina y la caja verdadera en lugar de la del VLM. La sección 5.8 discute lo que eso impide concluir.

### La pila de *software*

En la Jetson, el VLM se ejecuta con llama.cpp [@llamacpp], un motor de inferencia escrito en C++ que trabaja con modelos cuantizados. Cuantizar un modelo es guardar sus pesos con menos bits, para que ocupe menos memoria y se lea más deprisa. Los experimentos usan sobre todo tres formatos: F16, con 16 bits por peso y sin apenas pérdida; Q8_0, con unos 8, y Q4_K_M, con unos 4. Unos pocos modelos de la primera Parte usan otro de 4 bits, q4_0. El archivo del modelo exportado tiene el formato GGUF.

El motor se compiló en la propia placa, siempre desde el mismo *commit* (`57fe1f0`) [@llamacpp57fe1f0]. Un cambio de versión podría alterar la velocidad o el tratamiento de las imágenes, y dos medidas dejarían de ser comparables.

El VLM del sistema final es Qwen2-VL-2B [@wang2024qwen2vl], ajustado con LoRA [@hu2022lora] y exportado a Q8_0. LoRA (*low-rank adaptation*) entrena unas matrices pequeñas que se suman a los pesos originales, en lugar de modificarlos todos. El modelo de lenguaje exportado ocupa 1,65 GB, frente a 3,09 GB en F16. El codificador de imagen va en otro archivo, en F16, y añade 1,33 GB en los dos casos. La elección del modelo es un resultado de la segunda Parte, y se repite con otros candidatos en la cuarta.

SAM2 se ejecuta con PyTorch. Se usa la variante más pequeña, SAM2.1 *tiny*. En parte de los experimentos, su codificador de imagen se convierte a TensorRT [@tensorrt] con precisión de 16 bits. El resto de SAM2, incluida la memoria que relaciona unas imágenes con otras, sigue en PyTorch. La [[tab-4-6]] recoge las versiones principales. PEFT es la biblioteca que aplica LoRA.

<!-- caption: Versiones de los programas principales. -->

| Programa | Máquina | Versión |
|---|---|---|
| llama.cpp | Jetson | `57fe1f0` |
| PyTorch | Jetson | 2.8.0 |
| PyTorch | RTX 3090 | 2.6.0 |
| Transformers | RTX 3090 | 4.57.6 |
| PEFT | RTX 3090 | 0.19.1 |
| SAM2 | Las dos | 1.1.0 |
| CARLA | RTX 3090 | 0.9.16 |
| ArduCopter | RTX 3090 | 4.6.3 |
| Gazebo Sim | RTX 3090 | 8.14.0 |

Un mismo modelo puede dar respuestas distintas en cada motor, porque cada uno prepara las imágenes a su manera. Por eso el programa de evaluación acepta tres formas de ejecutar el VLM: el modelo original con Transformers, el archivo GGUF en la RTX 3090 y el mismo archivo en la Jetson. La pregunta, la lectura de la respuesta y la métrica son idénticas en las tres. Desde la segunda Parte lo es también la forma de generar la respuesta, que elige siempre el *token* más probable. Una diferencia de acierto se debe entonces al modelo exportado o a su motor. La comparación de la primera Parte no cumple esto último, porque el modelo exportado respondía con un muestreo aleatorio.

### Los datos

La tesis usa datos de cuatro clases: imágenes con frases, vídeos aéreos con un objeto, vídeos aéreos con varios y escenas simuladas. La [[tab-4-7]] los resume.

<!-- caption: Conjuntos de datos y su uso en la tesis. -->

| Conjunto | Contenido | Uso |
|---|---|---|
| RefCOCO [@yu2016refcoco] | Fotos a ras de suelo, con frases | Primeros ajustes finos y su exportación |
| RefDrone [@refdrone] | Imágenes de dron, con frases | Ajuste fino y acierto del VLM |
| AerialMind [@aerialmind] | Vídeos aéreos con varios objetos | Seguimiento y latencia |
| UAV123 [@mueller2016uav123] | Vídeos aéreos con un objeto | Entrega y duración del *carry* |
| CARLA [@dosovitskiy2017carla] | Ciudad simulada con tráfico | Vuelos de la sexta Parte |
| Gazebo [@gazebo2024harmonic] | Dos coches parecidos | Elección entre candidatos |
| Programa propio | Carretera, coche y puente | Velocidad e identidad |

**RefDrone.** Reúne 17.900 expresiones en inglés sobre 8.536 imágenes de VisDrone [@zhu2021visdrone], tomadas desde drones. Una expresión puede señalar varios objetos a la vez, y la tesis necesita uno solo. Se conservaron las expresiones con una única caja: 4.101 para entrenar y 439 para evaluar. El filtro hace la tarea más sencilla que la original. Los autores de RefDrone evalúan todos los objetos de cada expresión, con un IoU de 0,5 y la medida F1, que combina los objetos encontrados y las cajas correctas. Sus resultados no se comparan con los de esta tesis, que usa una caja y un IoU de 0,25. Los 439 ejemplos sirvieron además para tomar decisiones de diseño, como la resolución, y para dar el resultado final. El acierto publicado aquí puede ser por eso algo optimista.

**UAV123.** Contiene vídeos aéreos en los que se sigue un objeto, con su caja en cada imagen. No tiene frases, y se escribieron para este trabajo unas sencillas, como «the car». La primera prueba usó 6 secuencias. Las siguientes la ampliaron a 25, que incluyen esas 6. El anexo A da la lista y la frase de cada una. El vídeo se reproduce a 30 imágenes por segundo contra el reloj: mientras un modelo calcula, las imágenes siguen pasando, como en un vuelo real. Hay una excepción. En caliente, SAM2 recorre las imágenes anteriores a la orden sin contar el reloj, y la sección 5.5 estima cuánto lo favorece.

**CARLA.** Es un simulador de conducción con una ciudad y vehículos autónomos. La cámara simulada mira hacia abajo, con 640×480 píxeles y un campo de visión de 90°. La caja verdadera se calcula a partir de la posición exacta de cada vehículo, sin anotarla a mano.

**Las otras simulaciones.** El programa propio de la cuarta Parte dibuja desde arriba una carretera, un coche y un puente que lo oculta, con el dron a unos 10 m de altura. Las escenas de Gazebo de la quinta muestran dos coches de la misma forma y distinto color ante una cámara elevada.

### Las métricas

#### El acierto de una caja

El acierto de una caja se mide con el IoU (*intersection over union*, intersección sobre unión). La [[eq-4-1]] lo define, con $A$ como la caja del modelo y $B$ como la verdadera:

$$\mathrm{IoU}(A, B) = \frac{|A \cap B|}{|A \cup B|}$$

Vale 1 si las dos cajas coinciden, y 0 si no se tocan. Una caja se da por buena con un IoU de 0,25 o más, y el porcentaje de cajas buenas se escribe IoU@0,25. Es un umbral bajo, porque la caja inicia un seguimiento y no mide el objeto con precisión. En objetos de unos pocos píxeles, además, un error de un píxel cambia mucho el IoU. El valor es una decisión de diseño: no se midió qué IoU inicial necesita SAM2 para funcionar. Lo que ese umbral deja pasar se discute en la sección 5.8.

Dos medidas auxiliares vigilan que el acierto signifique algo. La primera es el porcentaje de respuestas legibles. La segunda es la dispersión de los centros de las cajas: la desviación típica de su posición, promediada entre los dos ejes de la imagen. Un modelo que responde siempre con la misma caja puede acertar a veces por azar, y su dispersión cae casi a cero.

#### El seguimiento y la entrega

La latencia de la adquisición es el tiempo entre el envío de la imagen al VLM y la recepción de la caja. En un vídeo se juzga también lo que ocurre después:

- **La entrega.** El IoU entre la primera caja que recibe el operador y la verdadera, en la imagen en la que llega, y no en la que se envió al modelo.
- **La cobertura.** La fracción de las imágenes posteriores en las que la caja mantiene un IoU de 0,25 o más. El periodo depende del experimento. En la cuarta Parte va desde que el sistema fija la caja hasta el final del vídeo; en la quinta, dura 10 s desde la entrega, y en los vuelos, 12 s desde la orden.

Una secuencia se supera con un IoU de 0,25 en la entrega y una cobertura de 0,5. Los vuelos añaden una tercera condición: la caja no pasa a otro vehículo.

Una métrica es vacía cuando no puede dar un mal resultado. La revisión de los experimentos encontró cuatro, y ninguna se presenta como prueba: el recuento de pérdidas y la cobertura del primer banco de vuelo, el error de posición entre el simulador y la cámara, y el indicador de objetivo en la imagen de los vuelos en frío.

### El banco de vuelo en lazo cerrado

El banco permite medir el sistema entero con un dron que obedece. Une tres programas: ArduPilot, CARLA y el sistema de la tesis.

ArduPilot SITL (*software in the loop*) [@ardupilot] ejecuta el autopiloto real de un multicóptero, con una física simulada en lugar de un aparato. CARLA dibuja lo que vería la cámara desde la posición que calcula ArduPilot.

El controlador mide cuánto se aparta el centro de la caja del centro de la imagen, y pide una velocidad proporcional a esa distancia. La separación horizontal mueve el dron hacia los lados, y la vertical, hacia delante o hacia atrás. La [[eq-4-2]] da la velocidad en cada eje:

$$v = \min(k\,|e|,\ v_{\mathrm{max}})$$

donde $e$ es la separación en píxeles, $k$ la ganancia y $v_{\mathrm{max}}$ la velocidad máxima en cada eje. Los valores por defecto son $k$ = 0,02 m/s por píxel y 3 m/s. Los vuelos de la sexta Parte usan 0,05 y 4 m/s. El dron mantiene su orientación y su altura.

Cuando no hay caja, el dron se queda inmóvil. Esta regla agranda la diferencia entre las dos condiciones: en frío, el dron no sigue a nadie mientras espera, y el objetivo se aleja.

La primera versión del banco usaba Gazebo, y su cámara apuntó al cielo durante un mes sin que ninguna métrica lo mostrara. El experimento de la primera Parte que dependía de ella se retiró. Desde entonces, los programas comprueban que las imágenes no son de un solo color ni todas idénticas, y la norma del proyecto pide mirarlas. En la versión con CARLA se encontró otro defecto al escribir esta memoria: el tráfico avanzó más deprisa que el reloj. La sección 5.6 estima su efecto, y la 5.8 recoge los demás.

### El método estadístico

Los experimentos tienen muestras pequeñas, y una diferencia entre dos porcentajes puede ser fruto del azar. Las afirmaciones con las que se defienden los resultados están en un catálogo, con su diseño, sus recuentos, su prueba estadística y sus límites. Son 77, y 45 tienen una prueba con un valor de *p*. El anexo B las da todas. Las medidas de ingeniería, como el consumo o la memoria, quedan fuera.

El catálogo se hizo cuando buena parte de los experimentos ya había acabado. Donde había un criterio de éxito escrito, el análisis no lo cambia: añade la incertidumbre que le faltaba. Doce afirmaciones no tenían ningún criterio previo, y llevan solo un intervalo.

#### La prueba según el diseño

La [[tab-4-8]] indica qué prueba corresponde a cada diseño.

<!-- caption: Prueba estadística según el diseño del experimento. -->

| Diseño | Prueba |
|---|---|
| Dos condiciones sobre los mismos casos, acierto o fallo | McNemar exacta [@mcnemar1947] |
| Una condición frente a un criterio fijado | Binomial exacta |
| Dos grupos de casos distintos, acierto o fallo | Fisher exacta |
| Dos condiciones sobre los mismos casos, medida continua | Wilcoxon de rangos con signo [@wilcoxon1945], o prueba de signos |
| Un porcentaje, sin comparación | Solo su intervalo |

La mayoría de las comparaciones son pareadas: las dos condiciones se prueban sobre las mismas secuencias. La prueba de McNemar mira entonces solo los pares discordantes, que son los casos en los que una condición acierta y la otra falla. Si las dos fueran iguales, esos pares se repartirían por mitades. El intervalo de un porcentaje es el de Wilson al 95 % [@wilson1927], que es adecuado para muestras pequeñas.

Las comparaciones entre dos condiciones son bilaterales: cuentan una diferencia en cualquiera de los dos sentidos. La prueba frente a un criterio es unilateral, porque solo pregunta si el resultado lo supera.

El umbral de significación es de 0,05. Con pocos pares discordantes, la prueba de McNemar no puede alcanzarlo. Con cinco, aunque todos vayan en la misma dirección, la *p* mínima es 0,0625, y hacen falta seis. El texto indica los casos en los que ningún resultado posible habría sido significativo. En ellos, no encontrar una diferencia no dice nada sobre si existe.

#### Los casos que no son independientes

Dos escenas recortadas del mismo vídeo se parecen: comparten la cámara, la luz y los objetos. Contarlas como dos pruebas exagera la evidencia. La unidad independiente es el vídeo de origen; en RefDrone, la imagen, y en las simulaciones, la escena.

El análisis reduce por eso el tamaño de la muestra a una *n* efectiva. En la mayoría de los casos es el número de unidades independientes. En 15 afirmaciones se calcula con la [[eq-4-3]], a partir de la correlación entre los casos del mismo grupo:

$$n_{\mathrm{ef}} = \frac{n}{1 + (m - 1)\,\rho}$$

donde $m$ es el tamaño medio del grupo y $\rho$ la correlación. Se toma el límite superior del intervalo de $\rho$, que es la opción más exigente.

Los recuentos se reducen en la misma proporción, y se redondean antes de calcular la prueba. En una comparación pareada se reducen así los pares discordantes de cada sentido. Con 8 pares de 50 casos y una *n* efectiva de 25, la prueba se calcula con 4. La reducción solo puede debilitar el resultado, salvo por el redondeo. Si deja un par en cero, no queda nada que probar. La primera versión del catálogo no aplicaba la regla del vídeo en cuatro afirmaciones, y las cuatro salían favorecidas. Se corrigieron, y ninguna perdió un resultado significativo, porque ninguna lo tenía.

#### La corrección por el número de pruebas

Con muchas pruebas, alguna sale significativa por azar. La corrección de Holm [@holm1979] lo compensa: exige más a cada prueba cuantas más hay. Una familia es el grupo de pruebas que se corrigen juntas. La tesis usa dos:

- **La Parte.** Cada una responde a una pregunta distinta, y es la corrección principal.
- **La tesis entera.** Se da como comprobación más exigente en los resultados principales.

La primera se eligió después de ver los dos recuentos: 12 afirmaciones significativas con la primera y 11 con la segunda. La que cambia es la prueba de que la exportación de la segunda Parte conserva el acierto.

### Los criterios previos de los experimentos

Cada experimento tiene una carpeta con un cuaderno. La norma del proyecto pide escribir en él, antes de ejecutar nada, la pregunta, las condiciones que se comparan, la métrica y el criterio de éxito. Después se añade el resultado, sin borrar lo anterior. Un criterio fijado de antemano evita elegir, a la vista de los datos, el que da la razón.

El vuelo de la sexta Parte sirve de ejemplo. Según su propia fecha, el cuaderno se cerró la noche del 23 de julio de 2026. Fijaba 25 escenas, las dos condiciones, la prueba de McNemar y las tres condiciones para superar un vuelo. Antes de los 50 vuelos hubo tres cambios, anotados en el mismo cuaderno: la caja verdadera sustituyó a la del VLM, la altura bajó de 60 a 45 m, y el controlador se ajustó para responder más deprisa. Los vuelos se hicieron entre las 02:37 y las 04:02 de esa madrugada, y el cuaderno entró en el control de versiones a las 04:25, junto con su resultado. El cuaderno anota además una corrección del programa de puntuación. Medía la cobertura desde la entrega, y el criterio escrito la pedía desde la orden.

El procedimiento tiene tres límites:

- **No es un registro público.** Los cuadernos están en el repositorio del proyecto, y ninguna entidad externa los custodia. Algunos, como el del vuelo, se guardaron allí con el resultado ya obtenido. En ellos, la fecha previa solo la da el propio cuaderno.
- **No todos los experimentos lo tienen.** La primera prueba del banco de vuelo y varias medidas descriptivas se hicieron sin criterios previos.
- **Los criterios no son siempre los de una prueba estadística.** Muchos piden un recuento, como 20 aciertos de 26. Se puede cumplir uno de ellos con un resultado que no es significativo. El capítulo 5 da las dos cosas por separado.
