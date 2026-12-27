## Antecedentes

Este capítulo presenta las cuatro piezas del trabajo y lo que se ha publicado sobre cada una: los modelos que entienden texto e imágenes, la localización de un objeto descrito con palabras, su seguimiento en vídeo y la simulación de vuelo. Cada sección termina con lo que la bibliografía deja sin responder.

### Los modelos de lenguaje y de visión locales

Un LLM (*large language model*, modelo de lenguaje de gran tamaño) recibe un texto y genera su continuación. Trabaja con *tokens*, que son palabras o trozos de palabra, y casi todos los actuales usan la arquitectura Transformer [@vaswani2017attention]. Un VLM (*vision-language model*, modelo de visión y lenguaje) añade un codificador de imagen. Este convierte la imagen en *tokens* que el modelo de lenguaje lee junto al texto. Así puede responder una pregunta sobre una foto, o decir dónde está un objeto.

La generación tiene dos fases, con costes distintos:

- **El *prefill*.** El modelo procesa de una vez todos los *tokens* de entrada, incluidos los de la imagen. Su duración crece con el tamaño de la imagen.
- **El *decode*.** El modelo genera la respuesta *token* a *token*, y cada uno obliga a leer todos los pesos de la memoria. Su duración crece con la longitud de la respuesta.

Esta división importa en una placa pequeña. Una imagen con más detalle mejora la localización y alarga la primera fase. Una respuesta más corta reduce la segunda. La sección 5.3 mide los dos efectos.

#### Los modelos pequeños

Los modelos más capaces ocupan cientos de gigabytes, y se usan a través de un servidor. Varias familias publican versiones pequeñas, que caben en un equipo local: Llama [@grattafiori2024llama3], Qwen [@qwen2024qwen25], Gemma [@gemma2025gemma3] o Phi [@abdin2024phi3]. Entre los VLM pequeños están SmolVLM [@marafioti2025smolvlm], pensado para ocupar poca memoria; Qwen2-VL [@wang2024qwen2vl], que admite imágenes de cualquier resolución; InternVL3 [@opengvlab2025internvl3]; PaliGemma 2 [@google2024paligemma2] y Florence-2 [@microsoft2024florence2].

Un modelo local no depende de la red, y no envía las imágenes a un tercero. A cambio, tiene menos memoria y menos cálculo disponibles, y suele acertar menos que uno grande de su misma familia.

#### El ajuste fino y la cuantización

Un modelo general se adapta a una tarea con un ajuste fino, que continúa su entrenamiento con ejemplos de ella. LoRA (*low-rank adaptation*, adaptación de rango bajo) [@hu2022lora] lo abarata: deja fijos los pesos originales, y entrena solo unas matrices pequeñas que se suman a ellos.

La cuantización guarda los pesos con menos bits. Un peso ocupa normalmente 16 bits. Con 8, el archivo mide cerca de la mitad, y con 4, cerca de una cuarta parte. El ahorro reduce también la lectura de memoria, y con ella el tiempo de cada *token*. El coste es un error de redondeo en cada peso.

El efecto de ese error sobre una caja está poco estudiado. PTQ4RIS [@jiang2025ptq4ris] lo mide en una tarea cercana, que consiste en segmentar el objeto que describe una frase. Con pesos y activaciones de 8 bits, el método que proponen sus autores pierde menos de un punto de IoU media. Con 4 bits en ambos, los otros métodos que comparan pierden de 11 a 71 puntos, según el método y el conjunto. Las activaciones son la parte más sensible. El formato GGUF de llama.cpp, que se usa en esta tesis, cuantiza solo los pesos. El resultado de ese trabajo no se traslada por eso directamente, y el coste de exportar el modelo se midió en las secciones 5.1 y 5.2.

### El *grounding* visual y los conjuntos de datos aéreos

El *grounding* visual consiste en localizar en una imagen el objeto que describe una frase. En su forma más estudiada, la frase señala un solo objeto y la respuesta es una caja. Se conoce como comprensión de expresiones referidas. «El coche rojo junto al puente» exige reconocer coches, distinguir colores y entender una relación espacial.

