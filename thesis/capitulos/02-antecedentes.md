## Antecedentes

Este capítulo presenta las cuatro piezas del trabajo y lo que se ha publicado sobre cada una: los modelos que entienden texto e imágenes, la localización de un objeto descrito con palabras, su seguimiento en vídeo y la simulación de vuelo. Cada sección termina con lo que la bibliografía deja sin responder.

La búsqueda se hizo en la web y en arXiv, y la última fue en diciembre de 2026. Partió de tres temas: el seguimiento de un objeto con lenguaje desde un dron, los VLM en placas Jetson y los conjuntos de datos aéreos con frases. Se completó con las referencias de los trabajos encontrados. No fue una revisión sistemática: no se registraron los trabajos descartados, y puede haber otros que traten las mismas preguntas.

### Los modelos de lenguaje y de visión locales

Un LLM (*large language model*, modelo de lenguaje de gran tamaño) recibe un texto y genera su continuación. Trabaja con *tokens*, que son palabras o trozos de palabra, y casi todos los actuales usan la arquitectura Transformer [@vaswani2017attention]. Un VLM (*vision-language model*, modelo de visión y lenguaje) añade un codificador de imagen. Este convierte la imagen en *tokens* que el modelo de lenguaje lee junto al texto. Así puede responder una pregunta sobre una foto, o decir dónde está un objeto.

La generación tiene dos fases, con costes distintos:

- **El *prefill*.** El modelo procesa de una vez todos los *tokens* de entrada, incluidos los de la imagen. Su duración crece con el tamaño de la imagen.
- **El *decode*.** El modelo genera la respuesta *token* a *token*, y cada uno obliga a leer todos los pesos de la memoria. Su duración crece con la longitud de la respuesta.

Esta división importa en una placa pequeña. Una imagen con más detalle mejora la localización y alarga la primera fase. Una respuesta más corta reduce la segunda. La sección 5.3 mide los dos efectos.

#### Los modelos pequeños

Los modelos más capaces ocupan cientos de gigabytes, y se usan a través de un servidor. Varias familias publican versiones pequeñas, que caben en un equipo local: Llama [@grattafiori2024llama3], Qwen [@qwen2024qwen25], Gemma [@gemma2025gemma3] o Phi [@abdin2024phi3]. Entre los VLM pequeños están SmolVLM [@marafioti2025smolvlm], pensado para ocupar poca memoria; Qwen2-VL [@wang2024qwen2vl], que admite imágenes de cualquier resolución; InternVL3 [@opengvlab2025internvl3]; PaliGemma 2 [@google2024paligemma2] y Florence-2 [@microsoft2024florence2].

Un modelo local no depende de la red, y no envía las imágenes a un tercero. A cambio, tiene menos memoria y menos cálculo disponibles, y suele acertar menos que uno grande de su misma familia. La [[tab-2-1]] da un ejemplo con los dos tamaños de Qwen3-VL.

La ejecución de un VLM en una placa como la de esta tesis ya se ha medido. Liao y otros [@liao2026seeing] estudian la energía y la latencia de Qwen2-VL-2B, cuantizado a 4 bits y ejecutado con llama.cpp en una Jetson Orin Nano de 8 GB. Con imágenes de 672 píxeles, generan 24,88 *tokens* por segundo de media en el modo de máxima potencia de la placa, que no es el de 15 W de esta tesis. Evalúan el acierto con 25 preguntas, y no miden la localización ni objetos en movimiento.

Esta tesis usa también Qwen2-VL-2B, elegido en junio de 2026 entre cuatro candidatos: SmolVLM, PaliGemma 2, Florence-2 y él mismo. La versión de llama.cpp que usa la tesis solo podía ejecutar, de los cuatro, SmolVLM y Qwen2-VL-2B, y de esos dos, solo el segundo localizó algún objeto sin ajuste. La sección 5.2 da los datos de la elección, y la 5.4, la comparación posterior con otros cuatro modelos.

#### El ajuste fino y la cuantización

Un modelo general se adapta a una tarea con un ajuste fino, que continúa su entrenamiento con ejemplos de ella. LoRA (*low-rank adaptation*, adaptación de rango bajo) [@hu2022lora] lo abarata: deja fijos los pesos originales, y entrena solo unas matrices pequeñas que se suman a ellos.

