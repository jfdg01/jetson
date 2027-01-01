## Conclusiones

La conclusión de la tesis es que, en una placa de 8 GB, un modelo de visión y lenguaje sirve para iniciar un seguimiento, y no para reaccionar a tiempo. El modelo ajustado acierta el 62,6 % de las expresiones de un solo objeto, y su respuesta llega cuando el objetivo ya se ha movido. Desde arriba y a 45 m no distinguió el objetivo. Tener su caja antes de la orden y mantenerla reduce ese efecto, en vídeo con la caja del modelo y en simulación con la verdadera.

### La respuesta a cada objetivo específico

La [[tab-6-1]] resume las respuestas, y los párrafos siguientes las explican. Los resultados completos están en las secciones 5.1 a 5.6, una por objetivo.

<!-- caption: Respuesta a cada objetivo específico según el criterio de la sección 3.2. -->

| Objetivo | Respuesta | Resultado principal |
|---|---|---|
| OE1. Qué cabe y localiza sin ajuste | Caben, y los medidos en la placa no localizan | Cabe un modelo de 8 mil millones de parámetros; los dos VLM cuyo acierto se midió en la Parte I aciertan 0 de 50 |
| OE2. Un modelo que localice | Sí | 62,6 % de acierto en la Jetson, sin una pérdida apreciable al exportar |
| OE3. Reducir la latencia | Sí, si se conoce la zona | De 4,3 s a 1,9 s por respuesta con un recorte |
| OE4. El efecto de la espera | Es significativo | 3 de 25 secuencias en frío, y 23 de 25 con una caja sin espera |
| OE5. La caja previa a la orden | Sí, supera a la posterior | 21 de 25 en caliente, y 5 de 25 en frío; a los 16 s, 24 de 25 con la caja inicial verdadera |
| OE5. La variante con dos objetos | Sin confirmar | Al pedir el segundo objeto, 17 de 26 escenas, y 20 con un arreglo probado en las mismas escenas con las que se diseñó |
| OE6. El vuelo simulado y el coste | Sí, con la caja inicial verdadera | 23 de 25 vuelos en caliente, y 2 de 25 en frío; 5,65 W más que el reposo |

**OE1. Los modelos que caben y su acierto sin ajuste.** La memoria no fue el límite principal: Llama-3.1-8B cabe en la placa, y genera 7,75 *tokens* por segundo. El límite fue el acierto. Ninguno de los dos VLM medidos en la primera Parte, SmolVLM-256M y SmolVLM-500M, dio una sola caja correcta en 50 imágenes aéreas. Con menos de un 30 %, el ajuste fino pasaba a ser imprescindible. Los ajustes de SmolVLM-500M con imágenes aéreas llegaron como máximo al 19,5 %, por debajo del 20 % exigido. La respuesta vale para esos modelos: en la segunda Parte, Qwen2-VL-2B sin ajuste llegó al 30,3 % en la RTX 3090, con una imagen más grande.

**OE2. Un modelo ajustado que conserva su acierto.** Qwen2-VL-2B, ajustado con imágenes de dron, acierta el 59,5 % de los 439 ejemplos en la RTX 3090, y el 62,6 % en la Jetson tras exportarlo. La prueba de que la exportación conserva el acierto deja de ser significativa cuando se corrige por todas las pruebas de la tesis. Se puede decir que no se aprecia una pérdida, y no que las dos versiones sean equivalentes.

**OE3. La latencia y su reducción.** Con la imagen completa a 1.024 píxeles, casi todo el tiempo se va en leer la imagen. Una respuesta más corta ahorra unos 0,4 s, medidos a 512 píxeles, sin una pérdida de acierto apreciable: a 1.024 píxeles, el modelo de respuesta corta acierta el 63,1 %. El recorte alrededor de una posición conocida baja la respuesta de 4,3 s a 1,9 s, con un 85,2 % de acierto. Esa cifra supone un recorte centrado en el objetivo, y en ese caso devolver siempre el centro acierta aún más. Lo útil del recorte es que corrige una caja desviada: con desvíos de media caja y de una caja, el modelo sin exportar, en la RTX 3090, acierta más que conservar la caja. Para la primera localización, sin una zona conocida, siguen haciendo falta más de 4 s.

**OE4. El efecto de la espera.** En 25 secuencias de UAV123, la caja del modelo es correcta en la imagen enviada en 24, y solo en 4 lo sigue siendo al llegar. El sistema en frío supera 3 secuencias, y una caja verdadera sin espera, 23 (*p* corregida en toda la tesis = 0,0015). Un modelo que acertara más y tardara lo mismo no arreglaría este fallo.

**OE5. La caja previa a la orden.** Con la caja localizada 8 s antes de la orden y mantenida por SAM2, el sistema supera 21 de 25 secuencias, y calculándola después, 5 (*p* corregida en toda la tesis = 0,0023). Con la caja verdadera al inicio, la caja de SAM2 está sobre el objetivo en 24 de 25 secuencias a los 16 s y a los 24 s. SAM2 trabajó en la RTX 3090, con el ritmo limitado, y esa prueba no se repitió en la placa. En la Jetson se siguieron 30 secuencias enteras con otros tamaños de imagen: con el vídeo a 30 imágenes por segundo, SAM2 no alcanza el ritmo, y AsymTrack-B, un *tracker* más ligero, sí (sección 5.6). La variante de mantener dos objetos y entregar el pedido queda como una propuesta medida. Al pedir el objetivo funciona en 22 de 26 escenas. Al pedir el segundo objeto no llega a las 20 fijadas, y con el rescate, que vuelve a localizarlo durante la espera, llega justo.

