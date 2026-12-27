## Material y métodos

Este capítulo describe lo que comparten los experimentos: el sistema, la placa, los programas, los datos, las métricas y el método estadístico. El diseño propio de cada experimento se cuenta junto a su resultado, en el capítulo 5.

### La arquitectura y los casos de uso

El sistema parte de una situación concreta. Un dron ya está en el aire y envía vídeo a su ordenador de a bordo. Un operador escribe qué quiere seguir, como «the red car near the bridge», y el dron debe seguirlo. Entre la orden y el movimiento hay tres tareas distintas:

- **Localizar.** Un VLM recibe una imagen y la frase, y devuelve la caja del objetivo. Es la única pieza que entiende el lenguaje, y también la más lenta.
- **Mantener.** SAM2 [@ravi2024sam2] recibe esa caja y la traslada de una imagen a la siguiente. Esta tarea se llama *carry* en el resto del texto. En las tres primeras Partes, el seguimiento lo hacía ByteTrack [@zhang2022bytetrack], un *tracker* que asocia cajas entre imágenes sin mirar su contenido.
- **Controlar.** Un controlador convierte la posición de la caja en una orden de velocidad, y la envía al autopiloto con el protocolo MAVLink.

La [[fig-4-1]] muestra cómo se conectan.

<!-- caption: Arquitectura del sistema. El VLM da la caja inicial, SAM2 la mantiene, y el controlador lee siempre la caja más reciente. -->

![](../figuras/arquitectura.png)

Las tres tareas tienen ritmos muy distintos. El controlador necesita una posición cada 50 ms, y el VLM tarda entre 4 y 5 s en dar una con la imagen completa. El sistema las separa en hilos. La localización y el *carry* escriben su última caja en una variable compartida, y el lazo de control la lee 20 veces por segundo sin esperar a nadie. Una localización lenta no detiene así el control, pero su caja describe una imagen que ya ha pasado. Ese desfase es el problema central de la tesis.

El uso previsto determina qué se puede hacer con el tiempo. El dron lleva un rato volando cuando llega la orden, y durante ese rato la placa no tiene ninguna petición que atender. La tesis estudia dos formas de usar el sistema:

- **En frío.** El sistema empieza a trabajar al recibir la orden.
- **En caliente.** El sistema localiza un objetivo antes de la orden, lo mantiene, y lo entrega cuando la orden llega.

#### El formato de la pregunta y de la respuesta

Todas las piezas que hablan con el VLM comparten un mismo archivo, que fija la pregunta, la forma de leer la respuesta y la métrica. En la primera Parte, cada programa llevaba su propia copia, y las copias acabaron siendo distintas. La pregunta es la del [[code-4-1]], con la frase del operador en lugar de `{target}`.

<!-- caption: Pregunta que recibe el VLM desde la tercera Parte. -->

```text
Locate "{target}". Return the bounding box as four space-separated integers
x1 y1 x2 y2, normalized from 0 to 100.
```

Una respuesta válida contiene exactamente cuatro enteros: las esquinas superior izquierda e inferior derecha de la caja, en porcentajes del ancho y del alto de la imagen. Cualquier otra respuesta se considera ilegible y cuenta como fallo. La segunda Parte usó un formato JSON con coordenadas de 0 a 1.000, y la sección 5.3 explica por qué se acortó.

### La plataforma

El sistema se ejecuta en una Jetson Orin Nano de 8 GB, un ordenador de tamaño reducido con GPU, pensado para robots y otros equipos con poca energía. La [[tab-4-1]] resume su configuración.

<!-- caption: Configuración de la Jetson en todos los experimentos. -->

| Elemento | Valor |
|---|---|
| Módulo | Jetson Orin Nano 8 GB (p3767-0003), SoC Tegra234 |
| GPU | Arquitectura Ampere, 1.024 núcleos CUDA y 32 núcleos Tensor |
| Memoria | 8 GB LPDDR5, compartida entre la CPU y la GPU |
| Sistema | JetPack 6.2.2 (L4T R36.5.0), Ubuntu 22.04, CUDA 12.6 |
| Modo de potencia | 15 W (`nvpmodel` 0) |
| Relojes fijados | CPU a 1,51 GHz, GPU a 624,75 MHz, memoria a 2.133 MHz |