La cuantización guarda los pesos con menos bits. Los modelos de esta tesis se publican con 16 bits por peso. Con 8, el archivo mide cerca de la mitad, y con 4, cerca de una cuarta parte. El ahorro reduce también la lectura de memoria, y con ella el tiempo de cada *token*. El coste es un error de redondeo en cada peso.

El acierto de una caja se mide con el IoU (*intersection over union*, intersección sobre unión). Divide el área que comparten la caja propuesta y la verdadera entre el área que cubren las dos juntas. Vale 1 si coinciden, y 0 si no se tocan.

En la revisión se encontró un solo trabajo que mide el efecto de la cuantización en una tarea cercana. PTQ4RIS [@jiang2025ptq4ris] trata la segmentación del objeto que describe una frase. Con pesos y activaciones de 8 bits, el método que proponen sus autores pierde menos de un punto de IoU medio. Con 4 bits en ambos pierde de 4,2 a 5,7 puntos, y los otros métodos que comparan, de 11 a 71, según el método y el conjunto. Las activaciones son la parte más sensible. Esta tesis usa llama.cpp [@llamacpp], que lee los modelos en su propio formato de archivo, GGUF [@gguf2026spec], y cuantiza solo los pesos. Por esa diferencia, el resultado de PTQ4RIS no se puede aplicar aquí. Las secciones 5.1 y 5.2 miden cuánto acierto se pierde al pasar el modelo ajustado a GGUF y cuantizarlo.

### El *grounding* visual y los conjuntos de datos aéreos

El *grounding* visual consiste en localizar en una imagen el objeto que describe una frase. En su forma más estudiada, la frase señala un solo objeto y la respuesta es una caja. Se conoce como comprensión de expresiones referidas. «El coche rojo junto al puente» exige reconocer coches, distinguir colores y entender una relación espacial.

#### Los conjuntos a ras de suelo

ReferItGame [@kazemzadeh2014referit] y RefCOCO [@yu2016refcoco] reúnen frases sobre fotografías corrientes. Son la referencia habitual de la tarea. Qwen2-VL-2B, el modelo que se usa en esta tesis, publica un acierto del 87,6 % en la validación de RefCOCO [@wang2024qwen2vl]. Una fotografía de ese conjunto suele mostrar pocos objetos grandes. Desde un dron, un coche ocupa unos píxeles, y hay decenas parecidos.

#### Los conjuntos aéreos

Varios conjuntos con frases usan imágenes de satélite, como RSVG [@zhan2022rsvg]. Su punto de vista y su escala son distintos de los de un dron que vuela bajo.

RefDrone [@refdrone] cubre ese hueco. Añade frases a las imágenes de VisDrone [@zhu2021visdrone], grabadas desde drones. Tiene 17.900 expresiones, y una puede señalar varios objetos o ninguno. Sus autores evaluaron muchos modelos sin ajuste con la medida F1. Esta cuenta como acierto una caja con IoU ≥ 0,5, y penaliza por igual los objetos que faltan y las cajas que sobran. Va de 0 a 100. La [[tab-2-1]] recoge algunos.

<!-- caption: Resultados publicados en RefDrone [@refdrone] sin ajuste fino, con todos los objetos de cada expresión. F1 de 0 a 100, con IoU ≥ 0,5. -->

| Modelo | Parámetros | F1 por objeto |
|---|---|---|
| Grounding DINO (Swin-B) | 0,23 mil millones | 1,97 |
| Qwen2.5-VL | 3 mil millones | 40,00 |
| Qwen3-VL | 4 mil millones | 48,68 |
| Rex-Omni | 3 mil millones | 54,06 |
| Qwen3-VL | 235 mil millones | 58,79 |

Los datos muestran dos cosas. Grounding DINO [@liu2023groundingdino], un detector que admite texto, apenas acierta con estas frases. Entre los VLM, el tamaño no lo decide todo. Rex-Omni [@jiang2025rexomni], con 3 mil millones de parámetros, queda a 4,7 puntos del mayor, y Qwen2.5-VL [@qwen2025qwen25vl], con los mismos parámetros, a 18,8.