**OE6. El vuelo simulado y el coste.** La ventaja se conserva cuando el dron se mueve según la caja: 23 de 25 vuelos en caliente frente a 2 de 25 en frío (*p* corregida en toda la tesis = 3,9·10⁻⁵). Los dos vuelos de una escena no vieron el mismo tráfico, y la diferencia se mantiene sin emparejarlos. La caja inicial fue la verdadera en las dos condiciones, y SAM2 trabajó en la RTX 3090 al ritmo de la placa. Por un defecto del simulador, el tráfico fue unas 2,3 veces más rápido de lo configurado, a unos 5 m/s. En la Jetson, mantener el objetivo cuesta 5,65 W más que el reposo, a 640 píxeles y con unas 6 imágenes por segundo.

En conjunto, el objetivo general se cumple por piezas. Se sabe hasta dónde llega la placa en cada una, y que tener la caja antes de la orden reduce el efecto de la latencia. No se ha probado un sistema completo que haga todo a la vez en la Jetson.

### Las limitaciones

La sección 5.8 detalla las amenazas a la validez. Cinco de ellas limitan lo que se puede concluir:

- **El sistema completo no se ha probado de extremo a extremo.** Las piezas se midieron por separado, y varias pruebas usaron la RTX 3090. La configuración que se recomienda no ha volado, ni siquiera en simulación.
- **La comparación usa el frío más sencillo.** El dron espera inmóvil, y SAM2 empieza con una caja vieja. Un sistema en frío mejor diseñado reduciría la diferencia, y no se midió cuánto. Se defiende la dirección del resultado, y no su tamaño.
- **El sistema no anticipa la orden.** En las pruebas, el objetivo se conoce de antemano. Un operador tendría que describirlo antes de necesitarlo.
- **La pérdida del objetivo no está resuelta.** La identidad tras una oclusión solo se probó en simulación. Una comprobación del color rechazó un señuelo de otro tono, y no puede separar dos objetos iguales. Con vídeo real se probó a detectar la pérdida a partir de la confianza del *tracker*, y la mejora no fue significativa (sección 5.6).
- **Las condiciones son limitadas.** Los vuelos son simulados y de un solo cruce, y los objetivos van a pocos metros por segundo. El límite medido con el VLM dentro del lazo es de 2,5 m/s.

### El trabajo futuro

Las líneas siguientes van en orden. Las primeras comprueban el resultado principal, y las últimas lo amplían.

1. **Una condición en frío mejor.** Consiste en repetir la comparación con un sistema que siga la zona del objetivo antes de la orden, o que ponga SAM2 al día con las imágenes guardadas durante la espera. Es la prueba que más puede cambiar el tamaño del resultado.
2. **El sistema completo en la placa.** Se trata de volar en simulación con el VLM y SAM2 en la Jetson y con la configuración final, y de sincronizar el simulador con el reloj. El VLM necesitaría antes un ajuste con imágenes tomadas desde arriba, porque no distinguió al objetivo a 45 m.
3. **La detección de la pérdida.** Exige una señal mejor que la confianza del *tracker* para indicar cuándo la caja ya no está sobre el objetivo, y más secuencias reales con oclusiones para medirla.
4. **La selección entre candidatos.** Necesita escenas nuevas, distintas de las que sirvieron para diseñar el rescate, y órdenes redactadas de otra forma que la descripción guardada.
5. **Otros modelos.** Qwen3-VL [@bai2025qwen3vl] y Rex-Omni [@jiang2025rexomni] no se probaron, y falta saber si caben y cuánto tardan en la placa. Un modelo más rápido acorta la espera, y cambia el tamaño de la ventaja de la caja previa. En el seguimiento, falta medir AsymTrack-B con el VLM trabajando a la vez, y su consumo.
6. **Un dron real y objetivos rápidos.** Un vuelo real añade el viento, la vibración y la radio.

La última línea tiene un límite que se puede estimar. Un objetivo a 200 km/h recorre 20,7 m entre dos imágenes de SAM2 a 2,69 imágenes por segundo, y 269 m durante una primera localización de 4,85 s. Con una cámara supuesta de 60° de campo de visión y 1.920 píxeles de ancho, si el objetivo cruza a 200 m se desplaza unos 170 píxeles entre dos imágenes. Cruza el campo de visión entero en unos 4 s, y desde el centro sale en unos 2 s. Si se acerca de frente, solo aumenta de tamaño: un 5 % por imagen a 400 m, y un 70 % a 50 m. Son estimaciones geométricas, y no medidas. Indican que a esa velocidad la primera localización no puede depender de un modelo de más de 4 s, y que el seguimiento necesitaría un ritmo mayor o un objetivo que no cruce la imagen.