#### Los conjuntos a ras de suelo

ReferItGame [@kazemzadeh2014referit] y RefCOCO [@yu2016refcoco] reúnen frases sobre fotografías corrientes. Son la referencia habitual de la tarea. Qwen2-VL-2B, el modelo que se usa en esta tesis, publica un acierto del 87,6 % en la validación de RefCOCO [@wang2024qwen2vl]. Una fotografía de ese conjunto suele mostrar pocos objetos grandes. Desde un dron, un coche ocupa unos píxeles, y hay decenas parecidos.

#### Los conjuntos aéreos

La mayor parte de los conjuntos aéreos con frases usan imágenes de satélite, como RSVG [@zhan2022rsvg]. Su punto de vista y su escala son distintos de los de un dron que vuela bajo.

RefDrone [@refdrone] cubre ese hueco. Añade frases a las imágenes de VisDrone [@zhu2021visdrone], grabadas desde drones. Tiene 17.900 expresiones, y una puede señalar varios objetos o ninguno. Sus autores evaluaron muchos modelos sin ajuste con la medida F1, que combina los objetos encontrados y las cajas correctas. La [[tab-2-1]] recoge algunos.

<!-- caption: Resultados publicados en RefDrone sin ajuste fino, con todos los objetos de cada expresión. -->

| Modelo | Parámetros | F1 por objeto |
|---|---|---|
| Grounding DINO (Swin-B) | 0,23 mil millones | 1,97 |
| Qwen2.5-VL | 3 mil millones | 40,00 |
| Qwen3-VL | 4 mil millones | 48,68 |
| Rex-Omni | 3 mil millones | 54,06 |
| Qwen3-VL | 235 mil millones | 58,79 |

Los datos muestran dos cosas. Grounding DINO [@liu2023groundingdino], un detector que admite texto, apenas acierta con estas frases. Los VLM pequeños recientes se acercan al mayor de la tabla. Qwen2-VL-2B no aparece en la comparación, y los modelos más recientes, como Qwen3-VL, no se probaron en esta tesis. El capítulo 6 vuelve sobre ello.

Para el vídeo aéreo existen UAV123 [@mueller2016uav123], con un objeto anotado por secuencia y sin frases, y AerialMind [@aerialmind], con varios objetos y frases.

#### Lo que falta

Estas evaluaciones miden si la caja es correcta en la imagen que se envió. No miden cuánto tarda, ni si sigue siendo correcta cuando llega. Con una imagen fija, las dos preguntas son la misma. Con un objeto que se mueve, no.

### El seguimiento de objetos

Un *tracker* mantiene la posición y la identidad de un objeto a lo largo de un vídeo. En esta tesis importan dos familias.

**Los que asocian cajas.** Un detector da las cajas de cada imagen, y el *tracker* decide cuáles pertenecen al mismo objeto. ByteTrack [@zhang2022bytetrack] predice la posición de cada objeto con un filtro de Kalman, un estimador que combina la trayectoria anterior con la nueva medida. Asigna después las cajas por su solapamiento, incluidas las de baja confianza. Cuesta muy poco cálculo. No mira el aspecto del objeto, así que depende de recibir cajas con frecuencia.

**Los que recuerdan el aspecto.** SAM2 (*Segment Anything Model 2*) [@ravi2024sam2] recibe una caja o un punto en una imagen, y segmenta ese objeto en las siguientes. Guarda en una memoria la imagen inicial y las más recientes, y las compara con cada imagen nueva. No necesita un detector ni un entrenamiento propio para cada clase de objeto. Cuesta mucho más que ByteTrack, y un error que entra en la memoria puede arrastrarse. SAMURAI [@yang2024samurai] y DAM4SAM [@videnovic2024dam4sam] modifican esa memoria para resistir mejor a los objetos parecidos. Ninguno de los dos se probó aquí.