Dos características condicionan el trabajo. La primera es la memoria: la CPU y la GPU comparten los mismos 8 GB, y en ellos deben caber el sistema operativo, el VLM y SAM2. La segunda es la potencia. La configuración instalada ofrece solo los modos de 7 y 15 W. NVIDIA describe un modo de 25 W para esta placa [@nvidia2026orinpower], que exige actualizar el *firmware*. No se actualizó, así que ningún resultado de la tesis corresponde a ese modo.

La frecuencia de los relojes varía por defecto con la carga. Los experimentos la fijan al máximo del modo de 15 W con la orden `jetson_clocks`, para que dos medidas sean comparables. Las excepciones se indican junto a su resultado. La potencia y la temperatura se leen con `tegrastats` [@nvidia2026tegrastats]. La potencia es la de la entrada de la placa entera, y no solo la de la GPU.

El entrenamiento y las simulaciones usan un segundo ordenador, con una GPU NVIDIA RTX 3090. Algunos experimentos ejecutan también en él piezas que en el sistema final irían en la Jetson. La [[tab-4-2]] indica el reparto habitual, y cada resultado del capítulo 5 nombra su máquina.

<!-- caption: Reparto habitual de las piezas entre las dos máquinas. -->

| Pieza | Jetson | RTX 3090 |
|---|---|---|
| Ajuste fino del VLM | — | Todas las Partes |
| Acierto y latencia del VLM exportado | Partes I a V | Comprobaciones |
| SAM2, velocidad y consumo | Partes IV y VI | — |
| SAM2 en los experimentos con vídeo | — | Partes IV y V |
| Simulador y vuelo principal | — | Parte VI |

SAM2 da en las dos máquinas cajas casi iguales, y su velocidad es muy distinta. Para que la RTX 3090 no dé una ventaja irreal, los experimentos con vídeo de las Partes IV y V limitan su ritmo a 6,15 imágenes por segundo, y los vuelos de la sexta, a 2,69. Las simulaciones de la cuarta Parte no llevan ese límite.

### La pila de *software*

En la Jetson, el VLM se ejecuta con llama.cpp [@llamacpp], un motor de inferencia escrito en C++ que trabaja con modelos cuantizados. Cuantizar un modelo es guardar sus pesos con menos bits, para que ocupe menos memoria y se lea más deprisa. Los experimentos usan tres formatos: F16, con 16 bits por peso y sin apenas pérdida; Q8_0, con unos 8, y Q4_K_M, con unos 4. El archivo que contiene el modelo exportado tiene el formato GGUF.

El motor se compiló en la propia placa, siempre desde el mismo *commit* (`57fe1f0`) [@llamacpp57fe1f0]. Un cambio de versión podría alterar la velocidad o el tratamiento de las imágenes, y dos medidas dejarían de ser comparables.

El VLM del sistema final es Qwen2-VL-2B [@wang2024qwen2vl], ajustado con LoRA [@hu2022lora] y exportado a Q8_0. LoRA entrena unas matrices pequeñas que se suman a los pesos originales, en lugar de modificarlos todos. Ocupa 1,65 GB, frente a 3,09 GB en F16. La elección del modelo es un resultado de la segunda Parte, y se repite con otros candidatos en la cuarta.

SAM2 se ejecuta con PyTorch. Se usa la variante más pequeña, SAM2.1 *tiny*. En parte de los experimentos, su codificador de imagen se convierte a TensorRT [@tensorrt], el compilador de NVIDIA para sus GPU, con precisión de 16 bits. El resto de SAM2, incluida la memoria que relaciona unas imágenes con otras, sigue en PyTorch. La [[tab-4-3]] recoge las versiones principales.