Qwen2-VL-2B no aparece en esa comparación. Qwen3-VL [@bai2025qwen3vl] y Rex-Omni no se probaron en esta tesis, y sus cifras no se pueden comparar con las del capítulo 5, que usa solo las expresiones de un objeto y otra medida. La sección 6.3 vuelve sobre ellos.

Los detectores que admiten texto son más rápidos que un VLM. YOLO-World [@cheng2024yoloworld] llega a 52 imágenes por segundo en una GPU de servidor. El VLM de esta tesis tarda más de 4 s por imagen en la placa (sección 5.3). Reciben los nombres de las clases que deben buscar, y una frase con relaciones entre objetos pide más que un nombre. La sección 5.3 compara en la placa el VLM con un detector de este tipo, OWLv2 [@minderer2023owlv2].

Para el vídeo aéreo existen UAV123 [@mueller2016uav123], con un objeto anotado por secuencia y sin frases, y AerialMind [@aerialmind], con varios objetos y frases.

#### Lo que falta

Estas evaluaciones miden si la caja es correcta en la imagen que se envió. No miden cuánto tarda, ni si sigue siendo correcta cuando llega. Con una imagen fija, las dos preguntas son la misma. Con un objeto que se mueve, no.

### El seguimiento de objetos

Un *tracker* mantiene la posición y la identidad de un objeto a lo largo de un vídeo. En esta tesis importan tres familias.

**Los que asocian cajas.** Un detector da las cajas de cada imagen, y el *tracker* decide cuáles pertenecen al mismo objeto. ByteTrack [@zhang2022bytetrack] predice la posición de cada objeto con un filtro de Kalman, un estimador que combina la trayectoria anterior con la nueva medida. Asigna después las cajas por su solapamiento, incluidas las de baja confianza. En la placa de esta tesis tarda 0,14 ms por actualización (sección 5.3). No mira el aspecto del objeto, así que depende de recibir cajas con frecuencia.

**Los que recuerdan el aspecto.** SAM2 (*Segment Anything Model 2*) [@ravi2024sam2] recibe una caja o un punto en una imagen, y segmenta ese objeto en las siguientes. Guarda en una memoria la imagen inicial y las más recientes, y las compara con cada imagen nueva. No necesita un detector ni un entrenamiento propio para cada clase de objeto. Cuesta mucho más que ByteTrack: en la placa procesa entre 2 y 10 imágenes por segundo según su tamaño (sección 5.6). Además, un error que entra en la memoria puede arrastrarse. SAMURAI [@yang2024samurai] y DAM4SAM [@videnovic2024dam4sam] modifican esa memoria para resistir mejor a los objetos parecidos, sin volver a entrenar el modelo. Los dos se comparan en la placa en la sección 5.6. EdgeTAM [@zhou2025edgetam] y EfficientTAM [@xiong2025efficienttam] lo aligeran para equipos pequeños: el primero funciona a 16 imágenes por segundo en un teléfono. Estos dos no se probaron. Podrían reducir el coste que mide la sección 5.4, y habría que medirlo en la placa.

**Los que buscan una plantilla.** Un *tracker* siamés compara un recorte del objeto en la primera imagen, la plantilla, con la zona de la imagen actual donde espera encontrarlo. Devuelve una caja, y no una máscara. AsymTrack [@zhu2025asymtrack] pertenece a este grupo y está pensado para equipos con poca capacidad: su versión B tiene 3,36 millones de parámetros. También se mide en la placa (sección 5.6).

#### El seguimiento por una frase

Li y otros [@li2017language] propusieron en 2017 iniciar un *tracker* con una frase en lugar de una caja. Es la tarea de esta tesis. Trabajos posteriores la convirtieron en un campo propio. TNL2K [@wang2021tnl2k] publicó 2.000 vídeos con una frase cada uno, y JointNLT [@zhou2023jointnlt] unió en una sola red la localización inicial y el seguimiento. Esos trabajos se evalúan sobre vídeos grabados. La diferencia con esta tesis está en qué ocurre mientras se calcula la primera caja, cuando el vídeo no espera.

Varios sistemas la han llevado a un robot:

