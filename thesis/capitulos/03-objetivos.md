## Objetivos

### El objetivo general

El objetivo general es medir hasta dónde puede una placa de 8 GB, con un modelo de visión y lenguaje ejecutado a bordo, iniciar y mantener el seguimiento de un objetivo descrito con una frase, y diseñar una forma de uso que reduzca el efecto de su latencia.

El trabajo se limita a tres condiciones. Los modelos se ejecutan en una Jetson Orin Nano de 8 GB a 15 W, sin conexión con un servidor externo. El operador describe el objetivo con texto, y el sistema trabaja con las imágenes de una sola cámara. La validación se hace con imágenes, con vídeos grabados y en simulación, y no con un dron real.

### Los objetivos específicos

El objetivo general se divide en seis objetivos específicos. Cada uno corresponde a una Parte del trabajo, y se formula como una pregunta que se puede responder con datos. Las preguntas no se fijaron todas al principio: cada Parte partió de lo que la anterior había dejado sin resolver.

- **OE1. Establecer qué modelos caben en la placa y si alguno localiza sin ajuste.** Se miden la velocidad y la memoria de varios modelos, y su acierto al localizar un objeto a partir de una frase.
- **OE2. Obtener un modelo que localice objetivos en imágenes aéreas y conserve su acierto en la placa.** Se ajusta un modelo con imágenes de dron, y se compara antes y después de exportarlo.
- **OE3. Medir la latencia de cada localización y reducirla sin perder acierto.** Se separa el coste de leer la imagen del coste de escribir la respuesta, y se prueban una respuesta más corta y un recorte.
- **OE4. Cuantificar qué efecto tiene la espera de la primera localización en un seguimiento completo.** Se une el modelo con un segundo modelo que mantiene la caja, y se comprueba si la caja sigue siendo válida al llegar.
- **OE5. Comprobar si tener la caja antes de la orden evita ese efecto, y durante cuánto tiempo se puede mantener.** Se explora también la elección entre varios candidatos.
- **OE6. Comprobar si la ventaja se conserva con un dron simulado que obedece, y cuánto cuesta mantener la caja.** Se mide la entrega en vuelo, y el consumo y el ritmo en la placa.

El capítulo 5 dedica una sección a cada objetivo, en este orden. La sección 6.1 responde a cada uno.