<!-- caption: Versiones de los programas principales. -->

| Programa | Máquina | Versión |
|---|---|---|
| llama.cpp | Jetson | `57fe1f0` |
| PyTorch | Jetson | 2.8.0 |
| PyTorch | RTX 3090 | 2.6.0 |
| Transformers | RTX 3090 | 4.57.6 |
| PEFT (LoRA) | RTX 3090 | 0.19.1 |
| SAM2 | Las dos | 1.1.0 |
| CARLA | RTX 3090 | 0.9.16 |
| ArduCopter | RTX 3090 | 4.6.3 |

Un mismo modelo puede dar respuestas distintas en cada motor, porque cada uno prepara las imágenes a su manera. Por eso el programa de evaluación acepta tres formas de ejecutar el VLM: el modelo original con Transformers, el archivo GGUF en la RTX 3090 y el mismo archivo en la Jetson. La pregunta, la lectura de la respuesta y la métrica son idénticas en las tres, así que una diferencia de acierto se debe al modelo exportado o a su motor.

### Los datos

La tesis usa datos de cuatro clases: imágenes con frases, vídeos aéreos, vídeos con varios objetos y escenas simuladas. La [[tab-4-4]] los resume.

<!-- caption: Conjuntos de datos y su uso en la tesis. -->

| Conjunto | Contenido | Uso |
|---|---|---|
| RefCOCO [@yu2016refcoco] | Fotos a ras de suelo, con frases | Primeros ajustes finos |
| RefDrone [@refdrone] | Imágenes de dron, con frases | Ajuste fino y acierto del VLM |
| AerialMind [@aerialmind] | Vídeos aéreos con varios objetos | Seguimiento y latencia |
| UAV123 [@mueller2016uav123] | Vídeos aéreos con un objeto | Entrega y duración del *carry* |
| CARLA [@dosovitskiy2017carla] | Ciudad simulada con tráfico | Vuelo en lazo cerrado |

**RefDrone.** Reúne 17.900 expresiones en inglés sobre 8.536 imágenes de VisDrone [@zhu2021visdrone], tomadas desde drones. Una expresión puede señalar varios objetos a la vez, y la tesis necesita uno solo. Se conservaron las expresiones con una única caja: 4.101 para entrenar y 439 para evaluar. El filtro hace la tarea más sencilla que la original. Los autores de RefDrone evalúan todos los objetos de cada expresión, con un IoU de 0,5 y la medida F1. Sus resultados no se comparan con los de esta tesis, que usa una caja y un IoU de 0,25.

**UAV123.** Contiene vídeos aéreos en los que se sigue un objeto, con su caja en cada imagen. No tiene frases, así que se escribieron unas sencillas, como «the car». Las secuencias se eligieron antes de cada experimento, y cada sección dice cuántas usa y por qué. El vídeo se reproduce a 30 imágenes por segundo contra el reloj. Mientras un modelo calcula, las imágenes siguen pasando, como en un vuelo real.

**CARLA.** Es un simulador de conducción con una ciudad y vehículos autónomos. La cámara simulada mira hacia abajo, con 640×480 píxeles y un campo de visión de 90°. La caja verdadera se calcula a partir de la posición exacta de cada vehículo, sin anotarla a mano.

### Las métricas

#### El acierto de una caja

El acierto de una caja se mide con el IoU (*intersection over union*, intersección sobre unión). Si $A$ es la caja del modelo y $B$ la verdadera:

$$\mathrm{IoU}(A, B) = \frac{|A \cap B|}{|A \cup B|}$$

Vale 1 si las dos cajas coinciden, y 0 si no se tocan. Una caja se da por buena con un IoU de 0,25 o más, y el porcentaje de cajas buenas se escribe IoU@0,25. Es un umbral bajo, porque la caja inicia un seguimiento y no mide el objeto con precisión. En objetos de unos pocos píxeles, además, un error de un píxel cambia mucho el IoU. Lo que ese umbral deja pasar se discute en la sección 5.8.

