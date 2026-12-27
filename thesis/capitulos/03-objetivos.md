## Objetivos

### El objetivo general

El objetivo general es medir hasta dónde puede una placa de 8 GB, con un modelo de visión y lenguaje ejecutado a bordo, iniciar y mantener el seguimiento de un objetivo descrito con una frase, y comprobar si localizarlo antes de la orden reduce el efecto de la latencia.

El alcance tiene cuatro límites:

- **La placa.** El sistema se diseña para una Jetson Orin Nano de 8 GB a 15 W, sin conexión con un servidor externo. El entrenamiento, las simulaciones y una parte de las medidas usan además una RTX 3090. Cada resultado nombra su máquina.
- **La entrada.** El operador describe el objetivo con texto en inglés, y el sistema trabaja con las imágenes de una sola cámara.
- **El objetivo.** Se sigue un solo objetivo cada vez.
- **La validación.** Se hace con imágenes, con vídeos grabados y en simulación, y no con un dron real.

### Los objetivos específicos

El objetivo general se divide en seis objetivos específicos. Cada objetivo específico (OE) corresponde a una de las seis Partes, las etapas consecutivas del trabajo experimental. Los objetivos no se fijaron todos al principio: cada Parte partió de lo que la anterior había dejado sin resolver.

- **OE1. Establecer qué modelos caben en la placa y si alguno localiza sin ajuste.** Se miden la velocidad y la memoria de varios modelos, y su acierto al localizar un objeto a partir de una frase.
- **OE2. Obtener un modelo que localice objetivos en imágenes aéreas y conserve su acierto en la placa.** Se ajusta un modelo con imágenes de dron, y se compara antes y después de exportarlo.
- **OE3. Medir la latencia de cada localización y reducirla sin perder más de 2 puntos de acierto.** Se separa el coste de leer la imagen del coste de escribir la respuesta, y se prueban una respuesta más corta y un recorte.
- **OE4. Cuantificar qué efecto tiene la espera de la primera localización en un seguimiento completo.** Se une el modelo con un *tracker* que mantiene la caja, y se comprueba si la caja sigue siendo válida al llegar.
- **OE5. Comprobar si tener la caja antes de la orden evita ese efecto, y durante cuánto tiempo se puede mantener.** Se explora también una variante: mantener dos objetos y entregar el que pide la orden.
- **OE6. Comprobar si la ventaja se conserva en vuelo simulado, cuando el dron se mueve según la caja que recibe, y cuánto cuesta mantenerla.** Se mide si la caja está sobre el objetivo al llegar la orden y después de ella. En la placa se miden el consumo y las imágenes por segundo.

La [[tab-3-1]] dice con qué medida se responde a cada uno. Los criterios proceden de los cuadernos de los experimentos, y la sección 4.8 explica cómo se fijaron y qué límites tienen. IoU@0,25 es la fracción de las respuestas cuya caja se solapa lo suficiente con la verdadera, y se define en la sección 4.5. En frío, el modelo empieza a localizar el objetivo al llegar la orden. Con la caja previa, o en caliente, lo ha localizado antes, y un *tracker* mantiene su caja. La caja sin espera es la verdadera, entregada en el instante de la orden: representa un modelo perfecto e instantáneo.

<!-- caption: Medida y criterio de cada objetivo específico. -->

| Objetivo | Medida | Criterio |
|---|---|---|
| OE1 | Memoria ocupada; IoU@0,25 en imágenes aéreas | Que el modelo cargue y responda; con menos de un 30 %, el ajuste es imprescindible |
| OE2 | IoU@0,25 antes y después de exportar | Al menos un 20 %; una pérdida de 2 puntos como máximo |
| OE3 | Tiempo por respuesta; IoU@0,25 | Menos tiempo; una pérdida de 2 puntos como máximo |
| OE4 | Secuencias de vídeo superadas en frío y con una caja sin espera, de 25 | Diferencia significativa |
| OE5 | Secuencias superadas con la caja previa, de 25; duración de la caja | 18 de 25, y más que en frío; 18 de 25 a los 16 s |
| OE6 | Vuelos superados con la caja previa y en frío, de 25; vatios e imágenes por segundo | Diferencia significativa; sin criterio previo para el coste |

La variante de los dos objetos tenía su propio criterio, 20 de 26 escenas. OE5 no se habría cumplido con menos de 18 secuencias. OE6 no se habría cumplido sin una diferencia significativa, que exige al menos 6 vuelos en los que solo acierte una de las dos condiciones, todos a favor de la caja previa. El capítulo 5 dedica una sección a cada objetivo, en este orden, y la sección 6.1 responde a cada uno.