#### El seguimiento por una frase

Li y otros [@li2017language] propusieron en 2017 iniciar un *tracker* con una frase en lugar de una caja. Es la tarea de esta tesis. La diferencia está en dónde se ejecuta y en qué ocurre mientras se calcula la primera caja.

Varios sistemas la han llevado a un robot:

- **Follow Anything** [@maalouf2023fan] detecta, sigue y persigue con un dron pequeño un objeto indicado con texto, una imagen o un clic. Funciona en un portátil con GPU, a entre 6 y 20 imágenes por segundo.
- **CloudTrack** [@blei2025cloudtrack] reparte el trabajo. Un servidor ejecuta el detector y el VLM, y el ordenador de a bordo, un *tracker* ligero que el servidor inicia.
- **AirHunt** [@chen2026airhunt] busca objetos desde el aire. Separa el VLM y la planificación del vuelo en dos caminos asíncronos, porque sus frecuencias difieren en órdenes de magnitud.
- **VLN on the Fly** [@tayar2026vlnfly] ejecuta a bordo un VLM cuantizado que traduce una instrucción en un destino. El dron vuela hacia él. No sigue un objeto en movimiento.

#### La latencia como parte del acierto

Li, Wang y Ramanan [@li2020streaming] señalan que, cuando un algoritmo termina de procesar una imagen, el mundo ya ha cambiado. Proponen evaluar la salida frente al estado del mundo en el instante en que está disponible. Su trabajo trata de detectores que tardan milisegundos. Con un VLM en una placa pequeña, el retraso es de varios segundos, y el objeto puede haber salido de la caja, o de la imagen.

#### Lo que falta

De los trabajos citados, ninguno mide qué ocurre con el objetivo mientras un VLM lo localiza por primera vez en una placa de 8 GB. Tampoco comparan la búsqueda después de la orden con una caja mantenida desde antes. Esa es la pregunta de esta tesis. La revisión no fue sistemática, y puede haber otros trabajos que la traten.

### La simulación de vuelo

Probar un sistema de seguimiento con un dron real es caro y arriesgado, y ninguna prueba se repite igual. La práctica habitual avanza por etapas, desde la simulación hasta el vuelo real [@jiang2025dronepipeline]. La primera se llama SITL (*software in the loop*): el programa del autopiloto se ejecuta en un ordenador, y un modelo físico sustituye al aparato. Esta tesis llega hasta esa etapa.

Una simulación con cámara necesita tres piezas:

- **El autopiloto.** ArduPilot [@ardupilot] es un proyecto abierto que controla multicópteros, aviones y vehículos terrestres. Su versión para multicópteros se llama ArduCopter. Su modo SITL ejecuta el mismo código sin ningún componente físico [@ardupilot2026sitl].
- **El protocolo.** MAVLink [@mavlink2026guide] define los mensajes entre el dron, sus componentes y la estación de tierra. Un programa externo puede pedir con él una velocidad.
- **La imagen.** Un simulador gráfico dibuja lo que vería la cámara. Gazebo [@gazebo2024harmonic] es habitual en robótica. CARLA [@dosovitskiy2017carla] nació para la conducción autónoma, y ofrece una ciudad con tráfico y con la posición exacta de cada vehículo.

CARLA se ha usado también para evaluar el seguimiento aéreo. UAV-VLA Track [@zhang2026uavvla] publica allí 1.099 trayectorias con 166 instrucciones. Compara modelos que unen la visión, el lenguaje y las órdenes de vuelo en una sola red. Esta tesis mantiene las piezas separadas, y puede medir así el tiempo y el error de cada una.

#### Lo que falta

Un vídeo grabado no cambia con las decisiones del sistema. En un vuelo, un error mueve la cámara y altera las imágenes siguientes. Por eso los resultados sobre vídeo se comprueban en la sección 5.6 con un dron simulado que obedece. La simulación deja fuera el viento, la vibración y el aspecto real de la imagen, y esos límites se discuten en la sección 5.8.
