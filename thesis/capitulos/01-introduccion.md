## Introducción

### La motivación

Un operador que quiere seguir un vehículo con un dron puede señalarlo en una pantalla o pilotar a mano. Describirlo con una frase, como «el coche rojo junto al camión», no exige haber definido antes una lista de objetos. Los modelos de visión y lenguaje (VLM, *vision-language model*) hacen posible esa forma de pedir: reciben una imagen y una frase, y devuelven la posición del objeto descrito.

Un modelo grande no cabe en una placa pequeña, y se usa a través de un servidor al que hay que enviar las imágenes. Un dron no siempre tiene una conexión estable, y su vídeo puede ser información que no conviene enviar a un tercero. Ejecutar el modelo a bordo evita las dos dependencias. A cambio, el modelo tiene que caber en un ordenador pequeño, alimentado por la misma batería que los motores.

Esta tesis estudia ese caso con una Jetson Orin Nano, una placa con 8 GB de memoria compartida entre el procesador y la GPU, limitada a 15 W. La placa ejecuta un VLM pequeño, y la dificultad principal resultó ser el tiempo que tarda en responder.

### El problema

El VLM de esta tesis necesita entre 4 y 5 s en la placa para localizar un objeto en una imagen completa. Durante la espera, el objetivo se mueve. A 30 imágenes por segundo pasan unas 144 imágenes entre la que recibe el modelo y la que muestra la cámara cuando llega la respuesta. La caja que devuelve el modelo describe un lugar en el que el objetivo ya no está.

El problema no se arregla solo con un modelo que acierte más, porque una respuesta correcta también llega tarde. Tampoco basta un algoritmo rápido que siga la caja de una imagen a la siguiente (un *tracker*), porque necesita una primera caja bien puesta. Si empieza con una caja vieja, sigue lo que haya en ese sitio.

Esta tesis estudia una salida: hacer el trabajo lento antes de que haga falta. El modelo localiza el objetivo al principio, el *tracker* mantiene su caja al día, y el sistema la entrega cuando el operador da la orden. Se pregunta si ese orden reduce el efecto de la espera, durante cuánto tiempo se puede mantener la caja y cuánto cuesta. El diseño supone que el objetivo se conoce antes de la orden, y no intenta adivinar cuál será.

### Las contribuciones

La tesis defiende que un modelo lento a bordo puede iniciar un seguimiento si su respuesta se prepara antes de la orden y otro modelo más rápido la mantiene. Aporta cuatro resultados y un método:

- **La medida de la espera en una placa de 8 GB.** El VLM acierta el objetivo en la imagen enviada en 24 de 25 secuencias de vídeo aéreo, y su caja sigue siendo válida al llegar en 4 de estas secuencias (sección 5.4).
- **La comparación entre localizar antes y después de la orden.** Con la caja previa se superan 21 de 25 secuencias de vídeo, y con la posterior, 5. El VLM se ejecutó en la placa, y el *tracker*, en un ordenador con una RTX 3090. En vuelo simulado, con la caja inicial verdadera, son 23 y 2 de 25 (secciones 5.5 y 5.6). La condición posterior es la más sencilla posible, así que se defiende la dirección de la diferencia, y no su tamaño.
- **Un VLM ajustado con imágenes de dron y medido en la placa.** Acierta el 62,6 % de 439 expresiones con un solo objetivo, sin una pérdida apreciable al exportarlo (sección 5.2). La versión de respuesta corta, que usa el sistema, acierta el 63,1 % (sección 5.3).
- **El coste de mantener el objetivo.** Son 5,65 W más que el reposo en la placa, a unas 6 imágenes por segundo, junto con el efecto del tamaño de la imagen en el acierto y en el ritmo (sección 5.6).
- **Un registro de las afirmaciones.** Cada una de las 77 que contiene lleva su diseño, su número de casos independientes, su prueba, cuando la hay, y sus reservas, también cuando el resultado es negativo. Se hizo cuando buena parte de los experimentos ya había acabado (secciones 4.7 y 5.8, y anexo B).

Mantener dos objetos y elegir entre ellos al llegar la orden se presenta como una propuesta medida, y no como una contribución demostrada.

### La estructura del documento

- **El capítulo 2** presenta los modelos, los métodos de seguimiento y los simuladores en los que se apoya el trabajo, y lo que otros autores han publicado sobre ellos.
- **El capítulo 3** fija el objetivo general, seis objetivos específicos y el criterio de cada uno.
- **El capítulo 4** describe la arquitectura, la placa, los datos, las métricas, el banco de vuelo y el método estadístico.
- **El capítulo 5** da los resultados y su discusión. Tiene una sección por cada etapa del trabajo experimental, que se llaman Partes y siguen el orden cronológico. Después los discute en conjunto y expone las amenazas a su validez.
- **El capítulo 6** responde a cada objetivo, resume las limitaciones y propone el trabajo futuro.
- **Los anexos** contienen lo necesario para repetir los experimentos y el catálogo estadístico completo.

Un lector con poco tiempo puede leer el capítulo 3, la sección 5.7 y el capítulo 6.