- **Follow Anything** [@maalouf2023fan] detecta, sigue y persigue con un dron pequeño un objeto indicado con texto, una imagen o un clic. Funciona en un portátil con GPU, a entre 6 y 20 imágenes por segundo.
- **CloudTrack** [@blei2025cloudtrack] reparte el trabajo. Un servidor ejecuta el detector y el VLM, y el ordenador de a bordo, un *tracker* ligero que el servidor inicia.
- **AirHunt** [@chen2026airhunt] busca objetos desde el aire. Separa el VLM y la planificación del vuelo en dos caminos asíncronos, porque sus frecuencias difieren en órdenes de magnitud.
- **VLN on the Fly** [@tayar2026vlnfly] trata la navegación guiada por lenguaje (VLN, *vision-and-language navigation*). Es el que usa la placa más parecida. Ejecuta a bordo, en una Jetson Orin NX, un VLM de 2 mil millones de parámetros cuantizado a 4 bits, que traduce una instrucción en un destino. Cada respuesta tarda 0,79 s (mediana), bastante menos que en esta tesis, con otro modelo y otra placa. Los destinos son objetos quietos, y no se prueba con un objetivo en movimiento.

#### La latencia como parte del acierto

Li, Wang y Ramanan [@li2020streaming] señalan que, cuando un algoritmo termina de procesar una imagen, el mundo ya ha cambiado. Proponen evaluar la salida frente al estado del mundo en el instante en que está disponible. Su trabajo trata de detectores que tardan milisegundos. Con el VLM de esta tesis, el retraso es de más de 4 s (sección 5.3), y el objeto puede haber salido de la caja, o de la imagen.

#### Lo que falta

De los trabajos citados, ninguno mide qué ocurre con el objetivo mientras un VLM lo localiza por primera vez en una placa de 8 GB. Tampoco comparan dos formas de empezar: buscar el objetivo cuando llega la orden, o tenerlo ya localizado y seguido antes de que llegue. Esas dos preguntas son el centro de esta tesis.

### La simulación de vuelo

Probar un sistema de seguimiento con un dron real es caro y arriesgado, y ninguna prueba se repite igual. La práctica habitual avanza por etapas, desde la simulación hasta el vuelo real [@jiang2025dronepipeline]. La primera se llama SITL (*software in the loop*): el programa del autopiloto se ejecuta en un ordenador, y un modelo físico sustituye al aparato. Esta tesis llega hasta esa etapa.

Una simulación con cámara necesita tres piezas:

- **El autopiloto.** ArduPilot [@ardupilot] es un proyecto abierto que controla multicópteros, aviones y vehículos terrestres. Su versión para multicópteros se llama ArduCopter. Su modo SITL ejecuta el mismo código sin ningún componente físico [@ardupilot2026sitl].
- **El protocolo.** MAVLink [@mavlink2026guide] define los mensajes entre el dron, sus componentes y la estación de tierra. Un programa externo puede pedir con él una velocidad.
- **La imagen.** Un simulador gráfico dibuja lo que vería la cámara. Gazebo [@gazebo2024harmonic] es habitual en robótica. CARLA [@dosovitskiy2017carla] nació para la conducción autónoma, y ofrece una ciudad con tráfico y con la posición exacta de cada vehículo. Esta tesis usa Gazebo en las primeras pruebas y CARLA en los vuelos de la sección 5.6.

CARLA se ha usado también para evaluar el seguimiento aéreo. UAV-VLA Track [@zhang2026uavvla] publica allí 1.099 trayectorias con 166 instrucciones. Compara modelos que unen la visión, el lenguaje y las órdenes de vuelo en una sola red con sistemas modulares, que unen un detector o un *tracker* con un controlador. En su prueba de seguimiento más larga, dos sistemas modulares completan el 33,7 % y el 23,7 % de los casos, y la mejor red única, el 8,0 %. Esta tesis usa también piezas separadas, y mide el tiempo y el error de cada una.

#### Lo que falta

Un vídeo grabado no cambia con las decisiones del sistema. En un vuelo, un error mueve la cámara y altera las imágenes siguientes. Por eso los resultados sobre vídeo se comprueban en la sección 5.6 con un dron simulado que obedece. La simulación deja fuera el viento, la vibración y el aspecto real de la imagen, y esos límites se discuten en la sección 5.8.