Dos medidas auxiliares vigilan que el acierto signifique algo. La primera es el porcentaje de respuestas legibles. La segunda es la dispersión de los centros de las cajas. Un modelo que responde siempre con la misma caja puede acertar a veces por azar, y su dispersión cae casi a cero.

#### El seguimiento y la entrega

La latencia de la adquisición es el tiempo entre el envío de la imagen al VLM y la recepción de la caja. En un vídeo se juzga también lo que ocurre después:

- **La entrega.** El IoU entre la primera caja que recibe el operador y la verdadera, en la imagen en la que llega, y no en la que se envió al modelo.
- **La cobertura.** La fracción de las imágenes posteriores en las que la caja mantiene un IoU de 0,25 o más.

Una secuencia se supera con un IoU de 0,25 en la entrega y una cobertura de 0,5. Los vuelos añaden una tercera condición: la caja no pasa a otro vehículo.

#### Las métricas que no se usan

Una métrica es vacía cuando no puede dar un mal resultado. La revisión de los experimentos encontró tres, y ninguna se presenta como prueba:

- **Las pérdidas de pista del primer banco de vuelo.** El contador solo sumaba tras 1,5 s seguidos sin ninguna detección, y las cajas de aquella prueba llegaban sin huecos.
- **Su cobertura del 100 %.** Tiene la misma causa.
- **El error de posición entre el simulador y la cámara.** Comparaba una posición con la copia de sí misma, y medía solo el redondeo.

### El banco de vuelo en lazo cerrado

El banco permite medir el sistema entero con un dron que obedece. Une tres programas: ArduPilot, CARLA y el sistema de la tesis.

ArduPilot SITL (*software in the loop*) [@ardupilot] ejecuta el autopiloto real de un multicóptero, con una física simulada en lugar de un aparato. CARLA dibuja lo que vería la cámara desde la posición que calcula ArduPilot. El controlador lee la caja del objetivo, mide cuánto se aparta su centro del centro de la imagen, y pide una velocidad proporcional a esa distancia. Es un controlador PID (proporcional, integral y derivativo) que solo usa el término proporcional. El dron mantiene su orientación y su altura.

Cuando no hay caja, el dron se queda inmóvil. Esta regla importa en la comparación en frío, porque el dron no sigue a nadie mientras espera.

El banco ha tenido dos defectos que afectan a los resultados. En la primera Parte, la cámara simulada apuntó al cielo durante un mes sin que ninguna métrica lo mostrara, y el experimento que dependía de ella se retiró. Desde entonces, cada ejecución guarda imágenes, comprueba que no son de un solo color ni todas idénticas, y alguien las mira. El segundo defecto se encontró al escribir esta memoria: el tráfico de CARLA avanzó más deprisa que el reloj en los vuelos de la sexta Parte. La sección 5.6 mide su efecto.

### El método estadístico

Los experimentos tienen muestras pequeñas, y una diferencia entre dos porcentajes puede ser fruto del azar. Cada afirmación de la tesis está en un catálogo, con su diseño, sus recuentos, su prueba estadística y sus límites.

El catálogo se hizo cuando buena parte de los experimentos ya había acabado. Los criterios de éxito estaban escritos desde antes, y el análisis no los cambia: añade la incertidumbre que les faltaba.

#### La prueba según el diseño

La [[tab-4-5]] indica qué prueba corresponde a cada diseño.

<!-- caption: Prueba estadística según el diseño del experimento. -->

| Diseño | Prueba |
|---|---|
| Dos condiciones sobre los mismos casos, acierto o fallo | McNemar exacta |
| Una condición frente a un criterio fijado | Binomial exacta |
| Dos grupos de casos distintos, acierto o fallo | Fisher exacta |
| Dos condiciones sobre los mismos casos, medida continua | Wilcoxon de rangos con signo |
| Un porcentaje, sin comparación | Solo su intervalo |

La mayoría de las comparaciones son pareadas: las dos condiciones se prueban sobre las mismas secuencias. La prueba de McNemar mira entonces solo los pares discordantes, que son los casos en los que una condición acierta y la otra falla. Si las dos fueran iguales, esos pares se repartirían por mitades. El intervalo de un porcentaje es el de Wilson al 95 %, que es adecuado para muestras pequeñas.

El umbral de significación es de 0,05. Con pocos pares discordantes, la prueba no puede alcanzarlo. Con cinco, aunque todos vayan en la misma dirección, la *p* mínima es 0,0625, y hacen falta seis. El texto indica los casos en los que ningún resultado posible habría sido significativo. En ellos, no encontrar una diferencia no dice nada sobre si existe.

#### Los casos que no son independientes

Dos escenas recortadas del mismo vídeo se parecen: comparten la cámara, la luz y los objetos. Contarlas como dos pruebas exagera la evidencia. La unidad independiente de la tesis es el vídeo de origen, y en RefDrone, la imagen.

El análisis reduce por eso el tamaño de la muestra a una *n* efectiva. En la mayoría de los casos es el número de unidades independientes. En 14 afirmaciones se calcula con la correlación entre los casos del mismo grupo:

$$n_{\mathrm{ef}} = \frac{n}{1 + (m - 1)\,\rho}$$

donde $m$ es el tamaño medio del grupo y $\rho$ la correlación. Se toma el límite superior del intervalo de $\rho$, que es la opción más exigente. La primera versión del catálogo no aplicaba la regla del vídeo en cuatro afirmaciones, y las cuatro salían favorecidas. Se corrigieron, y ninguna perdió un resultado significativo, porque ninguna lo tenía.

#### La corrección por el número de pruebas

Con muchas pruebas, alguna sale significativa por azar. La corrección de Holm lo compensa: exige más a cada prueba cuantas más hay. Una familia es el grupo de pruebas que se corrigen juntas. La tesis usa dos:

- **La Parte.** Cada una responde a una pregunta distinta, y es la corrección principal.
- **La tesis entera.** Se da como comprobación más exigente en los resultados principales.

La primera se eligió después de ver ambas. La diferencia entre las dos es de una sola afirmación, y la sección 5.8 dice cuál.

### El preregistro de los experimentos

Cada experimento tiene una carpeta con un cuaderno. La norma del proyecto pide escribir en él, antes de ejecutar nada, la pregunta, las condiciones que se comparan, la métrica y el criterio de éxito. Después se añade el resultado, sin borrar lo anterior. Un criterio fijado de antemano evita elegir, a la vista de los datos, el que da la razón.

El vuelo de la sexta Parte sirve de ejemplo. Según su propia fecha, el cuaderno se cerró la noche del 23 de julio de 2026, y los vuelos acabaron esa madrugada. Fijaba 25 escenas, las dos condiciones, la prueba de McNemar y las tres condiciones para superar un vuelo. Antes de los vuelos principales hubo tres cambios, anotados en el mismo cuaderno: la caja verdadera sustituyó a la del VLM, la altura bajó de 60 a 45 m, y el controlador se ajustó para responder más deprisa. Se corrigió también el programa de puntuación, que no medía el periodo que pedía el cuaderno.

El procedimiento tiene tres límites:

- **No es un registro público.** Los cuadernos están en el repositorio del proyecto, y ninguna entidad externa los custodia. Algunos, como el del vuelo, entraron en el control de versiones junto con su resultado. En ellos, la fecha previa solo la da el propio cuaderno.
- **No todos los experimentos lo tienen.** La primera prueba del banco de vuelo se hizo sin criterios previos, y su cuaderno lo dice.
- **Los criterios no son siempre los de una prueba estadística.** Muchos piden un recuento, como 20 aciertos de 26. Se puede cumplir uno de ellos con un resultado que no es significativo. El capítulo 5 da las dos cosas por separado.
