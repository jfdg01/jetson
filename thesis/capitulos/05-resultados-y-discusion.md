## Resultados y discusión

### La exploración de la placa y el primer ajuste fino

El trabajo experimental se divide en seis Partes consecutivas, y cada sección de este capítulo recoge una. La primera Parte responde a dos preguntas. La primera es qué modelos de lenguaje caben en la Jetson, a qué velocidad y con qué consumo. La segunda es si un VLM pequeño localiza un objetivo visto desde el aire a partir de su descripción, y si un ajuste fino le enseña a hacerlo cuando no sabe.

La respuesta a la primera es que caben modelos de hasta 8.000 millones de parámetros, y que uno de 3.000 millones genera unos 15 *tokens* por segundo (tok/s) con un pico de unos 13 W. La respuesta a la segunda es negativa: ningún modelo de esta Parte alcanza el umbral fijado para imágenes aéreas. El intento deja, a cambio, dos observaciones que condicionan el resto de la tesis: la exportación de un modelo a otro motor de inferencia puede costar más que su cuantización, y un conjunto de entrenamiento con varias respuestas correctas para la misma entrada puede acabar en un modelo que siempre responde lo mismo.

Salvo que se indique otra cosa, las medidas de la Jetson se hicieron a 15 W con los relojes fijados, con llama.cpp en su *commit* `57fe1f0` [@llamacpp57fe1f0] y con el modelo entero en la GPU (`-ngl 99`).

#### El techo de referencia

El primer experimento buscó un techo de referencia: cuántos *tokens* por segundo genera la Jetson con un LLM de uso general, y con qué potencia. Se eligió Llama-3.2-3B-Instruct [@meta2024llama32], cuantizado a Q4_K_M. Con `llama-bench` [@llamabench57fe1f0] se midieron las dos fases de la generación: el *prefill* de 512 *tokens* y el *decode* de 128 *tokens*, en 5 repeticiones. Se midió también un *decode* sostenido de 512 *tokens*, en 3 repeticiones. La potencia y la temperatura se leyeron con `tegrastats` [@nvidia2026tegrastats]. La [[tab-5-1]] recoge el resultado.

<!-- caption: Rendimiento, potencia y temperatura de Llama-3.2-3B-Instruct Q4_K_M en la Jetson a 15 W. El rendimiento es la media ± la desviación típica entre repeticiones, y la potencia es la de la placa entera, medida cada segundo. -->
| Medida | Valor |
|---|---|
| *Prefill* (512 *tokens*) | 570,0 ± 2,4 tok/s |
| *Decode* (128 *tokens*) | 14,61 ± 0,00 tok/s |
| *Decode* sostenido (512 *tokens*) | 14,53 ± 0,02 tok/s |
| Potencia en reposo, media | 5,24 W |
| Potencia en *decode*, pico | 13,6 W |
| Temperatura máxima del procesador | 66,9 °C |
| Energía por *token* (*decode* sostenido, potencia de pico) | 0,94 J |

El *prefill* es 39 veces más rápido que el *decode*, así que la generación es la fase que limita una respuesta larga. El consumo de la tabla se calcula con el pico y no con la media, porque el registro de potencia incluye la carga del modelo y los huecos entre repeticiones, que rebajan la media a 12,5 W.

#### El tamaño del modelo y la velocidad

Un segundo experimento repitió la medida con diez modelos de cinco familias, de 500 a 8.000 millones de parámetros, todos en Q4_K_M: Qwen2.5 [@qwen2024qwen25], Llama 3.1 [@grattafiori2024llama3] y 3.2 [@meta2024llama32], Gemma 2 [@gemma2024gemma2], Phi-3.5 [@abdin2024phi3] y Mistral [@jiang2023mistral]. La hipótesis previa era que el ancho de banda de la memoria limita el *decode*. En ese caso, la velocidad es inversamente proporcional al tamaño de los pesos, porque cada *token* generado obliga a leerlos enteros. La [[tab-5-2]] muestra las medidas, con el tiempo hasta el primer *token* (TTFT, *time to first token*).

<!-- caption: Diez modelos en Q4_K_M en la Jetson a 15 W. El prefill y el decode son la media de 5 repeticiones. TTFT es el tiempo hasta el primer token, con una sola medida por modelo. El TTFT y la memoria se midieron con un contexto de 4.096 tokens. La energía por token es la de la placa entera, con la potencia de pico. -->
| Modelo | Pesos (GB) | *Prefill* (tok/s) | *Decode* (tok/s) | TTFT (ms) | Memoria máxima (MB) | Energía (J/token) |
|---|---|---|---|---|---|---|
| Qwen2.5-0.5B | 0,39 | 3.027 | 71,52 | 38 | 2.637 | 0,157 |
| Llama-3.2-1B | 0,80 | 1.534 | 35,07 | 49 | 3.497 | 0,380 |
| Qwen2.5-1.5B | 0,98 | 1.098 | 26,56 | 59 | 2.872 | 0,444 |
| Gemma-2-2B | 1,70 | 728 | 15,98 | 85 | 5.818 | 0,824 |
| Qwen2.5-3B | 1,92 | 559 | 14,91 | 91 | 3.180 | 0,842 |
| Llama-3.2-3B | 2,01 | 570 | 14,60 | 85 | 3.719 | 0,863 |
| Phi-3.5-mini | 2,39 | 432 | 13,15 | 114 | 4.693 | 0,995 |
| Mistral-7B | 4,37 | 253 | 8,39 | 190 | 5.488 | 1,639 |
| Qwen2.5-7B | 4,68 | 266 | 7,89 | 202 | 5.465 | 1,749 |
| Llama-3.1-8B | 4,91 | 245 | 7,75 | 204 | 5.953 | 1,795 |

Los datos siguen la tendencia que predice la hipótesis, y no la proporción exacta. Entre el modelo menor y el mayor, el tamaño de los pesos se multiplica por 12,5 y la velocidad se divide por 9,2. La [[fig-5-1]] sitúa cada modelo por su tamaño y su velocidad en escala logarítmica, y los diez puntos del barrido general caen casi sobre una recta. El producto del tamaño por la velocidad, que estima los bytes leídos por segundo, va de 26 a 38 GB/s y crece en los modelos grandes. Con un único límite de ancho de banda sería constante, así que en los modelos pequeños pesa también un coste por *token* que no depende del tamaño. El ancho de banda real de la placa no se midió. Dos modelos de familias distintas y tamaño parecido rinden casi igual: Qwen2.5-3B y Llama-3.2-3B difieren en un 2 %.

<!-- caption: Velocidad de decode (128 tokens) frente al tamaño de los pesos, en escala logarítmica en los dos ejes. Jetson a 15 W, llama.cpp 57fe1f0. -->
![](../figuras/decode_y_tamano.png)

La misma figura incluye cuatro modelos de la familia Gemma, dos de Gemma 3 [@gemma2025gemma3] y dos de Gemma 4 [@google2026gemma4], medidos después con otras cuantizaciones. Los dos de Gemma 4 son más rápidos que los modelos de su tamaño. Gemma-4-E2B ocupa algo más que Gemma-3-4B, 3,33 GB frente a 3,15 GB, y sin embargo genera 20,44 tok/s frente a 12,15 tok/s. Los modelos E de Gemma 4 guardan una parte de sus parámetros en tablas de las que cada *token* solo consulta una fila [@google2026gemma4]. La explicación más probable es que la velocidad depende de los bytes que se leen por *token*, y no de los que ocupa el modelo. Los bytes leídos no se midieron, y la cuantización de estos modelos no es la del barrido general.

La energía por *token* crece con el tamaño en los diez modelos. Este orden contradice la segunda hipótesis previa. Se esperaba que los modelos de 2.000 a 3.000 millones de parámetros fueran los más eficientes, y el más eficiente es el menor.

El límite de tamaño lo pone la memoria. Los diez modelos cargaron con un contexto de 4.096 *tokens*, y el más ajustado, Llama-3.1-8B, dejó libres 1.654 MB como máximo. Gemma-3-12B no cargó: la reserva de 8.068 MB falló, y falló también la de 5.419 MB al dejar en la GPU solo 28 capas. Las cifras de memoria son una cota inferior, porque los pesos se cargan como un archivo proyectado en memoria y `tegrastats` no cuenta las páginas que no se han leído.

Dos cautelas acompañan a la tabla. El TTFT se midió con *prompts* de 12 a 14 *tokens*, así que es una cota inferior para un *prompt* real. Los modelos se compararon por su velocidad y su consumo, y no por la calidad de sus respuestas.

#### El tamaño del modelo y la imagen

El siguiente experimento pasó de los LLM a los VLM. Se envió a cinco modelos una imagen con una orden, y se midió el tiempo de la respuesta, de 50 *tokens* como máximo, con 5 pasadas tras el calentamiento, repartidas entre 3 imágenes. Los dos modelos Gemma 4 se midieron con el razonamiento desactivado (`--reasoning off`), porque con él agotaban la respuesta sin escribir el JSON. El objetivo fijado de antemano era una frecuencia de 0,5 a 2 Hz. La [[tab-5-3]] muestra el resultado.

<!-- caption: Tiempo de respuesta de cinco VLM a una imagen y una orden, en la Jetson a 15 W. Es la mediana ± la desviación típica de 5 pasadas repartidas entre 3 imágenes. -->
| Modelo | Cuantización | Tiempo por imagen (ms) | Frecuencia (Hz) | Memoria máxima (MB) |
|---|---|---|---|---|
| SmolVLM-256M | Q8_0 | 304 ± 65 | 3,29 | 1.777 |
| SmolVLM-500M | Q8_0 | 338 ± 148 | 2,96 | 2.241 |
| Gemma-4-E2B | q4_0 | 2.035 ± 611 | 0,49 | 4.616 |
| Gemma-4-E4B | q4_0 | 2.963 ± 576 | 0,34 | 6.444 |
| Gemma-3-4B | q4_0 | 9.576 ± 98 | 0,10 | 6.414 |

En las tres imágenes de la prueba, los modelos rápidos no son los que mejor describen el objeto. Los dos SmolVLM [@marafioti2025smolvlm] superan el objetivo de frecuencia, pero sus respuestas fallan a menudo: SmolVLM-256M no forma un JSON coherente, y SmolVLM-500M acierta la clase del objeto solo algunas veces. Gemma-3-4B identifica bien la clase del objeto, no siempre da su color, y tarda más de 9 s. Esta lectura de la calidad es una inspección manual de tres imágenes, y no una medida. Los modelos lentos se descartaron por su latencia, y quedó por medir la precisión de los rápidos.

#### El *grounding* sin ajuste fino

La precisión se midió con RefDrone [@refdrone], un conjunto de expresiones referidas a objetos vistos desde un dron. Se tomaron 50 elementos de su partición de validación, con un solo objetivo cada uno, y se pidió la caja del objetivo en JSON. El criterio previo decía que un acierto IoU@0,25 inferior al 30 % haría imprescindible el ajuste fino.

SmolVLM-256M no produjo ninguna caja legible en los 50 intentos. SmolVLM-500M produjo 2, y ninguna acertó. Para cada modelo, el intervalo de Wilson al 95 % de 0 aciertos de 50 es [0; 0,071]. Las otras 48 respuestas de SmolVLM-500M tienen forma de caja, pero su sintaxis no es la de un JSON válido o sus coordenadas son imposibles. El resultado dice que el modelo no sirve sin ajuste para esta tarea, y no mide su capacidad de localización por separado.

PaliGemma 2 [@google2024paligemma2], el candidato previsto con mejor capacidad de localización, quedó fuera, porque el *commit* `57fe1f0` de llama.cpp no lo admitía.

#### El lazo de control sin modelo

En paralelo se comprobó el resto del sistema sin VLM. En una simulación de ArduCopter [@ardupilot], ejecutada en un PC y no en la Jetson, una posición exacta del objetivo alimentó al *tracker*, al controlador y a las órdenes de vuelo. El lazo corrió a 19,99 Hz y mantuvo el objetivo a 12,9 píxeles de media de su referencia, por debajo del umbral de 50 píxeles, en 3 pruebas de 60 s. Las tres pruebas repiten el mismo recorrido, así que cuentan como un solo escenario. Demuestran que el lazo se puede cerrar, y no permiten estimar en qué proporción de los vuelos lo haría.

La prueba siguiente sustituyó la posición exacta por las cajas de SmolVLM-500M, y se retiró. La cámara simulada apuntaba al cielo por un signo equivocado, y la reproducción posterior de la misma escena da un gris uniforme en todas las imágenes. No se guardó ninguna imagen de la prueba original. El plan preveía que el modelo sin ajuste no mantendría el objetivo. El resultado fue ese, y por eso el fallo de la cámara pasó inadvertido. Sus cifras no se citan, porque no miden al modelo. La pregunta quedó sin respuesta en esta Parte, y los vuelos de la sección 5.6 tampoco la responden, porque parten de la caja verdadera.

#### El ajuste fino en tres intentos

El ajuste fino se hizo sobre SmolVLM-500M con LoRA [@hu2022lora], en una RTX 3090 y con el codificador de imagen congelado. Los tres intentos comparten el rango 16, el factor de escala 32, un lote efectivo de 16 y una imagen reducida a 512 píxeles en su lado mayor. La tasa de aprendizaje fue de 2·10⁻⁴ en los dos primeros y de 1·10⁻⁴ en el tercero. La [[tab-5-4]] los resume. Cada intento se evaluó con ejemplos de validación de su propio conjunto, así que las filas no se comparan entre sí: cada una se compara con su umbral.

<!-- caption: Tres ajustes finos sucesivos de SmolVLM-500M, evaluados sin exportar en la RTX 3090, con 200 ejemplos de la partición de validación del conjunto de cada fila. El umbral se fijó antes de cada intento. -->
| Intento | Datos de entrenamiento | Ejemplos y épocas | Coordenadas | Respuestas legibles | IoU@0,25 | Umbral |
|---|---|---|---|---|---|---|
| Primero | RefDrone, todas las expresiones | 46.874 × 1 | Píxeles | 100 % | 1,0 % (2/200) | 30 % |
| Segundo | RefCOCO | 50.000 × 1 | De 0 a 1.000 | 100 % | 82,5 % (165/200) | 30 % |
| Tercero | RefDrone, expresiones de una sola caja | 4.101 × 3 | De 0 a 1.000 | 100 % | 19,5 % (39/200) | 20 % |

El primer intento enseñó el formato y no la tarea. El modelo devolvió siempre un JSON correcto, con una caja casi constante: en una inspección de 5 ejemplos, 4 expresiones distintas sobre la misma imagen recibieron la misma caja. Se identificaron dos causas probables. En RefDrone, una expresión señala a menudo varios objetos, y cada una de sus cajas se usó como un ejemplo separado. La misma entrada tenía entonces varias respuestas correctas y distintas. La segunda causa es la escala: el objeto mediano medía unos 16 píxeles, y la salida se pedía en píxeles de la imagen.

El segundo intento cambió a la vez los datos, las coordenadas y las capas adaptadas. RefCOCO [@kazemzadeh2014referit; @yu2016refcoco] tiene un solo objeto por expresión, las coordenadas pasaron a una escala de 0 a 1.000, y LoRA se extendió de las capas de atención a las del perceptrón. El acierto subió al 82,5 % en imágenes a ras de suelo. El resultado muestra que el modelo puede aprender la tarea, y no separa cuánto aporta cada cambio.

El tercer intento partió del segundo y volvió a RefDrone, solo con las 4.101 expresiones de entrenamiento que tienen una única caja. Antes de ese ajuste, el modelo del segundo intento, exportado a Q8_0, acertaba 1 de 50 en imágenes aéreas, según la medida de la subsección siguiente. En tres épocas, el acierto pasó del 12,5 % al 16,0 % y al 19,5 %. El umbral de este intento se fijó en el 20 % antes de entrenar. El plan del primer intento distinguía un objetivo, el 30 %, y un mínimo aceptable, el 20 %, y el tercero tomó el mínimo. Equivale a 40 aciertos de 200, y el modelo se quedó en 39. La diferencia es de un solo ejemplo, y el intervalo de Wilson al 95 %, [0,146; 0,255], contiene el umbral. Los datos no permiten decir si el modelo está por encima o por debajo. La regla fijada de antemano obliga a contarlo como no superado, y el modelo no se exportó para el dron.

#### El coste de la exportación

El modelo del segundo intento se exportó al formato GGUF para ejecutarlo en la Jetson. El criterio previo admitía una pérdida de 5 puntos porcentuales. La [[tab-5-5]] compara las tres versiones sobre los mismos 100 ejemplos de RefCOCO. La versión sin exportar elige siempre el *token* más probable, y las dos exportadas usan el muestreo aleatorio que llama.cpp aplica por defecto.

<!-- caption: Acierto del mismo modelo ajustado antes y después de su exportación, en los mismos 100 ejemplos de validación de RefCOCO. -->
| Versión | Motor y máquina | IoU@0,25 | IoU media |
|---|---|---|---|
| Sin exportar, 16 bits | transformers, RTX 3090 | 85/100 | 0,567 |
| GGUF, F16 | llama.cpp, Jetson | 62/100 | 0,323 |
| GGUF, Q8_0 | llama.cpp, Jetson | 55/100 | 0,312 |

La pérdida total es de 30 puntos, seis veces la admitida, y es significativa tras la corrección de Holm en su familia de pruebas (McNemar exacta, *p* = 0,00013; *p* corregida = 0,00054). El acierto de cada ejemplo del modelo original no se conservó, y la prueba usa el emparejamiento menos favorable que admiten los totales. El valor *p* es, por tanto, una cota superior.

La cuantización no explica esa pérdida. La versión F16 conserva los pesos casi intactos y ya pierde 23 puntos. Los 7 puntos que separan F16 de Q8_0 no se distinguen del ruido con 100 ejemplos (17 pares a favor de F16 y 10 a favor de Q8_0, *p* = 0,25). La mayor parte de la pérdida aparece, por tanto, al pasar de un motor de inferencia al otro, y ese paso incluye el cambio en la forma de elegir cada *token*. La hipótesis principal es la preparación de la imagen, que los dos motores hacen de forma distinta para esta arquitectura, y no se aisló con una prueba propia. La Parte siguiente repite la medida con la misma forma de elegir en todas las versiones.

El modelo exportado en Q8_0 se probó también sobre los 50 elementos aéreos de RefDrone, en la Jetson a 15 W sin fijar los relojes. Acertó 1 de 50, con un intervalo de Wilson al 95 % de [0,004; 0,105]. La cifra comparable en imágenes a ras de suelo es la del mismo archivo, 55 de 100, y no el 82,5 % del modelo sin exportar. Entre las dos medidas cambian a la vez el dominio, el tamaño de los objetos y el conjunto de datos, y la diferencia no se puede atribuir a uno solo. Con este archivo, el acierto a ras de suelo no se conserva en las imágenes aéreas.

#### Lo que esta Parte deja decidido

Esta Parte no produjo un modelo útil para el dron, y fijó tres decisiones para la siguiente:

- **El modelo base cambia.** SmolVLM pierde demasiado al exportarse, y la fidelidad de la exportación pasa a comprobarse antes de entrenar.
- **El dato se audita primero.** Solo se entrena con expresiones que tienen una única respuesta correcta.
- **La resolución entra como variable.** Los tres intentos redujeron la imagen a 512 píxeles, y los objetos aéreos quedaron en unos pocos píxeles. El efecto de la resolución se mide en la Parte siguiente.

### El *grounding* de una sola imagen

La segunda Parte pregunta si un VLM ajustado localiza un objetivo en una sola imagen aérea, y si conserva ese acierto al ejecutarse en la Jetson. La respuesta es afirmativa en la primera mitad y más débil en la segunda. Qwen2-VL-2B, con la imagen a 1.024 píxeles y un ajuste fino con LoRA, localiza el objetivo en el 59,5 % de los ejemplos, frente al umbral del 20 %. Su versión Q8_0 llega al 62,6 % en la placa. No se aprecia una pérdida, pero la prueba que lo respalda tiene un margen estrecho.

El método invierte el orden de la Parte anterior. Antes de entrenar se comprobaron, en este orden, la exportación del modelo base, los datos y la resolución de la imagen. Cada fase tenía su pregunta escrita de antemano, y su resultado decidía la siguiente.

Un ejemplo es, en toda la sección, una imagen con una expresión que señala un solo objeto. El acierto se decide con IoU@0,25, y una respuesta ilegible cuenta como fallo. La respuesta se genera siempre con el *token* más probable en cada paso.

#### La elección del modelo base

La primera criba fue la posibilidad de exportar el modelo. Se consideraron cuatro candidatos: SmolVLM-500M, PaliGemma 2 [@google2024paligemma2], Florence-2 [@microsoft2024florence2] y Qwen2-VL-2B [@wang2024qwen2vl]. El *commit* `57fe1f0` de llama.cpp no tiene código para el codificador de imagen de PaliGemma 2 ni para el de Florence-2, y los dos quedaron fuera sin gastar tiempo de GPU.

La segunda criba midió los dos restantes sin ajuste, con 100 ejemplos de RefCOCO, en la RTX 3090 y con la imagen a 512 píxeles. Qwen2-VL-2B acertó 15 de 100, con un intervalo de Wilson al 95 % de [0,093; 0,233]. SmolVLM-500M no acertó ninguno, con un intervalo de [0; 0,037]. Los dos responden mal al formato pedido: solo se pudo leer el 24 % de las respuestas del primero y el 9 % de las del segundo. La instrucción y el lector de respuestas son los del resto de la Parte, en la que Qwen2-VL-2B responde casi siempre con una caja legible sobre RefDrone. No se investigó la causa de esa diferencia entre conjuntos. Tampoco se explica la distancia con el 87,6 % que publican los autores del modelo en la validación de RefCOCO (sección 2.2). Entre las dos medidas cambian la resolución, la instrucción, el lector y los ejemplos, y aquí tres de cada cuatro respuestas fueron ilegibles. El 15 % describe por eso al modelo con este formato, y no su capacidad. Se eligió Qwen2-VL-2B por ese acierto y porque admite imágenes de cualquier tamaño. Tiene cuatro veces más parámetros, así que la diferencia no se puede atribuir solo a su arquitectura.

En su momento se dio un tercer motivo, una pérdida de exportación menor que la de SmolVLM-500M, que los datos no sostienen por sí solos. Qwen2-VL-2B pasó de 15 aciertos a 13 en F16 y a 14 en Q8_0, y una diferencia de uno o dos ejemplos no se distingue del ruido. En la misma fase se repitió la medida del SmolVLM-500M ajustado con RefCOCO, y la pérdida reapareció: 85 de 100 sin exportar, 69 en F16 y 67 en Q8_0. Aquí llama.cpp corrió en la CPU de un PC, y todas las versiones eligieron el *token* más probable. La pérdida aparece, por tanto, también fuera de la placa y sin el muestreo aleatorio. Es de 18 puntos, y no de los 30 de la [[tab-5-5]]. Entre las dos medidas cambian la máquina, el número de ejemplos y la forma de elegir cada *token*, y no se midió cuánto aporta cada cambio.

#### La auditoría de los datos

La segunda fase contó cuántas cajas tiene cada expresión y cuánto miden los objetos, sin modelo y sin GPU. La [[tab-5-6]] resume el recuento.

<!-- caption: Recuento de cajas por expresión y tamaño mediano de los objetos. El tamaño es la raíz cuadrada del área de la caja, con la imagen reducida a 512 píxeles en su lado mayor. -->
| Conjunto | Expresiones | Cajas por expresión, media | Expresiones con una sola caja | Tamaño mediano (píxeles) |
|---|---|---|---|---|
| RefDrone, entrenamiento | 12.339 | 3,80 | 4.101 (33,2 %) | 15,9 |
| RefDrone, validación | 1.421 | 3,33 | 439 (30,9 %) | 14,6 |
| RefCOCO, validación | 2.000 | 1,00 | 2.000 (100 %) | 172,0 |

Dos de cada tres expresiones de RefDrone con alguna caja señalan varios objetos, y una llega a 242. Las que no tienen ninguna, 683 de entrenamiento y 7 de validación, quedan fuera de la tabla. Es la condición que el primer ajuste fino de la Parte anterior pasó por alto. Se conservaron solo las expresiones con una única caja: 4.101 para entrenar y 439 para evaluar. El filtro resuelve la ambigüedad y estrecha la pregunta, porque el sistema se evalúa solo con órdenes que tienen un único objetivo posible.

El tamaño es la otra diferencia. El objeto mediano de RefDrone mide unos 15 píxeles a esa resolución, unas once veces menos que el de RefCOCO. El filtro favorece a los objetos grandes: los 439 evaluados tienen una mediana de 22 píxeles, frente a los 15 del conjunto entero.

Los 439 ejemplos proceden de 316 imágenes distintas, y dos expresiones sobre la misma imagen no son independientes. Las pruebas y los intervalos de esta sección usan por eso un tamaño efectivo de 316 en los resultados sobre RefDrone.

#### La resolución de la imagen

La tercera fase midió el modelo base, sin ajuste, con cuatro tamaños máximos del lado mayor de la imagen. El modelo admite imágenes de cualquier tamaño [@wang2024qwen2vl], así que solo cambia el detalle que recibe. La medida se hizo en la RTX 3090, sobre los 439 ejemplos. La [[tab-5-7]] recoge las cuatro medidas, y la [[fig-5-2]] las sitúa junto al resultado del ajuste fino.

<!-- caption: Acierto de Qwen2-VL-2B sin ajuste según el lado mayor máximo de la imagen, en 439 ejemplos de validación de RefDrone (RTX 3090, 16 bits). El tamaño mediano es el de los 439 objetos evaluados. -->
| Lado mayor (píxeles) | Tamaño mediano del objeto (píxeles) | Respuestas legibles | IoU@0,25 | IoU media |
|---|---|---|---|---|
| 512 | 22,2 | 100,0 % | 4,1 % (18/439) | 0,031 |
| 768 | 33,3 | 100,0 % | 10,7 % (47/439) | 0,065 |
| 1.024 | 43,8 | 91,8 % | 30,3 % (133/439) | 0,202 |
| 1.280 | 52,4 | 92,0 % | 38,7 % (170/439) | 0,313 |

<!-- caption: Acierto de Qwen2-VL-2B en 439 ejemplos de validación de RefDrone según el lado mayor máximo de la imagen. Las barras son intervalos de Wilson al 95 % con un tamaño efectivo de 316 imágenes. -->
![](../figuras/resolucion_y_acierto.png)

El acierto se multiplica por 9,4 entre 512 y 1.280 píxeles, sin tocar los pesos del modelo. A 1.024 píxeles, el modelo sin ajuste ya supera el umbral del 20 % (binomial exacta con *n* efectiva de 316, *p* = 7,8·10⁻⁶; *p* corregida por Holm en su Parte = 1,6·10⁻⁵). El resultado responde a la pregunta que dejó abierta la Parte anterior, con una reserva: muestra que la resolución limita a Qwen2-VL-2B, y no se repitió con SmolVLM-500M.

Se eligió 1.024 píxeles para el resto de la Parte. Es una decisión de diseño, sin un criterio numérico previo. El salto mayor, de 19,6 puntos, está entre 768 y 1.024, y ese tamaño alcanza el 78 % del acierto de 1.280 píxeles. Una imagen mayor alarga además el *prefill*, pero en esta fase no se midió la latencia, que se mide en la Parte siguiente. La curva no llega a estabilizarse, y su último tramo subestima el efecto de la resolución: 102 de los 439 ejemplos usan imágenes de 960 píxeles de ancho, que no se amplían, y son idénticos a 1.024 y a 1.280.

#### El ajuste fino

La cuarta fase ajustó Qwen2-VL-2B con LoRA sobre las 4.101 expresiones de una sola caja, con la imagen a 1.024 píxeles y en la RTX 3090. Se usaron el rango 16, un factor de escala 32, una tasa de aprendizaje de 2·10⁻⁴, un lote efectivo de 16 y tres épocas. LoRA se aplicó a las capas de atención y del perceptrón del modelo de lenguaje, y el codificador de imagen quedó congelado. Se entrenó el 0,83 % de los parámetros, unos 18,5 millones, en 1,8 horas.

El modelo ajustado acertó 261 de 439, el 59,5 %, y todas sus respuestas fueron legibles. El resultado supera el umbral del 20 % (binomial exacta con *n* efectiva de 316, *p* = 3,7·10⁻⁵³). La mejor caja fija, elegida a propósito sobre los propios ejemplos evaluados, acierta 13 de 439, el 3,0 %, así que el resultado no se explica por la posición habitual de los objetos. Sobre los mismos ejemplos y a la misma resolución, el modelo base había acertado 133. Una parte de la mejora es de formato, porque el modelo base dejaba un 8 % de respuestas ilegibles, pero ese 8 % no cubre los 29 puntos de diferencia.

La comparación con el 19,5 % de la Parte anterior no separa las causas. Entre los dos resultados cambian el modelo, la resolución, la tasa de aprendizaje, el punto de partida y el número de ejemplos evaluados. Lo que sí está medido por separado, dentro de Qwen2-VL-2B, es el efecto de la resolución, del 4,1 % al 30,3 %, y el del ajuste a 1.024 píxeles, del 30,3 % al 59,5 %.

#### La exportación a la Jetson

La última fase exportó el modelo ajustado a GGUF y repitió la evaluación en la Jetson, a 15 W y con los relojes fijados. Se usó el mismo *commit* de llama.cpp, con el modelo entero en la GPU, un solo hueco de petición y la caché de *prompts* desactivada, porque la configuración por defecto agotaba la memoria. El criterio previo admitía una pérdida de 2 puntos, es decir, un mínimo del 57,5 %. La [[tab-5-8]] compara las tres versiones.

<!-- caption: Acierto del modelo ajustado antes y después de su exportación, en los mismos 439 ejemplos de validación de RefDrone y con la imagen a 1.024 píxeles. El tamaño es el del modelo de lenguaje, sin el codificador de imagen, que está en F16 en las dos versiones y ocupa 1,33 GB más. -->
| Versión | Motor y máquina | Tamaño (GB) | IoU@0,25 | IoU media |
|---|---|---|---|---|
| Sin exportar, 16 bits | transformers, RTX 3090 | — | 59,5 % (261/439) | 0,451 |
| GGUF, F16 | llama.cpp, Jetson | 3,09 | 62,2 % (273/439) | 0,466 |
| GGUF, Q8_0 | llama.cpp, Jetson | 1,65 | 62,6 % (275/439) | 0,468 |

La versión Q8_0 supera el mínimo del 57,5 % (binomial exacta con *n* efectiva de 316, *p* = 0,036, igual tras la corrección de Holm en su Parte). El mínimo se fijó a partir del 59,5 % medido, y la prueba lo trata como un valor exacto. El margen es estrecho: con una corrección conjunta de todas las pruebas de la tesis, el resultado deja de ser significativo.

Las dos versiones exportadas aciertan más que el modelo original, con 12 y 14 ejemplos de ventaja. No es una mejora demostrada. El acierto de cada ejemplo no se conservó, así que no se puede hacer la prueba pareada que diría si la diferencia cabe en el azar. Tampoco se planteó una prueba de equivalencia. Los datos admiten una conclusión limitada: no se aprecia una pérdida al exportar. Tampoco aparece con este modelo la pérdida de 18 puntos que SmolVLM-500M mostró al elegir el *token* más probable, aunque entre las dos medidas cambian también los datos y la resolución.

Se eligió Q8_0 para la placa, porque ocupa cerca de la mitad que F16 y acierta dos ejemplos más.

#### Lo que esta Parte deja decidido

Esta Parte entrega un modelo que localiza un objetivo en una imagen aérea y que se ejecuta en la Jetson sin una pérdida apreciable. Cuatro límites acompañan a ese resultado:

- **La validación hizo también de prueba.** Los mismos 439 ejemplos sirvieron para elegir la resolución y para dar el resultado final. No se usó la partición de prueba de RefDrone, y el 59,5 % puede ser algo optimista. Las épocas se fijaron de antemano, y el acierto en validación apenas cambió entre la primera y la tercera, del 63 % al 65 % en 200 ejemplos. Ninguna imagen de validación está en el entrenamiento, pero en torno al 6 % de los ejemplos evaluados comparte con él el prefijo del nombre de archivo, que parece identificar la secuencia de vídeo. Ese solape no infla el resultado: el modelo de la Parte siguiente, cuyo acierto por ejemplo sí se conservó, pasa del 63,1 % al 62,6 % (258/412) al quitar esos 27 ejemplos.
- **El sistema responde a órdenes con un solo objetivo.** No se midió el acierto con las expresiones que señalan varios objetos, que son dos de cada tres en RefDrone.
- **El criterio de acierto es permisivo.** IoU@0,25 acepta una caja que solo coincide en parte con el objeto, y el IoU medio es de 0,47.
- **Una imagen no es un vídeo.** El modelo responde a cada imagen por separado. Cuánto tarda en la placa y qué ocurre cuando el objetivo se mueve o se oculta son las preguntas de la Parte siguiente.

### La permanencia del objeto

Un dron que sigue un objetivo necesita su posición muchas veces por segundo, y el modelo de la Parte anterior la da en una sola imagen. La tercera Parte pregunta cuánto tarda ese modelo en la placa, qué arquitectura pide esa latencia y cómo se reduce. La respuesta tiene dos partes. Con la imagen completa que necesita para acertar, el modelo tarda más de cuatro segundos en responder, así que no puede seguir al objetivo él solo: lo localiza de vez en cuando, y un *tracker* rápido mantiene la caja entre una respuesta y la siguiente. Recortar la imagen alrededor de la última posición conocida reduce ese tiempo a menos de la mitad y sube el acierto, siempre que esa posición sea aproximadamente correcta.

La Parte se propuso también medir si el sistema conserva la identidad del objetivo tras una oclusión. Esa pregunta quedó sin una respuesta defendible, y su subsección explica por qué.

A la adquisición y al reanclaje, definidos en la sección 4.1, se suma un tercer término: la readquisición, que es la localización que ocurre después de perder el objetivo.

#### La cadencia del modelo y los dos niveles

El primer experimento midió la respuesta completa del modelo ajustado, en Q8_0, con una imagen sintética de 1.024×768 píxeles que se envió a tres tamaños. Se hicieron 8 repeticiones tras 2 de calentamiento, con un contexto de 4.096 *tokens* y sin caché de *prompts*. La placa estaba a 15 W, y los datos guardados no confirman que los relojes estuvieran fijados. La [[tab-5-9]] muestra las medianas.

<!-- caption: Tiempo de respuesta del modelo ajustado en Q8_0 según el lado mayor de la imagen, en la Jetson a 15 W. Medianas de 8 repeticiones sobre una misma imagen sintética. El total incluye el envío y la preparación de la imagen. -->

| Lado mayor (píxeles) | *Tokens* de entrada | *Prefill* (ms) | *Decode* (ms) | Total (ms) | Frecuencia (Hz) |
|---|---|---|---|---|---|
| 512 | 316 | 1.113 | 1.106 | 2.265 | 0,44 |
| 768 | 631 | 2.431 | 1.110 | 3.644 | 0,27 |
| 1.024 | 1.063 | 5.111 | 1.118 | 6.416 | 0,16 |

El *decode* es casi constante, porque la respuesta tiene siempre 24 *tokens*. El *prefill* crece con la imagen y domina a partir de 768 píxeles. A 512 píxeles, el caso más favorable, el modelo da una posición cada 2,3 s, mientras que el lazo de control pide una cada 50 ms.

El *tracker* tiene el coste contrario. ByteTrack [@zhang2022bytetrack] asocia las cajas de imágenes consecutivas con un filtro de Kalman, sin mirar los píxeles. Una actualización tarda 0,14 ms de mediana en la Jetson, unas 350 veces menos que el periodo del lazo. La medida procede de 1.180 actualizaciones seguidas de una sola ejecución, así que describe esa ejecución. El margen es tan amplio que la conclusión no depende de su precisión.

Las dos medidas descartan un sistema con el modelo solo y motivan una arquitectura de dos niveles. El modelo actúa como ancla lenta: decide qué objeto es el objetivo. El *tracker* conserva la caja entre dos anclas, a la frecuencia del lazo si es tan barato como ByteTrack. Los 0,14 ms no incluyen el coste de obtener las cajas: ByteTrack solo asocia las que recibe de un detector, y no produce una caja nueva a partir de la imagen. La Parte siguiente lo sustituye por un *tracker* visual, que sí la produce, tarda mucho más y no alcanza los 20 Hz.

El horizonte del *tracker* fija además cuándo se llama al modelo. ByteTrack se configuró para conservar un objeto perdido durante 30 imágenes, es decir, 1,5 s. Es un tiempo menor que los 2,3 s del ancla más rápida. Si el objetivo desaparece justo después de un ancla, una llamada periódica llega cuando su pista ya se ha borrado. Ni siquiera una llamada inmediata llega antes de que la pista se borre. Lanzar la readquisición en el momento de la pérdida evita sumar la espera del turno, y el objetivo entra después como una pista nueva.

#### La medida de la permanencia

IoU@0,25 puntúa una imagen, y no dice si el sistema sigue al mismo objeto a lo largo de un vídeo. Se definieron para eso métricas temporales: el éxito del seguimiento, que es la fracción de imágenes con el objetivo visible en las que la caja coincide con la real; la cobertura, que es la misma fracción sobre todas las imágenes de la secuencia; los cambios de identidad; la pureza, que es la fracción de imágenes seguidas en las que el objeto seguido es el correcto; y el error de seguimiento, en píxeles.

La línea base es un *tracker* sin memoria de apariencia. Se probó en dos secuencias generadas por geometría, sin imágenes: las cajas verdaderas alimentan directamente al *tracker*, sin modelo. En la primera, un vehículo se mueve solo. En la segunda, el vehículo pasa bajo un paso elevado que lo oculta, sale después del cuadro, cambia de tamaño porque la cámara desciende, y otro vehículo de la misma clase pasa cerca de él. La [[tab-5-10]] compara las dos.

<!-- caption: Métricas temporales de un seguimiento sin memoria de apariencia en dos secuencias sintéticas a 20 Hz. Las cajas de entrada son las verdaderas, así que el resultado es determinista. -->

| Secuencia | Imágenes | Éxito | Cobertura | Cambios de identidad | Pureza | Error (píxeles) |
|---|---|---|---|---|---|---|
| Un vehículo solo | 120 | 1,000 | 1,000 | 0 | 1,000 | 0,03 |
| Cruce con oclusión | 200 | 0,827 | 0,575 | 1 | 0,725 | 67,7 |

En la segunda secuencia, el objetivo desaparece dos veces. El seguimiento salta al otro vehículo, y no vuelve al correcto en una de las dos reapariciones. Las cajas de entrada eran perfectas, así que el fallo es de identidad y no de localización. Son dos secuencias, y solo la segunda puede fallar: el resultado muestra que el problema existe, y no con qué frecuencia ocurre.

El plan continuaba con dos experimentos: añadir al *tracker* una memoria de la apariencia, y cerrar el lazo de control con ella. No se defiende ningún resultado de los dos, porque no se conserva ningún archivo con sus medidas, y el primero usaba un número sintético en lugar de un descriptor extraído de una imagen. Se registró después un tercer experimento, que debía medir si el color distingue a un vehículo de otro en vídeo aéreo real, y no se llegó a ejecutar. La memoria de apariencia queda así como una hipótesis sin medir. La identidad del objetivo se retoma en la sección siguiente, con otro método y con datos conservados.

#### Una respuesta más corta

A 512 píxeles, el *decode* cuesta tanto como el *prefill*. El modelo respondía con un objeto JSON y cuatro coordenadas de 0 a 1.000, y su *tokenizador* gasta un *token* por cada cifra. Se repitió el ajuste fino tres veces con otro formato de respuesta y con el resto de la configuración igual:

- **Cuatro números de 0 a 1.000, sin JSON.** El acierto en la Jetson, en Q8_0 y con los 439 ejemplos, fue del 61,0 %, y la respuesta a la imagen sintética bajó de 24 a 21 *tokens*. El modelo siguió escribiendo los corchetes, y la mayor parte del coste está en las cifras.
- **Cuatro números de 0 a 100.** Solo se pudo leer el 5 % de las respuestas, en 200 ejemplos y en la RTX 3090, y no se exportó. El entrenamiento no incluía el *token* de fin de respuesta. El JSON lo disimulaba, porque su llave de cierre ya anuncia el final, y una lista de números no tiene esa señal.
- **Cuatro números de 0 a 100, con el *token* de fin.** Todas las respuestas fueron legibles, y el acierto en la Jetson fue del 63,1 % (277/439), frente al 62,6 % del formato JSON.

El tercer formato ocupa 12 *tokens*. En 20 imágenes reales a 512 píxeles, el *decode* bajó de 967 a 531 ms, y el total, de 1.807 a 1.372 ms, un 24 % menos. La primera tabla usa otra imagen y el *decode* del formato JSON sin relojes confirmados, y por eso sus tiempos son mayores. Las coordenadas de 0 a 100 pierden resolución: en una imagen de 1.360 píxeles, cada paso equivale a unos 14 píxeles. El acierto con IoU@0,25 no lo refleja, y el efecto con un criterio más estricto no se midió. Este es el modelo que usan las medidas en la placa del resto de la sección, las secciones 5.4 a 5.6 y el sistema final. La tesis tiene así dos modelos ajustados. El 62,6 % es del modelo de respuesta JSON, y el 63,1 %, del de respuesta corta.

#### El coste de la imagen completa

Con el modelo de respuesta corta se midió en la placa, a 15 W y con los relojes fijados, el acierto y el tiempo sobre los 439 ejemplos con cuatro tamaños de imagen. La [[tab-5-11]] recoge el resultado.

<!-- caption: Acierto y tiempo de respuesta del modelo de respuesta corta en Q8_0 con la imagen completa, en 439 ejemplos de validación de RefDrone (Jetson a 15 W, relojes fijados). El total incluye el envío de la imagen. -->

| Lado mayor (píxeles) | *Tokens* de entrada | IoU@0,25 | *Prefill* (ms) | Total (ms) |
|---|---|---|---|---|
| 512 | 241 | 31,4 % | 816 | 1.424 |
| 1.024 | 837 | 63,1 % | 3.712 | 4.400 |
| 1.536 | 1.383 | 65,4 % | 7.929 | 8.686 |
| 1.920 | 1.383 | 65,1 % | 7.938 | 8.689 |

Pasar de 512 a 1.024 píxeles duplica el acierto y triplica el tiempo. Por encima de 1.024 el tiempo se duplica otra vez, y el acierto sube 2 puntos. Las dos últimas filas son casi la misma medida, porque una imagen no se amplía y la mayoría de las de RefDrone mide unos 1.360 píxeles de ancho. El tamaño de 1.024 píxeles, que en la Parte anterior se eligió sin medir su coste, queda así justificado para la adquisición, a cambio de 4,4 s por respuesta.

El límite sigue siendo el tamaño del objeto. Con la imagen a 1.024 píxeles, el tercio de los ejemplos con los objetos más pequeños tiene un acierto del 38 %, y los otros dos tercios, del 73 % y del 78 %.

#### El recorte alrededor de la última caja

Cuando el objetivo ya se sigue, el sistema sabe dónde estaba. El reanclaje puede entonces enviar solo un recorte cuadrado alrededor de la última caja, ampliado a un tamaño fijo. El modelo recibe menos *tokens*, y el objeto ocupa más píxeles. El margen del recorte es la razón entre su lado y el lado mayor de la caja.

RefDrone tiene imágenes sueltas y no da una última caja, así que se usó en su lugar la caja verdadera. El recorte está siempre bien centrado, así que sus aciertos son una estimación favorable de los de un sistema real. Se probaron cuatro márgenes con el modelo de respuesta en JSON, sin exportar y en la RTX 3090. Con el recorte ampliado a 512 píxeles, el acierto fue del 83,8 %, el 85,2 %, el 82,7 % y el 78,6 % para los márgenes 1,5, 2, 3 y 5. Sin ampliar el recorte, los aciertos bajan a 26,0 %, 39,4 %, 54,4 % y 67,0 %. Con el mismo recorte, por tanto, ampliar el objeto sube el acierto, y lo sube más cuanto más estrecho es el recorte. Los márgenes de 1,5 a 3 dan aciertos parecidos, y se tomó el de 2. Se eligió con los mismos 439 ejemplos que lo evalúan, así que su ventaja sobre los otros márgenes puede ser optimista.

La comparación con la imagen completa se hizo en la placa, con el mismo modelo y los mismos ejemplos en las dos condiciones. La [[tab-5-12]] la resume.

<!-- caption: Imagen completa frente a recorte de margen 2 ampliado a 512 píxeles, en los mismos 439 ejemplos y con el mismo modelo Q8_0 (Jetson a 15 W, relojes fijados). El recorte se centra en la caja verdadera. Los tiempos son medianas. -->

| Entrada | *Tokens* de entrada | IoU@0,25 | *Prefill* (ms) | *Decode* (ms) | Total (ms) |
|---|---|---|---|---|---|
| Imagen completa, 1.024 píxeles | 837 | 63,1 % (277/439) | 3.680 | 536 | 4.319 |
| Recorte, 512 píxeles | 385 | 85,2 % (374/439) | 1.371 | 533 | 1.939 |

El recorte acierta en 112 ejemplos en los que la imagen completa falla, y falla en 15 en los que ella acierta. La diferencia es significativa (McNemar exacta con *n* efectiva de 404, *p* = 6,4·10⁻¹⁸; *p* corregida por Holm en su Parte = 2,6·10⁻¹⁷), y el tiempo baja un 55 %. La *n* efectiva cambia de una comparación a otra. En la Parte anterior se contó cada imagen una sola vez, que es el caso más prudente. Cuando se conserva el resultado de cada ejemplo, se mide cuánto se parecen los ejemplos de una misma imagen, y el descuento es menor. Con el caso prudente de 316, esta diferencia sigue siendo significativa.

El 85,2 % no mide, sin embargo, lo que aporta el modelo. Con el recorte bien centrado, la respuesta trivial es la caja central: devolver siempre un cuadrado con la mitad del lado del recorte acierta 430 de 439, más que el modelo. La información está en la posición que se le da. La pregunta útil es qué ocurre cuando esa posición es mala, y la [[fig-5-3]] la responde. Se desplazó el recorte en una dirección aleatoria, con una distancia proporcional al lado mayor de la caja, y se comparó el modelo con la última caja desplazada, sin corregir.

<!-- caption: Acierto según la deriva de la última caja, en 439 ejemplos de validación de RefDrone. El modelo es el de respuesta en JSON sin exportar (RTX 3090), con el recorte a 512 píxeles. La última caja es la verdadera, desplazada con la misma deriva. Hay una sola dirección aleatoria por ejemplo. -->

![](../figuras/deriva_del_recorte.png)

Con una deriva de un cuarto de caja, conservar la última caja acierta más que el modelo. Con media caja, la última cae al 33,9 % y el modelo se mantiene en el 83,6 %. Con una caja entera, la última no acierta nunca, y el modelo conserva el 74,3 % con el margen 2 y el 79,7 % con el margen 3. Todos los puntos del modelo quedan por encima del 64,0 % que logra el mismo modelo sin exportar con la imagen completa sin reducir. Los valores del modelo con deriva proceden de una sola extracción aleatoria, y no se fijó un umbral previo.

En esta prueba, el reanclaje corrige una deriva de media caja o de una caja entera, y no sube el acierto de una caja con menos deriva. La prueba tiene tres límites. IoU@0,25 no detecta si el modelo ajusta mejor una caja que ya cuenta como acierto. La deriva es artificial, y los errores reales de un *tracker* no tienen por qué parecerse a un desplazamiento aleatorio. Además, un sistema en vuelo no conoce su propia deriva, así que esta curva no le dice cuándo reanclar.

#### Un fallo del recorte y una mejora descartada

El fallo apareció al usar el recorte en vídeo. El sistema de demostración usaba un margen de 4 y no ampliaba el recorte. Su tamaño dependía de la caja anterior, así que una caja algo pequeña producía un recorte más pequeño, con menos contexto, y el modelo devolvía una caja aún menor. En una secuencia de vídeo se forzó un reanclaje cada 0,7 a 1,1 s, un ritmo posible porque un recorte pequeño sin ampliar tiene muy pocos *tokens*. El recorte pasó de 780 a 86 píxeles de lado en cuatro reanclajes, y el sistema acabó sobre otro coche. El *tracker* no declaró ninguna pérdida, y el sistema no volvió a la imagen completa. El arreglo fija un lado mínimo de 384 píxeles. Se comprobó la geometría del recorte, y no se repitió la secuencia en la placa. Las medidas de acierto de esta sección no llevan ese mínimo: describen el recorte de margen 2 ampliado, y no el recorte del sistema de demostración.

Se probó además a recuperar detalle con un modelo de superresolución, Swin2SR [@conde2022swin2sr]. Se comparó con las ampliaciones clásicas, con el modelo de respuesta corta sin exportar y en la RTX 3090. Los recortes tenían 400 píxeles de lado y se ampliaron a 1.024. Se usaron 429 ejemplos, los que tienen un objeto de 300 píxeles o menos de lado. El acierto fue del 78,6 % con Swin2SR, del 80,2 % con la interpolación de Lanczos, del 80,9 % con la bicúbica y del 78,8 % sin ampliar. La diferencia entre Swin2SR y Lanczos no es significativa (McNemar exacta con *n* efectiva de 412, *p* = 0,30). En este diseño, ampliar apenas cambia el acierto, al contrario que con los recortes proporcionales a la caja: un recorte fijo de 400 píxeles es mayor y conserva más contexto y más *tokens* sin ampliarlo. Swin2SR añade 1,3 s por recorte en una GPU de escritorio, sin una mejora medible, y se descartó por ese coste.

#### La comparación con un detector

Un detector de vocabulario abierto también busca objetos a partir de un texto, y es más rápido. Se comparó el modelo con OWLv2 [@minderer2023owlv2] en su versión base, en la Jetson y con los mismos 439 ejemplos. El detector recibió tres textos: la expresión completa, el sintagma nominal con sus adjetivos y solo el nombre. La segunda variante se añadió después de fijar el criterio y antes de puntuar, para comparar el modelo con la mejor versión del detector. De cada una se tomó la caja con más confianza. La [[tab-5-13]] recoge los aciertos.

<!-- caption: Acierto de OWLv2 y del VLM en 439 ejemplos de validación de RefDrone, en la Jetson a 15 W. La última fila elige con la caja verdadera entre las diez primeras propuestas, así que es una cota superior y no un sistema. -->

| Sistema | Texto de entrada | IoU@0,25 |
|---|---|---|
| VLM ajustado, imagen a 1.024 píxeles | Expresión completa | 63,1 % (277/439) |
| OWLv2 | Expresión completa | 25,7 % (113/439) |
| OWLv2 | Sintagma con adjetivos | 47,4 % (208/439) |
| OWLv2 | Solo el nombre | 24,6 % (108/439) |
| OWLv2, mejor de diez propuestas | Sintagma con adjetivos | 88,8 % (390/439) |

El modelo supera a la mejor variante del detector (100 pares a su favor y 31 en contra; McNemar exacta con *n* efectiva de 417, *p* = 2,2·10⁻⁹; *p* corregida por Holm en su Parte = 6,6·10⁻⁹). La comparación no es simétrica, porque el modelo se ajustó con RefDrone y OWLv2 se usó sin ajuste.

La última fila orienta sobre el fallo del detector. La caja correcta está entre sus diez primeras propuestas en el 88,8 % de los ejemplos, y es la primera en el 47,4 %. Elegir una de las diez al azar acertaría en torno al 11 %, así que el orden del detector informa, pero no basta. En el 41,4 % restante, OWLv2 encuentra el objeto y no lo distingue de los demás. La [[fig-5-4]] muestra dos ejemplos, elegidos entre los casos en los que la caja correcta ocupa los últimos puestos y el modelo acierta.

<!-- caption: Dos ejemplos en los que OWLv2 encuentra el objeto pero no lo propone el primero. A la izquierda, «The silver cars drive up the center lanes»; a la derecha, «The black vans are on the right side of the intersection». En verde (GT), la caja verdadera; en azul, la del VLM; en rojo, las tres primeras propuestas de OWLv2; en morado, su propuesta correcta. Las cajas verde, azul y morada rodean el mismo vehículo, y el rótulo de la morada tapa el de la azul. -->

![](../figuras/owlv2_seleccion.png)

El detector tarda 264 ms por imagen, y el modelo, 4.216 ms de cómputo, 16 veces más. Un sistema que combine los dos, con el detector para proponer y otro componente para elegir, podría ganar en acierto y en tiempo. Ese segundo componente no se construyó aquí, y su coste no está en la cuenta. La elección entre candidatos vuelve en la quinta Parte.

#### Lo que esta Parte deja decidido

La latencia del modelo organiza el resto de la tesis. Esta Parte deja una decisión de diseño, tres resultados y una pregunta abierta:

- **El sistema se diseña con dos niveles.** El modelo localiza en segundos, el *tracker* conserva la caja, y una pérdida lanza la readquisición. La detección de esa pérdida no se midió aquí, y en el primer fallo del recorte no funcionó.
- **La adquisición usa la imagen completa a 1.024 píxeles.** Cuesta 4,4 s por respuesta con un acierto del 63 %.
- **El reanclaje usa un recorte.** Cuesta 1,9 s en la placa. Su 85 % parte de una caja verdadera, y es una estimación favorable. Con derivas de media caja y de una caja entera, el modelo sin exportar, en la RTX 3090, acierta más que conservar la última caja.
- **Un reanclaje no sube el acierto de una caja bien puesta.** Con una deriva artificial de hasta un cuarto de caja, conservarla acierta más que volver a preguntar al modelo.
- **La permanencia de la identidad queda sin medir en vídeo real.** Con cajas perfectas, un seguimiento sin memoria de apariencia ya se confunde en un cruce.

La Parte siguiente une las piezas, sustituye el *tracker* por uno que mira la imagen y mide lo que tarda el sistema en ponerse detrás del objetivo.

### El flujo completo y la latencia de la adquisición

La cuarta Parte une las piezas en un solo flujo. El VLM localiza el objetivo a partir de la frase, un *tracker* conserva la caja y un controlador mueve el dron para mantener el objetivo en la imagen. La sección responde a cuatro preguntas: qué modelo y qué *tracker* caben en la placa, a qué velocidad se puede seguir un coche, si el sistema vuelve al mismo coche después de perderlo, y qué cuesta el tiempo que tarda la primera localización. La última pregunta tiene el resultado principal: cuando la caja llega, el objetivo ya se ha movido.

#### El modelo elegido y el *carry* de SAM2 en la placa

Antes de construir el flujo se buscó un modelo mejor que Qwen2-VL-2B. Se ajustaron cuatro candidatos nuevos con una receta común: LoRA de rango 16, la parte visual congelada, los mismos 4.101 ejemplos de RefDrone y tres pasadas. La resolución de entrada depende de cada modelo, y en algunos se probaron varias tasas de aprendizaje. La [[tab-5-14]] recoge los resultados.

<!-- caption: Modelos candidatos tras el mismo ajuste fino, evaluados en la validación de RefDrone. La n y la máquina cambian entre filas. El recorte se centra en la caja verdadera. -->

| Modelo | Evaluación | Imagen completa | Recorte | Tiempo en la placa (ms), completa y recorte |
|---|---|---|---|---|
| Qwen2-VL-2B | Jetson, Q8_0, *n* = 439 | 63,1 % | 85,2 % | 4.319 y 1.939 |
| Qwen2.5-VL-3B | Jetson, Q8_0, *n* = 439 | 53,1 % | 33,0 % | 5.990 y 2.817 |
| PaliGemma 2 3B | RTX 3090, *n* = 200 | 56,0 % | sin medir | sin medir |
| InternVL3-2B | RTX 3090, *n* = 200 | 48,5 % | sin medir | sin medir |
| SmolVLM2-500M | RTX 3090, *n* = 200 | 5,5 % | sin medir | sin medir |

Ningún candidato superó a Qwen2-VL-2B, que se mantuvo. Los tiempos de los dos modelos en la placa proceden de campañas distintas. Los cuatro candidatos son Qwen2.5-VL [@qwen2025qwen25vl], PaliGemma 2 [@google2024paligemma2], InternVL3 [@opengvlab2025internvl3] y SmolVLM2 [@hf2025smolvlm2]. La comparación tiene límites que impiden leerla como una clasificación de modelos. La campaña se detuvo antes de acabar, y los tres últimos modelos no llegaron a la placa. InternVL3-2B no pudo exportarse a GGUF con la versión de llama.cpp usada. SmolVLM2-500M se probó con una sola tasa de aprendizaje y devolvía cajas casi iguales para cualquier imagen. La caída de Qwen2.5-VL-3B con el recorte se repitió con otro código en 40 ejemplos (42,5 % con la imagen completa y 20,0 % con el recorte), y su causa se desconoce.

El *tracker* elegido es SAM2 en su versión más pequeña, SAM2.1-hiera-tiny [@ravi2024sam2]. A diferencia de ByteTrack, mira la imagen: recibe una caja inicial, segmenta el objeto y propaga su máscara de una imagen a la siguiente con una memoria de su aspecto. En adelante, *carry* es ese trabajo de conservar la caja entre dos respuestas del VLM. SAM2 se usó sin ajuste.

Su calidad se midió con 186 objetos de 93 secuencias aéreas de AerialMind [@aerialmind], a partir de la caja verdadera de la primera imagen y durante un máximo de 300 imágenes. Con la imagen a 1.024 píxeles, la caja conservada cumple IoU@0,25 en el 84,9 % de las imágenes de cada objeto (media de los 186). Tras un hueco de tres imágenes o más sin objeto, lo recupera en el 32,9 % de los 70 casos, dentro de las cinco imágenes anotadas siguientes. SAM2 conserva bien lo que ve, y por sí solo no resuelve una ocultación.

En la placa, el tamaño de la imagen decide la velocidad. El criterio previo pedía al menos 5 imágenes por segundo y perder como máximo 5 puntos de acierto frente a 1.024 píxeles. La [[tab-5-15]] muestra que ningún tamaño cumple las dos condiciones con SAM2 en PyTorch.

<!-- caption: SAM2 según el tamaño de la imagen. La velocidad se midió en la Jetson (15 W, relojes fijados, PyTorch) con un vídeo de 100 imágenes; el acierto, en 186 objetos de AerialMind. La identidad es la fracción de las imágenes en las que el objeto anotado que más se solapa con la caja es el inicial, entre las que tienen algún solapamiento con IoU > 0,1. -->

| Tamaño (píxeles) | Imágenes por segundo | IoU@0,25 | Identidad |
|---|---|---|---|
| 1.024 | 2,68 | 84,9 % | 89,1 % |
| 768 | 4,89 | 83,0 % | 88,9 % |
| 640 | 7,25 | 78,7 % | 85,9 % |
| 512 | 12,13 | 73,7 % | 82,3 % |

Se tomó 768 como tamaño de trabajo, a 0,11 imágenes por segundo del criterio. Pierde 1,9 puntos, una diferencia que no es significativa tras corregirla (prueba de signos con *n* efectiva de 135, *p* = 0,030; *p* corregida por Holm en su Parte = 0,060). La ausencia de significación no demuestra que los dos tamaños sean iguales. Al exportar el codificador de imagen a TensorRT [@tensorrt] con precisión de 16 bits, la velocidad subió de 4,89 a 6,15 imágenes por segundo, y 768 píxeles cumple así también el criterio de velocidad. En el vídeo de prueba, las máscaras coincidieron con las originales (IoU entre ambas de 1,000).

Salvo la de 512 píxeles, esas velocidades se midieron con el servidor del VLM cargado en memoria, pero sin trabajo. Una campaña posterior midió los dos modelos a la vez, y la [[tab-5-16]] da su coste.

<!-- caption: Tiempo por imagen de SAM2 en la Jetson (15 W, relojes fijados, sin TensorRT), solo y mientras el VLM responde. La memoria es el número máximo de imágenes que SAM2 conserva. -->

| Objetos | Tamaño (píxeles) | Memoria (imágenes) | SAM2 solo (ms) | Con el VLM (ms) | VLM con SAM2 (ms) |
|---|---|---|---|---|---|
| 1 | 1.024 | 100 | 422 | 979 | 7.298 |
| 1 | 1.024 | 32 | 420 | 931 | 8.129 |
| 1 | 768 | 100 | 240 | 549 | 7.454 |
| 2 | 1.024 | 32 | 820 | 1.850 | 8.379 |
| 2 | 1.024 | 100 | 825 | falla | falla |

Los dos modelos comparten la GPU, y cada uno se frena mientras el otro trabaja: SAM2 tarda entre 2,2 y 2,3 veces más, y el VLM, entre 1,9 y 2,2. Sin SAM2, el VLM tarda 3.753 ms (mediana). Procede de otra imagen de prueba y otro programa de medida, y no se compara con los 4.319 ms de la Parte anterior. La configuración de 1.024 píxeles y 100 imágenes de memoria solo cabe con un objeto porque el sistema pasa 2,9 GB al disco. Con dos objetos, SAM2 funciona solo, y el proceso muere por falta de memoria cuando el VLM responde. Son medidas de configuraciones fijas, sin inferencia estadística.

Esta tabla obliga a una advertencia sobre el resto de la sección. En las simulaciones con SAM2 en la RTX 3090, el programa de seguimiento lo usa a 1.024 píxeles y sin TensorRT, y no al tamaño de 768 que se había elegido; los cuadernos no dan el motivo. En la placa esa configuración da 2,69 imágenes por segundo en un vídeo de prueba. Los 422 ms de la [[tab-5-16]] equivalen a 2,37, y proceden de otro programa de medida. Salvo donde se indica, las simulaciones que siguen ejecutaron SAM2 a 1.024 píxeles en la RTX 3090 sin límite, a unas 20 imágenes por segundo (mediana), más de siete veces el ritmo de la placa. Los experimentos con vídeo lo limitaron a 6,15. Ese límite procede de la medida a 768 con TensorRT, y es 2,3 veces mayor que el ritmo de la placa a 1.024. Los éxitos de ambos grupos de experimentos, cuando dependen del *carry*, son por eso optimistas.

#### El seguimiento y su límite de velocidad

El flujo completo se probó en simulación. ArduPilot SITL [@ardupilot] simula el autopiloto, y un programa propio dibuja desde arriba una carretera, un coche y un puente que lo oculta durante el recorrido. El dron vuela a unos 10 m de altura. El VLM responde desde la Jetson, y SAM2 corre en la RTX 3090 salvo donde se indica. Una ejecución dura 75 s, salvo que se indique otra duración, y se da por superada con dos condiciones: el coche está en el campo de visión al menos el 90 % del tiempo, y el sistema vuelve a seguirlo tras el puente.

A 0,25 m/s, la primera ejecución con los dos modelos falló. Con el coche bajo el puente, el modelo devolvió una caja sobre una raya blanca de la calzada, y el dron la siguió. El VLM responde siempre con una caja, también cuando el objeto no está. Se añadió una comprobación del tamaño: se conoce la altura, así que se conoce el tamaño aproximado que debe tener el coche en la imagen. Se añadieron también una estimación de la posición durante la pérdida y un tiempo máximo de 3 s sin objeto. Con los tres cambios, el sistema rechazó 5 de 7 respuestas, tardó 13,9 s en volver a seguir el coche y lo mantuvo a la vista todo el tiempo. Con SAM2 en la propia Jetson, a 768 píxeles y con TensorRT, el resultado se repitió a 5,0 imágenes por segundo.

El límite de velocidad se buscó después, con los cambios de la [[tab-5-17]]. Cada fila añade al menos un cambio a la anterior:

- **SAM2 empieza en la imagen enviada.** SAM2 parte de la imagen que recibió el VLM, y no de la actual. Se añade también una detección de la pérdida por el movimiento.
- **Persecución tras perder el coche.** Sin caja, el dron vuela hacia la posición estimada del coche, y no solo a su velocidad estimada.
- **Movimiento hasta la primera caja.** Antes de la primera respuesta válida, el dron sigue lo que se mueve en la imagen.
- **Banco más largo y dron más rápido.** La carretera de la simulación se alarga, y sube la velocidad máxima del dron.
- **Persecución en la adquisición.** La persecución hacia la posición estimada actúa también antes de la primera caja. Para 3,5 m/s sube de nuevo la velocidad máxima del dron.
- **La misma, con la orden tardía.** El VLM no recibe ninguna imagen hasta 3 s después de empezar, con el coche ya en marcha.

<!-- caption: Ejecuciones superadas según la velocidad del coche, en m/s, en simulación. VLM en la Jetson (Q8_0, 15 W, relojes fijados) y SAM2 a 1.024 píxeles en la RTX 3090. La raya indica que la velocidad no se probó. En la última fila, la orden se retrasa 3 s. -->

| Cambio | 0,5 | 1,0 | 1,5 | 2,0 | 2,5 | 3,0 | 3,5 |
|---|---|---|---|---|---|---|---|
| Sistema de partida | 0/1 | 0/1 | 0/1 | — | — | — | — |
| SAM2 empieza en la imagen enviada | 1/1 | 0/1 | 0/1 | — | — | — | — |
| Persecución tras perder el coche | 1/1 | 0/1 | 1/2 | — | — | — | — |
| Movimiento hasta la primera caja | 1/1 | 3/3 | 3/3 | — | — | — | — |
| Banco más largo y dron más rápido | — | — | 1/1 | 3/3 | 3/3 | 0/2 | — |
| Persecución en la adquisición | — | — | — | — | 1/1 | 3/3 | 2/2 |
| La misma, con la orden tardía | — | — | — | — | — | 1/1 | 0/3 |

Dos de los cambios necesitan una explicación. Empezar en la imagen enviada corrige un error de tiempos: la caja del VLM describe la imagen que se le envió, y el sistema iniciaba SAM2 con ella en la imagen actual, varios segundos posterior. Ahora SAM2 empieza en la imagen enviada y recorre después las que se guardaron durante la espera, una cada 0,5 s. En la placa, a 2,69 imágenes por segundo, las 10 imágenes de una espera de 5 s costarían unos 3,7 s más (estimación).

El movimiento hasta la primera caja atiende a la primera localización. A 1,0 m/s, el coche salía del campo de visión unos 6 s después de empezar, antes de la primera caja válida. El arreglo mueve el dron hacia lo que se desplaza en la imagen, una vez descontado el movimiento de la cámara, y lo mantiene a la vista mientras el modelo responde. No necesita saber qué es lo que se mueve, y por eso solo sirve en una escena con un único objeto en movimiento.

El límite que se defiende es de 2,5 m/s, unos 9 km/h, con SAM2 en la RTX 3090. Parte del límite anterior era del banco de pruebas, con una carretera demasiado corta y una velocidad máxima del dron demasiado baja. La persecución durante la adquisición llegó a 3,5 m/s, pero ese valor se retiró: con la orden 3 s más tarde, el sistema falló las tres veces. A 3,0 m/s la prueba tardía pasó una vez, sin repeticiones, y a 2,5 m/s no se hizo. Se toma 2,5 por prudencia: es la velocidad más alta con tres ejecuciones superadas sin ese último cambio. Salvo a 1,5 m/s, donde el sistema sin el movimiento inicial pasó una vez y falló otra, las repeticiones de una misma prueba de velocidad apenas varían. Un 3/3 indica así que el resultado se repite, y no mide su probabilidad en otras escenas. La simulación tampoco tiene viento, vibraciones ni una imagen real.

#### La identidad y la readquisición

Seguir un coche no basta si, después de una ocultación, el sistema vuelve a otro. Se probaron dos situaciones a 0,25 m/s. En la primera, un coche idéntico se cruza a 3 m del objetivo, y SAM2 mantuvo el correcto en la única ejecución. En la segunda, un coche igual, el señuelo, espera aparcado a la salida del puente. El sistema pierde el objetivo durante la ocultación, pregunta de nuevo al VLM y acaba en el señuelo en las tres ejecuciones. La frase describe a los dos coches, y el modelo no tiene otra información para distinguirlos.

La [[tab-5-18]] resume los intentos de corregirlo. Todos comprueban la caja del VLM antes de aceptarla. Los dos últimos usan un señuelo más oscuro, porque el color no puede separar dos coches iguales. Sin comprobación, el sistema también acaba en ese señuelo.

<!-- caption: Ejecuciones que acaban en el coche correcto con un señuelo a la salida del puente, en simulación a 0,25 m/s. VLM en la Jetson (Q8_0, 15 W, relojes fijados) y SAM2 a 1.024 píxeles en la RTX 3090. -->

| Comprobación | Coche correcto | Qué ocurre |
|---|---|---|
| Ninguna (señuelo idéntico) | 0/3 | Acepta el señuelo |
| La caja cae en la zona que se mueve (señuelo idéntico) | 0/3 | El objetivo pasa junto al señuelo, y la zona cubre a los dos |
| La misma, con 150 s de ejecución (señuelo idéntico) | 0/3 | El sistema no se corrige con más tiempo |
| Color del recorte (señuelo más oscuro) | 0/3 | Una caja que abarca los dos coches pasa el filtro |
| Color mediano dentro de la máscara (señuelo más oscuro) | 3/3 | Rechaza el señuelo y espera al objetivo |

El color separa los dos coches cuando se calcula solo dentro de la máscara de SAM2, porque la carretera y el coche vecino dejan de contar. La referencia es el color mediano de la máscara al localizar el objetivo por primera vez, y una caja se rechaza si algún canal se aparta más de 12 niveles sobre 255. El umbral se fijó para esta escena. El señuelo tiene un gris de 215, y el objetivo, de 245. No se probó otro par de tonos ni un cambio de luz. La [[fig-5-5]] muestra las dos situaciones finales: sin la comprobación, el dron se queda sobre el señuelo, y con ella sigue al objetivo.

<!-- caption: Vista del dron en la prueba del señuelo. A la izquierda, a la salida del puente, el objetivo es el coche más claro, arriba, y el señuelo, el más oscuro. En el centro y a la derecha, el final sin la comprobación y con ella, unos 100 s después de empezar. El recuadro verde es la caja que sigue el sistema. El rótulo da su estado: con CARRY sigue una caja, y con REGROUND espera otra respuesta del VLM y no tiene caja. -->

![](../figuras/identidad_y_mascara.png)

Una ejecución posterior de la misma configuración falló, y por eso se repitió ocho veces más, sin contar las tres de la tabla. Entre ejecuciones solo varía el instante en el que se envía cada imagen al VLM. El sistema acabó en el coche correcto en 6 de las 8 (intervalo de Wilson al 95 %: del 41 % al 93 %). En ninguna aceptó la comprobación al señuelo. En un fallo, el sistema volvió al coche correcto y lo cambió después por el señuelo durante el *carry*; en el otro no volvió a encontrarlo. El criterio previo pedía 7 de 8, y no se cumplió. Con ocho ejecuciones, la prueba binomial contra esa proporción no podía dar significación ni con ocho aciertos. La readquisición es además lenta: en las seis ejecuciones superadas, la caja correcta llegó entre 81 y 134 s después de empezar, en ejecuciones de 150 s.

El último intento quiso acortar esa espera moviendo el dron durante la readquisición hacia lo que se desplaza en la imagen, como en la adquisición. Falló las 10 veces de la misma forma: el dron fue hacia el señuelo y no hacia el objetivo, y acabó a más de 80 m de él. Diez ejecuciones idénticas valen como una sola observación.

La identidad también puede cambiar por orden del operador. A 0,5 m/s y con dos coches de distinto color, la frase «the blue car» dada a mitad del vuelo cambió el objetivo a los 2,35 s de la orden, en las tres ejecuciones. Es lo que tarda una respuesta del VLM con la imagen simulada, que mide 640×480 píxeles.

La comprobación del color solo puede servir si los dos coches tienen distinto tono. Con dos coches de verdad idénticos, ni la frase ni la imagen los distinguen, y la única defensa de este sistema es no perder el objetivo.

#### La latencia de la adquisición

La simulación permite mover el dron para compensar la espera, y su escena es sencilla. Para medir el coste de la espera con otras imágenes se usó UAV123 [@mueller2016uav123], un conjunto de vídeos aéreos con la caja verdadera de cada imagen. La mayoría se grabó desde un dron, y algunos salen de un simulador. El vídeo se reproduce a 30 imágenes por segundo contra el reloj: mientras el modelo calcula, las imágenes pasan y se pierden. Se compararon dos condiciones en las mismas secuencias.

- **Adquisición en frío.** El VLM recibe la primera imagen en la Jetson, y su caja se entrega cuando termina.
- **Caja verdadera sin espera.** La caja verdadera de la primera imagen se entrega en el instante cero. No es un sistema posible: indica lo que se alcanzaría con una localización perfecta e inmediata.

Una secuencia se supera con dos condiciones. La caja entregada debe tener IoU ≥ 0,25 con el objetivo en la imagen en la que llega, y la cobertura, que es la fracción de las imágenes posteriores en las que se mantiene ese IoU, debe ser al menos de 0,5.

Una primera prueba con 6 secuencias dio 1 de 6 en frío y 6 de 6 con la caja verdadera (*p* = 0,0625). Con tan pocas secuencias la diferencia no alcanzaba la significación, y se repitió con 25: 21 grabadas y 4 de simulador. Son las 6 iniciales y otras 19, así que la muestra se amplió después de ver el primer resultado, y la *p* de las 25 no corrige esa ampliación. Las secuencias se eligieron antes de ejecutar la repetición, para cubrir cinco categorías y distintas velocidades, con un solo objetivo dominante. La frase es genérica, como «the car» o «the person», y la localización es por eso más fácil que en RefDrone. En estas secuencias, el modelo tarda 4,80 s de media (entre 4,69 y 4,91 s según la secuencia), durante los que pasan 144 imágenes (mediana). La [[fig-5-6]] muestra qué significa esa espera. La caja del VLM es buena en la imagen que recibió, y cuando llega señala un lugar que el objetivo ya ha dejado.

Una diferencia con la simulación afecta a la medida. En esta repetición, SAM2 empieza en la imagen de llegada con la caja vieja, y no en la imagen enviada. El cuaderno no justifica esa elección. Por ella, el recuento de cajas bien situadas al llegar es el resultado principal, y el de secuencias superadas vale solo para este modo de inicio.

<!-- caption: La caja del VLM en la imagen enviada, a la izquierda, y en la imagen en la que se entrega, a la derecha, en dos secuencias de UAV123. En naranja, la caja del VLM; en verde, la verdadera. -->

![](../figuras/caja_que_llega_tarde.png)

La caja del VLM cumple IoU ≥ 0,25 en la imagen enviada en 24 de las 25 secuencias, y al llegar, en 4. La única que falla ya en la imagen enviada es la del coche 17, que mide 18 × 11 píxeles: las dos cajas se solapan, y el IoU se queda en 0,248. La adquisición en frío superó 3 de las 25, y la caja verdadera sin espera, 23. Hay 21 secuencias que solo supera la caja verdadera y una que solo supera la adquisición en frío (McNemar exacta; el catálogo agrupa dos pares de secuencias de nombre parecido, con lo que la *n* efectiva es 23 y los recuentos, 19 frente a 1; *p* = 4,0·10⁻⁵; *p* corregida por Holm en su Parte = 3,6·10⁻⁴; corregida en toda la tesis, 0,0015). En las 21 secuencias grabadas, la adquisición en frío supera 2, y la caja verdadera, 20, sin ninguna a favor del frío. Este desglose se calculó después, sin un criterio previo. La [[fig-5-7]] detalla cada secuencia.

<!-- caption: Cobertura en las 25 secuencias de UAV123 con la adquisición en frío y con la caja verdadera sin espera. La letra s marca las cuatro secuencias de simulador. El marcador vacío indica que la caja entregada tenía IoU < 0,25 al llegar, y la secuencia no se supera. La línea discontinua es el mínimo de 0,5. VLM en la Jetson (Q8_0, 15 W, relojes fijados); SAM2 a 1.024 píxeles en la RTX 3090, limitado a 6,15 imágenes por segundo. -->

![](../figuras/adquisicion_en_frio.png)

El fallo no es de localización, salvo en el coche 17: el modelo acierta el objeto, y la caja ya no coincide con él al llegar.

La cobertura de la figura depende además del punto de inicio de SAM2. Al empezar en la imagen de llegada, sigue lo que haya en ese lugar. En la prueba de 6 secuencias empezaba en la imagen enviada y saltaba después a la actual. En las mismas 6 secuencias, la cobertura en frío fue mayor de 0,7 en 5 con el inicio en la imagen enviada, y en ninguna con el inicio en la de llegada. La frase también cambió entre las dos pruebas («the red car» y «the car»), así que el punto de inicio explica la diferencia de cobertura solo en parte. La primera condición no depende de él: la caja entregada llega fuera del objetivo en 5 de las 6 secuencias con los dos métodos, y en 21 de las 25. El resultado que se defiende es ese: la primera caja que recibe el sistema llega tarde. No se afirma que el objetivo quede perdido para siempre.

No se midieron las 25 secuencias con el inicio en la imagen enviada.

Se probaron cinco remedios que no cambian el modelo, sobre las 6 secuencias iniciales. La [[tab-5-19]] los resume. El último no se probó con el flujo completo, porque la zona propuesta casi nunca contenía al objetivo.

<!-- caption: Remedios para la latencia de la adquisición en 6 secuencias de UAV123. VLM en la Jetson (Q8_0, 15 W, relojes fijados).  -->

| Remedio | Superadas | Tiempo de adquisición | Por qué no basta |
|---|---|---|---|
| Referencia: adquisición en frío | 1/6 | 4,8 s | La caja llega tarde |
| Desplazar la caja con el movimiento medido | 2/6 | 4,8 s | El desplazamiento medido no lleva la caja al objetivo |
| Recorte en la zona que indica el operador | 3/6 | 1,85 s | Exige una pista correcta |
| Buscar primero en una imagen pequeña | 1/6 | 2,7 s | La primera búsqueda acierta la zona en 2 de 6 |
| Recorte mayor, con una pista desplazada | 1/6 | 2,8 s | La caja vuelve a llegar tarde, o el recorte incluye otro coche |
| Zona propuesta por movimiento y color, sin el VLM | sin probar | sin medir | Acierta la zona en 2 de 6 al inicio, y en 0 de 6 a los 10 s |

El mejor fue pedir al operador una zona de la imagen y enviar solo ese recorte. La adquisición baja a 1,85 s de media, y aun así pasan entre 47 y 62 imágenes. La mejora de 1 a 3 secuencias no es significativa (*p* = 0,50). Además, una pista equivocada produce una caja equivocada: con una zona incorrecta, en una secuencia repetida dos veces, el modelo devolvió una caja sobre la carretera vacía.

Con 6 secuencias, ninguno de estos remedios podía demostrar una mejora pequeña. Los resultados negativos descartan un arreglo completo en esas secuencias, y no una ayuda parcial. Las repeticiones de cada secuencia dieron lo mismo y no aumentan la *n*.

#### Lo que esta Parte deja decidido

- **El flujo completo funciona en simulación.** El VLM localiza en la placa, SAM2 conserva la caja en la RTX 3090 y el dron sigue un coche a un máximo de 2,5 m/s, en una escena con un solo objeto en movimiento. Con los dos modelos en la placa solo se probó a 0,25 m/s.
- **La placa ejecuta los dos modelos, y ambos se frenan.** Mientras el VLM responde, SAM2 tarda más del doble por imagen.
- **Una comprobación del color dentro de la máscara rechazó un señuelo de otro tono.** Llevó al coche correcto en 6 de 8 ejecuciones, y no separa dos coches idénticos.
- **La primera caja llega tarde.** En UAV123, la caja está bien en la imagen enviada en 24 de 25 secuencias, y al llegar, en 4. Con ese inicio, la adquisición en frío supera 3 secuencias, y la caja verdadera sin espera, 23.
- **Acortar la espera no la elimina.** Un recorte la reduce a 1,9 s si el operador señala bien la zona, y el objetivo sigue moviéndose mientras tanto.

Todos los remedios de esta Parte empiezan a trabajar cuando llega la orden. La Parte siguiente cambia ese supuesto y usa el tiempo anterior a la orden.

### El arranque en caliente

En la Parte anterior, el sistema empezaba a trabajar cuando llegaba la orden, y su primera caja llegaba tarde. Esta Parte usa el tiempo anterior. Mientras el operador no pide nada, el VLM está libre: puede localizar un objeto y dejar que SAM2 lo conserve. La sección mide primero cuánto se gana al tener la caja antes de la orden. Después estudia qué ocurre cuando hay dos objetos entre los que elegir, y cuánto tiempo se puede mantener una caja. La conclusión es que mantener un objetivo y entregarlo funciona, y que la elección entre candidatos queda como una propuesta medida, sin demostrar.

#### El arranque en caliente

La prueba usa las secuencias de UAV123 y reproduce el vídeo a 30 imágenes por segundo. La orden llega a los 8 s. Se comparan tres condiciones, que siguen todas el objetivo durante los 10 s posteriores a la entrega:

- **En caliente.** El VLM recibe la primera imagen del vídeo y la frase del objetivo, que el experimento conoce de antemano, 8 s antes de la orden. SAM2 conserva esa caja, y el sistema la entrega en cuanto llega la orden.
- **En frío.** El VLM recibe la misma frase con la imagen del instante de la orden, y la caja se entrega cuando termina, unos 4,5 s después.
- **Caja verdadera.** SAM2 parte de la caja verdadera de la primera imagen, y el VLM no interviene. Indica lo que se alcanzaría con una localización perfecta.

En caliente y en frío, el sistema vuelve a preguntar al VLM si SAM2 no da una caja válida durante 1 s, y acepta la respuesta si el color del objeto se parece al del inicio. La regla detecta que la caja desaparece, y no que SAM2 siga a otro objeto. No se midió por separado. Una secuencia se supera con las mismas dos condiciones de la Parte anterior: IoU ≥ 0,25 en la imagen de la entrega y una cobertura de 0,5 como mínimo. Se empezó con 6 secuencias de coches y se amplió a 25, de cinco categorías, elegidas y fijadas antes de ejecutar la segunda prueba. Las 6 primeras están también entre las 25, así que las dos pruebas no son confirmaciones independientes. La [[tab-5-20]] da los resultados, y la [[fig-5-8]], la cobertura de cada secuencia; donde solo se ve un marcador, los dos coinciden.

<!-- caption: Secuencias de UAV123 superadas según el momento en el que se localiza el objetivo. VLM en la Jetson (Q8_0, 15 W, relojes fijados); SAM2 a 1.024 píxeles en la RTX 3090, limitado a 6,15 imágenes por segundo. -->

| Prueba | En caliente | En frío | Caja verdadera |
|---|---|---|---|
| 6 secuencias de coches | 5/6 | 1/6 | 5/6 |
| 25 secuencias, cinco categorías | 21/25 | 5/25 | 22/25 |
| De ellas, 21 grabadas | 17/21 | 4/21 | 18/21 |
| De ellas, 4 de simulador | 4/4 | 1/4 | 4/4 |

<!-- caption: Cobertura en las 25 secuencias de UAV123 con la localización en caliente y en frío. La letra s marca las cuatro secuencias de simulador. El marcador vacío indica que la secuencia no tiene una caja con IoU ≥ 0,25 en la entrega, y no se supera. La línea discontinua es el mínimo de 0,5. Condiciones de la tabla anterior. -->

![](../figuras/arranque_en_caliente.png)

En 16 secuencias acierta solo la condición en caliente, y en ninguna acierta solo la fría. Dos pares de secuencias comparten el vídeo de origen. Al corregirlo, la *n* efectiva es 24 y los recuentos quedan en 15 frente a 0 (McNemar exacta, *p* = 6,1·10⁻⁵; *p* corregida por Holm en su Parte = 0,0013; corregida en toda la tesis, 0,0023). Con las 6 primeras secuencias la dirección era la misma, sin significación (*p* = 0,125). El desglose entre vídeo grabado y simulador se calculó después, sin un criterio previo.

De los cuatro fallos en caliente, dos se deben a que el objetivo no está a la vista en el momento de la entrega (coche 7 y persona 10). En los otros dos (coche 17 y persona 18), SAM2 conserva el objetivo si parte de la caja verdadera, y lo pierde si parte de la del VLM. La caja del coche 17 es la que no llega al mínimo en la imagen enviada. La de la persona 18 tiene un IoU de 0,67, así que una caja válida no garantiza el seguimiento. También se buscó una relación entre la velocidad del objetivo y la ventaja del arranque en caliente, y no se encontró (correlación de Spearman de −0,06).

El resultado tiene tres límites:

- **Es una comparación de tiempos, y no de comprensión.** En las 25 secuencias, el sistema conoce el objetivo antes de la orden, y no hay nada entre lo que elegir. Lo que se demuestra es que una caja que existe antes de la orden supera a otra que se calcula después. No se demuestra que el sistema pueda anticipar qué pedirá el operador.
- **La condición en frío empieza con desventaja.** Como en la Parte anterior, SAM2 parte de la imagen de llegada con una caja que ya es vieja. Sus 10 s de medida empiezan además unos 4,5 s más tarde, así que las dos condiciones no puntúan las mismas imágenes.
- **SAM2 tuvo más tiempo del que tendría en la placa.** El programa recorre las imágenes guardadas antes de la orden sin contar el reloj: 48 pasos en 8 s de vídeo. A 6,15 imágenes por segundo, esos pasos cuestan 7,8 s, que se suman a los 4,5 s del VLM. La placa necesitaría así unos 12 s antes de la orden, o saltarse imágenes (estimación).

#### El banco de escenas simuladas

Para estudiar la elección hacen falta escenas con dos objetos parecidos y sus cajas verdaderas, y UAV123 solo anota uno. Se construyó por eso un generador de escenas en Gazebo [@gazebo2024harmonic]. Dos coches de la misma forma y distinto color, uno blanco y otro azul, circulan delante de una cámara elevada, y el simulador da la caja de cada uno. Todo este bloque se ejecutó en el ordenador de desarrollo (RTX 3090), sin la Jetson. La [[tab-5-21]] resume cómo se llegó a un banco válido. Una escena es válida si cumple todos los criterios fijados antes de generar esa versión.

<!-- caption: Construcción del banco de escenas en Gazebo. -->

| Versión | Cambio | Escenas válidas | Resultado |
|---|---|---|---|
| 1 | Primer generador | 0 | El simulador se detiene a mitad de la escena, a 1,5 imágenes por segundo |
| 2 | Un solo proceso para mover los coches | 4/4 | 8,3 imágenes por segundo, y un criterio de variedad mal ajustado |
| 3 | Un carril sin bordillo y otro criterio de variedad | 12/12 | Banco sin ocultaciones |
| 4 | Un coche pasa por delante del otro | 3/12 | Los umbrales rechazan ocultaciones correctas |
| 5 | Umbrales recalibrados y escenas filtradas de antemano | 12/12 | Banco con ocultaciones |

El paso de 3/12 en la versión 4 a 12/12 en la 5 no es una mejora del generador. Entre las versiones 4 y 5, el programa que genera cada escena es el mismo. Cambiaron dos umbrales. Los primeros salieron de una sola escena de prueba, y los nuevos, de las 12 escenas de la versión 4, antes de generar las de la 5. Cambió también la elección de las escenas, que ahora descarta de antemano las que se parecen demasiado o tienen pocas imágenes sin ocultación. Las 12 ocultaciones de la versión 4 eran correctas al mirarlas. La diferencia es significativa (Fisher exacta, *p* = 3,4·10⁻⁴; *p* corregida por Holm en su Parte = 0,0067), y mide una corrección del criterio, y no una mejora de las escenas. La generación es determinista: dos ejecuciones con la misma semilla dan imágenes idénticas.

#### La selección entre candidatos, como propuesta medida

La propuesta es la siguiente. Antes de la orden, el sistema localiza y conserva dos objetos, cada uno con su frase. Cuando llega la orden, entrega el que corresponde. En UAV123, el primero es el objetivo anotado en el conjunto, y el segundo, otro objeto de la escena con una caja anotada a mano para esta prueba. Cada escena se ejecuta dos veces: en una la orden pide el objetivo, y en otra, el segundo objeto.

Se probaron dos formas de resolver la orden. **Volver a preguntar** envía la imagen actual al VLM con la frase, y entrega el candidato que mejor se solapa con su respuesta. La **entrega directa** busca la frase de la orden entre las guardadas y entrega su caja sin llamar al VLM. La [[tab-5-22]] recoge las pruebas con vídeo real. El criterio previo pedía, en las dos columnas, al menos 4 de 5 escenas en las pruebas pequeñas y 20 de 26 en el banco ampliado.

<!-- caption: Escenas de UAV123 superadas según el objeto que pide la orden. VLM en la Jetson (Q8_0, 15 W, relojes fijados); SAM2 a 1.024 píxeles en la RTX 3090, limitado a 6,15 imágenes por segundo entre los dos objetos. -->

| Resolución de la orden | Cajas iniciales | Objetivo | Segundo objeto |
|---|---|---|---|
| Volver a preguntar, imagen completa | Verdaderas | 3/5 | 2/5 |
| Volver a preguntar, recorte con los dos candidatos | Verdaderas | 3/5 | 3/5 |
| Volver a preguntar, imagen completa, con reanclaje y otras frases | Verdaderas | 4/5 | 3/5 |
| Entrega directa | Verdaderas | 5/5 | 4/5 |
| Entrega directa | Del VLM | 4/5 | 4/5 |
| Entrega directa, banco ampliado | Del VLM | 22/26 | 17/26 |
| La anterior, con rescate de los objetos tardíos | Del VLM | 22/26 | 20/26 |

Volver a preguntar falla sobre todo porque la caja del VLM no coincide con ninguno de los dos candidatos, a veces porque es la caja de SAM2 la que se ha desviado. Con la imagen completa, el sistema tarda además otros 4,5 s en responder, y con el recorte, unos 2,1 s. La tercera fila cambia dos cosas a la vez: el VLM vuelve a localizar el segundo objeto durante la espera, y se reescriben las frases que servían para dos coches, como «the white car» en una escena con otro coche claro. Las cinco primeras filas usan 5 escenas de coches, y una de ellas cambia a partir de la tercera. Ninguna podía dar significación, ni con 5 de 5. Sirven para encontrar fallos, y no para comparar filas.

El banco ampliado tiene 26 escenas de 13 vídeos. Pedir el objetivo funciona en 22 de 26 (85 %; intervalo de Wilson al 95 %: del 67 % al 94 %), y cumple el criterio de 20. La prueba frente a la proporción que pide ese criterio no es significativa (*p* = 0,40). Cada vídeo aporta dos escenas, así que el intervalo es optimista: con 11 de 13 vídeos, iría del 58 % al 96 %. Pedir el segundo objeto funciona en 17 de 26 (65 %), y no lo cumple. Las frases van en inglés, el idioma del ajuste fino. La [[fig-5-9]] muestra un acierto y un fallo.

<!-- caption: Caja entregada en dos escenas de UAV123 cuando la orden pide el segundo objeto. Encima de cada imagen, la frase de la orden. En verde, la caja entregada; en azul, la anotada del segundo objeto; en rojo, la del objetivo. A la izquierda, un acierto; a la derecha, un fallo. -->

![](../figuras/entrega_entre_dos.png)

En el fallo de la figura, el coche negro no estaba aún en la imagen cuando el sistema lo buscó. El VLM no puede responder que no lo ve, y devolvió la caja del coche rojo. SAM2 la conservó, y el sistema entregó después el objeto equivocado con la etiqueta correcta.

El último intento, el rescate, añade dos cambios. El primero rechaza la caja de un candidato nuevo si coincide con la de otro ya guardado, y lo vuelve a buscar. El segundo actúa cuando la orden llega con una búsqueda en curso: el sistema espera a que termine y entrega su caja, y antes la descartaba. Los dos juntos recuperan dos escenas, entre ellas la del fallo de la figura, que es anterior al rescate. Una tercera pasa a acierto sin que actúe ninguno, por una respuesta más rápida del VLM. No se pierde ninguna de las 26, y el recuento llega justo a las 20 que pedía el criterio. La mejora no es significativa: agrupadas por vídeo, quedan 2 frente a 0 (*p* = 0,50). El segundo cambio tiene además un riesgo. Actuó en cuatro escenas. Una de ellas es de control: su objetivo mide 16×40 píxeles, muy poco para el VLM, y no cuenta entre las 26. El sistema esperó en las cuatro y entregó la caja entre 0,37 y 0,60 s después de la orden. Dos de las cuatro cajas estaban en el objeto equivocado, y la escena de control pasó así de acierto a fallo. Ese error no se nota: la caja es ajustada y el sistema no avisa.

En el simulador se compararon las dos formas de resolver la orden con las mismas escenas. Sin ocultaciones, las dos aciertan en 24 de 24 ejecuciones. Con ocultaciones, la entrega directa acierta en 24 de 24, y volver a preguntar, en 23. Con 28 escenas nuevas, la entrega directa acierta en 56 de 56 y volver a preguntar, en 55 de 56. Dos coches de color distinto sobre un fondo limpio son un caso demasiado fácil: el banco no separa los dos métodos, y no demuestra que sean equivalentes.

La selección se queda en propuesta por tres razones:

- **La entrega directa no entiende la orden.** Compara la frase de la orden con las guardadas letra por letra. El sistema conoce las dos frases de antemano, y acierta la elección por construcción. Lo que se mide es si la caja sigue sobre el objeto.
- **Pedir el segundo objeto solo llega al criterio con el rescate.** Llega justo a las 20 escenas pedidas, un 77 %, y en las mismas en las que se diseñó: no hay una prueba con escenas nuevas.
- **Hay pocas escenas.** De diez vídeos nuevos de UAV123 que se revisaron, ocho tenían un único objeto que seguir.

#### Mantener el objetivo

Si el sistema conserva la caja antes de la orden, importa saber cuánto dura. La primera medida parte de la caja verdadera en las 25 secuencias y deja a SAM2 solo. La caja está sobre el objetivo en 25 de 25 a los 8 s, en 24 a los 16 s y en 24 a los 24 s (intervalo de Wilson al 95 % en los dos últimos: del 80 % al 99 %). La comprobación se hace en esos tres instantes. En otros momentos, otras cuatro secuencias pierden el objetivo y lo recuperan. El criterio previo pedía 18 de 25. El resultado lo supera (binomial exacta a los 16 s frente a una proporción de 0,72, *p* = 0,0029), pero la significación se pierde al corregir por las pruebas de su Parte (Holm, *p* = 0,055), y se da como descriptivo.

La segunda medida comprueba si ayudarlo sirve. Se probaron tres formas, cada una con su conjunto:

- **Reanclaje cada 5,5 s.** El VLM vuelve a localizar el objeto en un recorte alrededor de la última caja, en las mismas 25 secuencias.
- **Reanclaje en secuencias difíciles.** Es la misma ayuda, cada 3 s, en 34 secuencias de UAV123 elegidas por ser difíciles para SAM2 y con la velocidad de la placa a 1.024 píxeles.
- **Un SAM2 algo mayor.** La versión *small* sustituye a la *tiny* en el sistema completo de la entrega directa, que ya incluye el reanclaje. Son las 26 escenas con las dos órdenes: 52 ejecuciones.

La [[tab-5-23]] muestra que ninguna mejoró el resultado. Sus discordantes son los casos que solo acierta la ayuda y los que solo acierta el sistema sin ella, en ese orden.

<!-- caption: Casos superados sin cada ayuda y con ella. En las dos primeras filas, la caja sigue sobre el objeto; en la tercera, la entrega cumple el criterio. VLM en la Jetson (Q8_0, 15 W, relojes fijados) y SAM2 en la RTX 3090, limitado a las imágenes por segundo que se indican. -->

| Ayuda | Imágenes por segundo | Sin la ayuda | Con la ayuda | Discordantes | *p* |
|---|---|---|---|---|---|
| Reanclaje cada 5,5 s | 6,15 | 24/25 | 22/25 | 1 y 3 | 0,63 |
| Reanclaje en secuencias difíciles | 2,69 | 28/34 | 26/34 | 1 y 3 | 0,63 |
| Un SAM2 algo mayor | 6,15 | 42/52 | 41/52 | 0 y 1 | 1,00 |

El reanclaje puede empeorar el resultado. El VLM responde con otro objeto de la misma clase, o recibe un recorte alrededor de una caja que ya se ha desviado, y el sistema acepta la respuesta. En la primera prueba aceptó los 100 reanclajes, porque no había un solapamiento mínimo que los rechazara. Las tres pruebas tienen pocas escenas discordantes: hacen falta al menos seis en la misma dirección para dar significación. No demuestran que las ayudas perjudiquen, y tampoco dan una razón para usarlas.

La última prueba busca comparar mantener con elegir en el mismo vídeo. Usa la orden que pide el objetivo como sustituto de mantener, y la que pide el segundo objeto como sustituto de elegir, con una escena de cada uno y sin el rescate. Se buscaban 25 vídeos aptos, y solo se hallaron 14. Pedir el objetivo funciona en 13 de 14, y pedir el segundo objeto, en 8. Las 5 escenas discordantes van en la misma dirección (McNemar exacta, *p* = 0,0625; *p* corregida por Holm en su Parte = 1). Falta una para la significación, y no hay más vídeos adecuados. Un vídeo más la daba (*p* = 0,031), y se retiró porque la caja anotada estaba sobre el suelo vacío.

Para saber si el fallo está en el VLM, se le enviaron 14 imágenes con las dos frases, 13 de ellas de los mismos vídeos. La otra es la del vídeo retirado. Acertó el objetivo en 13 y el segundo objeto en 12 (*p* = 1,0), y sin ese vídeo, los dos en 12 de 13. Con la imagen delante, el modelo localiza los dos casi por igual. Los datos apuntan a lo que ocurre antes y después: buscar un objeto que aún no está, y conservarlo hasta la orden.

#### Lo que esta Parte deja decidido

- **Tener la caja antes de la orden supera a calcularla después.** En UAV123, 21 de 25 secuencias en caliente frente a 5 de 25 en frío. Es el resultado con más respaldo estadístico de la Parte.
- **SAM2 sin ayuda está sobre el objetivo a los 24 s en 24 de 25 secuencias.** Parte de la caja verdadera y corre en la RTX 3090, y el resultado es descriptivo. Ninguna de las tres ayudas probadas lo mejoró.
- **Elegir entre dos objetos es una propuesta.** Pedir el objetivo funciona en 22 de 26 escenas, y pedir el segundo objeto, en 17 de 26, o en 20 con el rescate.
- **El sistema que se defiende mantiene un objetivo y lo entrega.** No elige entre varios ni anticipa la orden.

Estas pruebas usan vídeos grabados, en los que la cámara no responde al sistema. La Parte siguiente cierra el lazo: el dron se mueve según la caja que recibe.

### El vuelo en lazo cerrado

En las Partes anteriores con vídeo grabado, la cámara no responde al sistema. En un vuelo sí lo hace: el dron se mueve según la caja que recibe, y ese movimiento cambia la imagen siguiente. Esta Parte repite la comparación entre la entrega en caliente y en frío con un dron simulado que vuela con las órdenes de su propio controlador. Después mide en la placa lo que cuesta mantener un objetivo.

#### El banco de vuelo y el *renderer*

El banco une tres programas. ArduPilot SITL [@ardupilot] simula la física del dron y su autopiloto. Un segundo programa, el *renderer*, dibuja lo que ve la cámara desde la posición que da el primero. El tercero es el sistema de la tesis: recibe la imagen, sigue el objetivo y envía órdenes de velocidad.

La primera versión se probó en el ordenador de desarrollo, con Gazebo [@gazebo2024harmonic] como *renderer* y con cajas calculadas a partir de la geometría de la escena, sin VLM. En un vuelo de prueba, el controlador envió unas 20 órdenes por segundo y el lazo se cerró. La prueba descubrió además dos defectos anteriores:

- **La cámara apuntaba al cielo.** Era la causa del fallo contado en la sección 5.1.
- **ByteTrack [@zhang2022bytetrack] no recuperaba el objeto tras un hueco.** Le daba una identidad nueva en cada detección. Al corregirlo, el número de identidades bajó de 40 a 7 en el mismo vuelo.

Gazebo dibuja un mundo casi vacío, y el sistema debe distinguir un coche entre otros. Se sustituyó por CARLA [@dosovitskiy2017carla], un simulador de conducción con una ciudad y tráfico. La [[fig-5-10]] muestra su aspecto. Con 40 vehículos y sin el resto del sistema, CARLA dibujó 48,1 imágenes por segundo en la RTX 3090, en su modo síncrono. En los vuelos copia la posición del dron de ArduPilot. No copia su inclinación: la cámara mira siempre hacia abajo, como si llevara un estabilizador perfecto.

En los vuelos, CARLA funciona sin esperar al resto del sistema. En el modo síncrono, el mundo se detiene mientras el modelo calcula, y el retraso que se quiere medir desaparece. El precio es que dos vuelos con la misma semilla no son idénticos, y la subsección siguiente mide cuánto difieren.

Esa configuración tiene un defecto que se encontró al escribir esta memoria. Se fijó un paso de simulación de 0,05 s, y con un paso fijo y sin sincronizar, CARLA avanza tan rápido como puede [@carla2026synchrony]. El tráfico fue así más deprisa que el dron, que sigue el reloj real. El objetivo se había configurado entre 1,9 y 2,5 m/s, y sus posiciones guardadas dan 5,1 m/s (mediana de las 23 escenas con movimiento), unas 2,3 veces más. El resultado corresponde por eso a un objetivo de unos 5 m/s.

#### La entrega en caliente y en frío

La prueba principal usa 25 escenas de CARLA. El dron empieza siempre sobre el mismo cruce, a 45 m de altura, y el objetivo es siempre el mismo modelo de coche. Cada escena cambia el tráfico, el tiempo atmosférico y la velocidad. Cada escena se comprobó antes en un vuelo aparte, con dos requisitos: que el objetivo se moviera, y que el dron pudiera seguirlo con la caja verdadera. Se descartaron 3 de 28. La orden llega a los 8 s. Se comparan dos condiciones:

- **En caliente.** SAM2 conserva la caja del objetivo desde el principio, y el sistema la entrega en el instante de la orden. El dron sigue al objetivo desde el inicio.
- **En frío.** El dron espera inmóvil desde el inicio. Con la orden se toma la caja del objetivo en esa imagen, y se entrega 4,85 s después. SAM2 empieza con ella en la imagen de llegada, sin recorrer las intermedias.

La condición en frío es la más sencilla posible, y no la mejor: el dron no sigue a nadie antes de la orden. Los 4,85 s proceden de la primera prueba con UAV123, en la que el VLM respondía desde la placa.

En las dos condiciones, la caja inicial es la verdadera, y no la del VLM. Se había previsto usar el modelo, y una comprobación previa lo impidió. Desde arriba y a 60 m de altura, el VLM falló con la frase «the car» y con otras tres. Solo acertó con «the car in the center» (IoU de 0,33), que vale para un objetivo en el centro. A 45 m falló en los 8 objetivos que no lo estaban. El cambio se hizo antes de los 50 vuelos. La prueba mide por eso el momento de la entrega, y no la localización.

Los vuelos se ejecutaron en la RTX 3090, sin la placa. SAM2 trabajó a 1.024 píxeles y limitado a 2,69 imágenes por segundo, la medida más alta de la Jetson con ese tamaño; las otras van de 2,34 a 2,68. Los 4,85 s son una espera programada. Un vuelo se supera con tres condiciones: la caja está sobre el objetivo en la entrega (IoU ≥ 0,25), la cobertura en los 12 s posteriores a la orden es de 0,5 como mínimo, y la caja no pasa a otro vehículo. La [[tab-5-24]] da el resultado, y la [[fig-5-10]], un ejemplo.

<!-- caption: Vuelos superados en 25 escenas de CARLA con ArduPilot SITL. Caja inicial verdadera; SAM2 a 1.024 píxeles en la RTX 3090, limitado a 2,69 imágenes por segundo. -->

| Condición | Superados | Intervalo de Wilson al 95 % | Caja sobre el objetivo en la entrega |
|---|---|---|---|
| En caliente | 23/25 | del 75 % al 98 % | 23/25 |
| En frío | 2/25 | del 2 % al 25 % | 3/25 |

<!-- caption: Vista del dron en la misma escena con la entrega en caliente y en frío. En amarillo, la caja verdadera del objetivo, dibujada con un margen; en rojo, la caja del sistema. En frío, a los 2 s, el sistema no tiene aún una caja, y a los 12 s un edificio tapa al objetivo. -->

![](../figuras/vuelo_caliente_y_frio.png)

Los dos vuelos de una escena comparten la semilla y la configuración, y no el tráfico exacto. A los 0,5 s del inicio, la posición del objetivo en la imagen, de 640 píxeles de ancho, difiere menos de 15 píxeles en 19 escenas, 26 en una, y entre 216 y 551 en las otras 5. En estas últimas, el objetivo está en otro lugar o en otra calle. Las diferencias crecen después, y en 3 vuelos en frío el objetivo acabó parado al llegar la orden, aunque se movía en el vuelo previo que comprobó la escena.

En 21 escenas acierta solo la condición en caliente, y en ninguna acierta solo la fría (McNemar exacta, *p* = 9,5·10⁻⁷; *p* corregida por Holm en su Parte = 2,9·10⁻⁶; corregida en toda la tesis, 3,9·10⁻⁵). El cuaderno pedía trayectorias idénticas para esta prueba pareada, y no las hubo. Por eso se repitió el cálculo sin emparejar, y la conclusión es la misma: la prueba exacta de Fisher da *p* = 1,4·10⁻⁹. Sin las 5 escenas con el tráfico más distinto, son 20 de 20 en caliente y 2 de 20 en frío. Los dos cálculos son posteriores a los vuelos. Las escenas son independientes entre sí, y la *n* efectiva es 25. Tres escenas se volaron dos veces en cada condición, y el resultado no cambió.

La condición en frío falla porque el mundo no espera. Mientras se calcula la caja, el dron sigue inmóvil y el objetivo avanza. En 22 de las 25 escenas, el objetivo ya no está en la imagen cuando llega la caja: sale del todo 1,3 s después de la orden (mediana). La caja señala un lugar vacío, y SAM2 empieza a seguir lo que haya en él. Es lo que muestra la última imagen de la figura: el sistema sigue un trozo de calzada. En las otras 3 el objetivo está parado durante la espera. Dos son los aciertos en frío. En la tercera, la caja sigue sobre el objetivo, y el programa de puntuación la asigna al coche de al lado; se contó como fallo.

La velocidad del simulador agranda la pérdida de vista, y no explica la caja vieja. Con las posiciones guardadas se puede estimar qué pasaría si el tráfico hubiera ido 2,3 veces más despacio durante la espera. La caja seguiría sobre el objetivo en las mismas 3 escenas de 25, y el objetivo habría salido de la imagen en unas 18, y no en 22 (estimación). En caliente, un tráfico más rápido hace la prueba más difícil.

La diferencia mide por eso dos efectos juntos: tener la caja a tiempo y haber seguido al objetivo antes de la orden. Un dron que espera inmóvil a 45 m pierde de vista a un coche en marcha en poco tiempo, y en dos escenas el objetivo ya había salido al llegar la orden. Sin esas dos, la dirección es la misma.

De los dos fallos en caliente, uno es de SAM2, que pierde el vehículo unos 3 s antes de la orden y solo lo recupera a ratos. El otro es del banco: el objetivo queda fuera de la imagen durante todo el vuelo, SAM2 empieza con una caja también exterior, y acaba siguiendo un trozo de calzada. Los dos se contaron como fallo.

El resultado tiene el mismo límite que en la Parte anterior. Con un solo objetivo conocido de antemano, la condición en caliente no anticipa nada: lo mantiene. La conclusión es sobre los tiempos. En simulación, con la caja verdadera y la espera de la placa, una caja que existe antes de la orden permite seguir al objetivo, y con el dron inmóvil una caja calculada después llega tarde.

Se hicieron tres comprobaciones más. La primera pregunta si el movimiento del propio dron estropea el *carry*. Se volaron las mismas semillas de dos formas, también sin un tráfico idéntico: el dron sigue la caja de SAM2, o sigue la verdadera mientras SAM2 trabaja aparte. El error es la distancia en píxeles entre la caja de SAM2 y la verdadera. La diferencia mediana fue de −0,42 píxeles, a favor de seguir la caja de SAM2 (intervalo al 95 %: de −4,56 a 4,08; Wilcoxon, *p* = 0,60). No se aprecia un efecto, y el intervalo limita su tamaño. No es una prueba de equivalencia.

La segunda llevó SAM2 a la Jetson durante un vuelo de 28 s, con las imágenes enviadas por la red. La placa procesó unas 2,4 imágenes por segundo, a 1.024 píxeles. Sus cajas coincidieron con las que calculó la RTX 3090 sobre las mismas imágenes (IoU mediano de 0,96 en 52 pasos). El seguimiento tuvo una cobertura de 0,495 en ese vuelo, por debajo del 0,5 que se pide en la prueba principal. Es un caso único: demuestra que la conexión funciona, y no lo bien que sigue.

La tercera midió en la Jetson el tiempo que pasa entre tener una caja y tener a SAM2 siguiéndola sobre la imagen actual. La primera versión del programa arrancaba SAM2 en cada orden, y tardaba 6,31 s en 25 escenas grabadas de CARLA, con una caja 4,85 s vieja. Con una caja sin retraso tardaba 6,15 s, y el 80 % era cargar el programa y el modelo. Con SAM2 ya cargado, tarda 0,52 s con la caja vieja (medianas; diferencia mediana de 5,79 s; Wilcoxon, *p* = 1,2·10⁻⁵; *p* corregida por Holm en su Parte = 2,5·10⁻⁵). Mantenerlo cargado sin trabajo no frenó al VLM: 3.791 ms con él y sin él. La prueba usó imágenes de 512 píxeles.

Esa mejora no arregla la entrega en frío. Con la caja 4,85 s vieja, el IoU mediano es 0 con los dos programas, que saltan casi todas las imágenes intermedias. Si SAM2 las recorre todas, el IoU mediano sube a 0,60 y la caja queda sobre el objetivo en 17 de 25 escenas, y la entrega tarda 5,3 s en lugar de 0,5. Las dos salidas son un VLM más rápido o un recorrido más rápido de lo guardado.

#### El coste de mantener y la resolución

Mantener un objetivo obliga a SAM2 a trabajar mientras el operador no pide nada. Este bloque mide ese precio en la Jetson (15 W, relojes fijados). Son medidas de la placa, fuera del catálogo de afirmaciones, y sus *p* no llevan la corrección global.

La [[tab-5-25]] da el consumo de la placa entera durante 300 s. Cada valor es la mediana de tres repeticiones.

<!-- caption: Consumo de la Jetson (15 W, relojes fijados) durante 300 s según la carga. SAM2 en PyTorch, con el servidor del VLM parado. -->

| Carga | Potencia (W) | Imágenes por segundo | Energía por imagen (J) |
|---|---|---|---|
| Placa en reposo | 5,20 | — | — |
| VLM cargado, sin trabajo | 5,19 | — | — |
| SAM2 a 640 píxeles | 10,84 | 6,27 | 1,73 |
| SAM2 a 512 píxeles | 10,69 | 10,04 | 1,06 |
| VLM sin pausa | 11,50 | — | — |

Tener el VLM en memoria no cuesta energía, y mantener el objetivo cuesta 5,65 W más que el reposo. Para un dron que gastara 200 W al volar parado, ese coste sería de un 2,8 % (estimación con una potencia supuesta, porque el proyecto no tiene un dron). Mantener el objetivo durante 10 s gasta 108 J, lo mismo que pasar 10 s en reposo y localizarlo después. A la primera cifra hay que sumarle la localización inicial, así que mantener consume siempre más energía, a cambio de una caja actual. El ritmo no bajó en los 300 s, y la temperatura se estabilizó en unos 65 °C. Un vuelo más largo no se midió.

El segundo ajuste es el tamaño de la imagen. Los vuelos anteriores usaron 1.024 píxeles. La [[fig-5-11]] y la [[tab-5-26]] comparan siete tamaños en 38 secuencias de UAV123, a partir de la caja verdadera y durante 24 pasos, unos 9 s de vídeo.

<!-- caption: Ritmo de SAM2 y pasos en los que la caja sigue sobre el objetivo (IoU ≥ 0,25) según el tamaño de la imagen, en 38 secuencias de UAV123. Jetson, 15 W, relojes fijados, PyTorch. -->

![](../figuras/resolucion_y_ritmo.png)

<!-- caption: SAM2 según el tamaño de la imagen en 38 secuencias de UAV123. Jetson, 15 W, relojes fijados, PyTorch. Mantenidas son las secuencias con un IoU mediano de 0,25 o más. -->

| Tamaño (píxeles) | Imágenes por segundo | IoU mediano | Pasos con el objetivo | Mantenidas |
|---|---|---|---|---|
| 256 | 10,20 | 0,675 | 72,1 % | 28/38 |
| 384 | 9,64 | 0,760 | 76,8 % | 29/38 |
| 512 | 8,71 | 0,780 | 83,7 % | 32/38 |
| 640 | 5,76 | 0,811 | 85,9 % | 32/38 |
| 768 | 4,08 | 0,803 | 88,2 % | 33/38 |
| 896 | 2,99 | 0,805 | 89,7 % | 35/38 |
| 1.024 | 2,34 | 0,816 | 92,1 % | 36/38 |

El IoU mediano casi no cambia a partir de 640 píxeles, y el ritmo a 1.024 es 2,5 veces menor. Se eligió 640 por esas dos razones. La elección tiene un coste y una alternativa. A 1.024 se mantienen cuatro secuencias más, de objetivos pequeños. A 512 se mantienen las mismas 32 con un ritmo un 51 % mayor, y se descartó por su IoU mediano, algo menor. No había un criterio previo para esta comparación, y con estos datos 512 es igual de defendible. La de la sección 5.4, con otros vídeos, pedía perder 5 puntos como máximo, y ahí 640 pierde 6,2: la configuración final incumple ese criterio. Las velocidades de esta tabla y las de la [[tab-5-15]] proceden de programas de medida distintos.

Con 640 como base se probaron cuatro cambios más:

- **El codificador en TensorRT.** El ritmo sube de 5,76 a 6,88 imágenes por segundo, un 19,5 %, con el mismo número de secuencias mantenidas, 32 de 38. Se adoptó. La comprobación previa pedía un IoU de 0,99 entre las máscaras con TensorRT y sin él tras 24 pasos, y dio 0,84. En el primer paso son iguales, y la diferencia crece en una de las tres secuencias. La prueba siguió con esa excepción anotada, porque el acierto se mide después contra la caja verdadera.
- **Menos imágenes en memoria.** SAM2 solo usa las últimas imágenes guardadas. Con 16, la salida es idéntica a la de guardar 100, y se liberan unos 670 MB. Los vuelos guardaban 32, así que en ese caso el ahorro es menor.
- **Un recorte de 512 píxeles alrededor de la última caja.** El recorte se amplía a 640 píxeles. Queda cerca de la imagen de 1.024 (35 secuencias frente a 36, con las 12 que sirvieron para elegirlo) a 2,7 veces su ritmo. Frente a la imagen completa a 640, la mejora no es significativa en las 26 secuencias reservadas para la prueba (*p* = 0,09). Queda como opción para objetivos pequeños.
- **Un SAM2 algo mayor.** La versión *small* mantiene 34 de 38 secuencias, dos más (*p* = 0,50; con dos discordantes no podía ser significativo), y es más lenta. No se adoptó.

#### Otros *trackers* en la placa

Las pruebas anteriores usan solo SAM2 *tiny* o *small*. Un barrido posterior a los experimentos de las seis Partes comparó en la Jetson (15 W, relojes fijados, PyTorch) SAM2 *tiny* con SAMURAI, DAM4SAM y AsymTrack-B. Usó 30 secuencias enteras de UAV123, de hasta 3.085 imágenes, con la caja verdadera al inicio y sin el VLM en marcha. Es una caracterización de la placa: no tuvo un criterio general fijado antes, y queda fuera del catálogo de afirmaciones. Sus *p* llevan la corrección de Holm solo dentro de cada grupo de comparaciones.

Cada *tracker* se midió de dos formas. Sin ritmo, procesa todas las imágenes, tarde lo que tarde. A ritmo real, el vídeo avanza a 30 imágenes por segundo, el *tracker* salta las que no alcanza y la caja anterior se mantiene hasta que llega la siguiente. La extrapolación mueve esa caja con la velocidad de las dos últimas respuestas. La [[tab-5-27]] usa las 25 secuencias comunes a todas las filas.

<!-- caption: Trackers en la Jetson (15 W, relojes fijados, PyTorch) en 25 secuencias enteras de UAV123, con la caja verdadera al inicio. El IoU es la mediana entre secuencias del IoU medio de cada una. El tamaño de AsymTrack-B es el de su zona de búsqueda. -->

| *Tracker* | Entrada (píxeles) | Tiempo por imagen (ms) | IoU sin ritmo | IoU a ritmo real | IoU a ritmo real, con extrapolación |
|---|---|---|---|---|---|
| SAM2 | imagen completa, 640 | 180,7 | 0,701 | 0,308 | 0,525 |
| SAMURAI | imagen completa, 640 | 189,1 | 0,747 | 0,295 | 0,523 |
| DAM4SAM | imagen completa, 640 | 212,8 | 0,733 | 0,270 | 0,506 |
| SAM2 | recorte de 640 | 159,3 | 0,785 | 0,344 | 0,604 |
| SAM2 | recorte de 512 | 100,7 | 0,761 | 0,439 | 0,634 |
| AsymTrack-B | recorte variable, 384 | 29,4 | 0,775 | 0,713 | 0,733 |

**SAMURAI y DAM4SAM rinden de forma parecida.** Usan los mismos pesos de SAM2.1 *tiny* y cambian la memoria. En la comparación emparejada sin ritmo no se aprecia una diferencia a 640 píxeles (29 secuencias; diferencia mediana de DAM4SAM menos SAMURAI de −0,005; *p* = 0,61) ni a 768 (30 secuencias; −0,001; *p* = 0,61). A 960 píxeles gana DAM4SAM por 0,008 (21 de 30; *p* = 0,035), con 407 ms por imagen frente a 381. Ninguno de los dos corrige el límite de SAM2 en esta placa, que es el tiempo.

**AsymTrack-B sostiene el ritmo del vídeo.** Sin ritmo no se aprecia una diferencia con SAM2 sobre el recorte de 512 (30 secuencias; diferencia mediana de −0,009; gana en 14). A 30 imágenes por segundo lo supera en 20 de 25, con una diferencia mediana de 0,168 (*p* = 0,0039), que baja a 0,082 con la extrapolación (*p* = 0,039). El criterio escrito para esta comparación pedía ganar en tres de las cuatro velocidades probadas, de 15 a 120 imágenes por segundo, con la extrapolación y sin ella. Se cumplió en las cuatro sin extrapolación y solo en dos con ella, así que la comparación no supera su criterio. Las 25 secuencias favorecen además a AsymTrack-B: faltan las cinco de 720 × 480 píxeles, donde el recorte de 512 no cabe y el IoU de AsymTrack-B sin ritmo va de 0,058 a 0,437.

**La pérdida sigue sin una señal fiable.** En las 33 secuencias de UAV123 con ausencias del objetivo, la confianza de AsymTrack-B separa las imágenes con objetivo y sin él con un área bajo la curva ROC de 0,711, donde 0,5 equivale al azar. Con DAM4SAM a 640 píxeles se probó a retirar la caja cuando la confianza baja respecto a las imágenes recientes. Al fijar los umbrales con 32 secuencias y evaluar la restante, mejora en 18 de 33, y la mejora no es significativa (*p* = 0,058).

El resto de la tesis mantiene el objetivo con SAM2 porque sus pruebas son anteriores a este barrido. AsymTrack-B es la alternativa que más acerca el seguimiento al ritmo de la cámara en esta placa. Faltan su consumo, su coste con el VLM trabajando a la vez y la comparación con la configuración final de SAM2, que usa TensorRT.

#### Señalar además de describir

La última prueba, también en la Jetson, cambia la forma de pedir el objetivo: el operador lo señala con un punto en la imagen, además de describirlo. El VLM recibe la misma frase y un recorte alrededor de ese punto. El punto es el centro de la caja verdadera, así que equivale a un operador que no se equivoca. En las 26 escenas de la Parte anterior, señalar acierta el objetivo en 24 y el segundo objeto en 26, y la frase sola, en 22 y 24. Las diferencias no son significativas (*p* = 0,63 y *p* = 0,50), y con tan pocas discordantes no podían serlo. Estos recuentos no se comparan con los de la [[tab-5-22]]: aquí el objeto se localiza en la imagen de la orden, y no se mide el flujo completo con las cajas guardadas.

#### Lo que esta Parte deja decidido

- **Mantener y entregar funciona en lazo cerrado.** Con el dron volando en simulación, 23 de 25 vuelos en caliente frente a 2 de 25 en frío, con la caja inicial dada.
- **Durante la espera se pierden a la vez la caja y la vista.** En 22 de 25 vuelos en frío, el objetivo ya había salido de la imagen al llegar la caja, con un tráfico unas 2,3 veces más rápido de lo configurado.
- **La localización del VLM dentro de este lazo queda sin demostrar.** Desde arriba y a 45 m, el modelo no distinguió el objetivo entre otros vehículos.
- **Mantener cuesta 5,65 W y no se degrada en 300 s.** Se midió a 640 píxeles con PyTorch.
- **SAM2 no alcanza el ritmo de la cámara en la placa, y AsymTrack-B sí.** A 30 imágenes por segundo, el *tracker* ligero conserva mejor la caja en 20 de 25 secuencias. No se ha medido junto al VLM.
- **La configuración final no ha volado.** Es SAM2 *tiny* a 640 píxeles, con el codificador en TensorRT y 16 imágenes de memoria. Los vuelos se hicieron a 1.024 con PyTorch, y el consumo de la configuración final no se midió.

### La discusión de conjunto

Las seis Partes responden por separado a preguntas distintas. Esta sección las une en una sola conclusión: en esta placa, un modelo de visión y lenguaje sirve para iniciar un seguimiento, y no para reaccionar a tiempo. La arquitectura que los datos apoyan localiza el objetivo al inicio, lo mantiene con SAM2 y entrega esa caja cuando llega la orden. La readquisición tras una pérdida forma parte del diseño, y es lenta y sin validar.

#### La espera limita al sistema incluso cuando el modelo acierta

La primera Parte buscaba un modelo que acertara. La segunda lo encontró: acierta en torno al 60 % de las expresiones de RefDrone con un solo objeto, sin una pérdida apreciable al pasar a la Jetson. Una respuesta con la imagen completa tarda entre 4 y 5 s en la placa, y en ese tiempo el objetivo se mueve.

La cuarta Parte da la prueba más directa. En 24 de las 25 secuencias de UAV123, la caja del modelo es buena en la imagen que recibió, y solo en 4 sigue sobre el objetivo cuando llega. Un modelo con más acierto y la misma espera tendría ahí el mismo problema. La espera se puede reducir: si se sabe qué zona mirar, por una caja previa o porque la señala el operador, un recorte centrado en esa zona la baja a 1,9 s. El objetivo se mueve también en ese tiempo.

El acierto sigue siendo un límite en otros casos. El modelo falla en los objetos más pequeños, no distinguió al objetivo del vuelo desde 45 m de altura y puede devolver una caja sobre un objeto que no es el pedido.

#### Una caja previa a la orden supera a una posterior

Tener la caja antes de la orden, en lugar de calcularla después, se midió en dos diseños, resumidos en la [[tab-5-28]]. En los dos, la condición que tiene la caja en el momento de la orden supera a la que la calcula después. En ambos, los pares discordantes van todos en la misma dirección. Los de los vídeos se cuentan tras corregir los que comparten origen.

<!-- caption: Comparaciones entre tener la caja antes de la orden, que llega a los 8 s, y calcularla después. SAM2 en la RTX 3090, con el ritmo limitado. La p de Holm se da dentro de su Parte y en toda la tesis. -->

| Diseño | Caja previa | Caja posterior | Pares discordantes | Holm, Parte | Holm, tesis |
|---|---|---|---|---|---|
| Vídeo; caja del VLM en las dos | 21/25 | 5/25 | 15 y 0 | 0,0013 | 0,0023 |
| Vuelo simulado; caja verdadera en las dos | 23/25 | 2/25 | 21 y 0 | 2,9·10⁻⁶ | 3,9·10⁻⁵ |

La segunda fila cambia las imágenes, el movimiento de la cámara y el origen de la caja. La misma dirección aparece así con una cámara que responde, en un solo escenario simulado y con la caja verdadera. El 23 de 25 de la cuarta Parte no entra en la tabla: su caja verdadera llega sin espera, y es una referencia ideal que ningún sistema alcanza.

La diferencia es grande por dos razones, y solo una es el retraso. La otra es el diseño de la condición en frío. En los vídeos, SAM2 empieza en la imagen de llegada con una caja vieja. En el vuelo, el dron espera inmóvil y pierde de vista al objetivo. Un sistema en frío que iniciara SAM2 en la imagen enviada fallaría menos, y no se midió en las 25 secuencias. Hay un indicio de cuánto en las escenas grabadas de CARLA de la sección 5.6: al recorrer todas las imágenes intermedias, la caja acaba sobre el objetivo en 17 de 25, y ese recorrido tarda 5,3 s. Las dos comparaciones de la tabla miden así la ventaja frente a la condición en frío más sencilla. El tamaño de la diferencia es propio de estos diseños, y lo que se defiende es su dirección.

#### Mantener es posible, y su precio es conocido por partes

Tener la caja antes de la orden exige conservarla. Las medidas de esa capacidad, de su consumo y de su ritmo proceden de configuraciones distintas, y ninguna reúne las tres:

- **La duración.** SAM2 tiene la caja sobre el objetivo a los 24 s en 24 de 25 secuencias, con la caja verdadera al inicio. Trabajó a 1.024 píxeles en la RTX 3090, limitado a 6,15 imágenes por segundo. En la Jetson se siguieron secuencias enteras, con otros tamaños y otra medida (sección 5.6).
- **El consumo.** En la Jetson, a 640 píxeles y con PyTorch, mantener cuesta 5,65 W más que el reposo. El servidor del VLM estaba parado.
- **El ritmo.** En la Jetson, a 640 píxeles y con TensorRT, SAM2 procesa 6,88 imágenes por segundo. Con el VLM trabajando a la vez, el ritmo baja: a 1.024 píxeles quedó en menos de la mitad.

Ninguna de las tres ayudas probadas para mantener la caja mostró una mejora, y las pruebas solo podían detectar una grande. El VLM introdujo además errores nuevos al reanclar con otro objeto de la misma clase. Eso no contradice la tercera Parte, en la que un recorte corrige una deriva de media caja: allí el recorte contiene siempre el objetivo.

#### La selección entre candidatos queda como propuesta

La alternativa a mantener un objetivo es mantener varios y elegir al recibir la orden. Es más ambiciosa, porque el objetivo pedido puede ser cualquiera de los guardados. Los datos de la sección 5.5 no bastan para defenderla: la elección se resuelve por construcción, y pedir el segundo objeto solo llega al criterio con el rescate, en las escenas en las que se diseñó.

Tampoco se ha demostrado que la selección sea peor que mantener un solo objetivo. En la única comparación, los dos objetos no son igual de difíciles, así que la prueba no aísla el coste de elegir. Los pares discordantes fueron además cinco, y hacían falta seis para la significación.

#### La regla de diseño que queda

La regla puede servir a otros sistemas con un modelo lento y un mundo que se mueve, aunque solo se probó en este: el modelo lento trabaja antes de que haga falta su respuesta, y otro rápido la mantiene al día. Este trabajo aporta la medida de la espera en una placa de 8 GB, y la comprobación, en vídeo y en simulación, de que una caja previa a la orden reduce su efecto, con SAM2 en una GPU de escritorio.

### Las amenazas a la validez

Esta sección reúne los límites que afectan a más de un resultado. Los de cada experimento están en su sección.

#### La validez de las conclusiones estadísticas

El catálogo de afirmaciones de la tesis contiene 77, y 45 tienen una prueba con un valor de *p*. De las otras 32, 12 son descriptivas, 12 no tenían un criterio fijado antes y solo llevan un intervalo, 3 no tuvieron pares discordantes, 3 no tienen datos utilizables y 2 conservan solo agregados. De las 45, 12 son significativas con la corrección de Holm entre las pruebas de su Parte, y 11, con la corrección en toda la tesis. La que solo lo es dentro de su Parte es la prueba de que la exportación de la segunda Parte conserva el acierto.

La corrección por Parte se justifica porque cada una responde a una pregunta distinta, con sus criterios escritos por separado. Se eligió, sin embargo, después de ver los dos recuentos. Por eso la [[tab-5-28]] da las dos *p*.

- **Las muestras son pequeñas.** Los resultados principales de las Partes IV a VI usan 25 casos. Basta para ver diferencias grandes, y no para descartar las pequeñas.
- **Diez pruebas no podían ser significativas.** Con su tamaño, ningún resultado posible llegaba a 0,05. Sus fallos no se presentan como hallazgos.
- **La muestra creció después de ver datos.** Las comparaciones con vídeo empezaron con 6 secuencias y se ampliaron a 25, que incluyen las 6 primeras. Las 25 se fijaron antes de ejecutar la segunda prueba.
- **Los vídeos se reutilizan.** Las Partes IV y V usan UAV123, en parte con las mismas secuencias. La *n* efectiva corrige las repeticiones dentro de una prueba, y no entre pruebas.
- **Hay medidas que cuentan dos veces.** Dos pares de afirmaciones del catálogo comparten la misma medida. Aumentan el número de pruebas, lo que hace la corrección algo más exigente, y también el recuento de las significativas.
- **Significativo no quiere decir mejor.** Entre las 11 está la pérdida de acierto de la primera Parte al exportar el modelo. Está también el banco de escenas simuladas, que pasó de 3 a 12 escenas válidas de 12 al cambiar los umbrales y el filtro de las escenas, con el mismo generador.
- **Tres afirmaciones no tienen datos utilizables.** Dos solo sobreviven en un texto, y otra se midió con la cámara mal orientada. Ninguna se defiende.

#### La validez interna

- **Las máquinas se mezclan.** De las 77 afirmaciones, 7 se midieron enteras en la Jetson, 17 en la RTX 3090 y 51 combinan las dos; 2 no tienen máquina asignada. Lo habitual en las Partes IV y V es el VLM en la placa y SAM2 en la RTX 3090.
- **SAM2 fue más rápido que en la placa.** A 1.024 píxeles y sin TensorRT, la placa procesa 2,69 imágenes por segundo en la mejor de sus medidas. Las simulaciones de la cuarta Parte lo ejecutaron sin límite, a unas 20, y los vídeos de las Partes IV y V, a 6,15. La velocidad máxima de 2,5 m/s y los resultados de vídeo no se repitieron al ritmo de la placa, salvo el reanclaje en secuencias difíciles. Los vuelos de la sexta Parte sí lo usan, y son otro experimento. El barrido de *trackers* de la sección 5.6 también corre en la placa a ritmo real, y no incluye la espera del VLM.
- **El arranque en caliente tuvo más tiempo del real.** El programa recorre las imágenes anteriores a la orden sin contar el reloj. La placa necesitaría unos 12 s antes de la orden, y no los 8 s de la prueba (estimación).
- **La condición en frío parte con desventaja.** SAM2 empieza con una caja vieja en los vídeos, y el dron espera inmóvil en los vuelos. Las dos elecciones agrandan la diferencia.
- **La caja verdadera sustituye al VLM en varias pruebas.** Ocurre en los vuelos, en la duración del seguimiento y en el recorte. Esas pruebas miden la pieza siguiente con una localización perfecta, y el sistema real tendría además los errores del modelo.
- **El rescate se evaluó donde se diseñó.** No hay escenas nuevas que lo confirmen.
- **La validación se reutilizó.** Los mismos 439 ejemplos de RefDrone sirvieron para decisiones de diseño, como la resolución, el formato de la respuesta y el margen del recorte, y para dar el acierto final.
- **Los vuelos comparados no vieron el mismo tráfico.** Comparten la semilla, y en 5 de las 25 escenas el objetivo empieza en otro lugar. La dirección se mantiene sin emparejar y sin esas escenas (sección 5.6).
- **No hubo una revisión independiente de los experimentos.** Los criterios se fijaron por escrito antes de medir, y algunas condiciones cambiaron después. En los vuelos cambiaron la altura, los parámetros del controlador y el origen de la caja, y en el banco de escenas, los umbrales. Cada cambio está anotado en su sección o en el cuaderno de la campaña.

#### La validez de las medidas

- **El criterio de acierto es permisivo.** Un IoU de 0,25 acepta una caja que solo coincide en parte. Es suficiente para iniciar un seguimiento, y no equivale a una localización precisa.
- **Un indicador guardado era erróneo.** El de los vuelos en frío dice que el objetivo sigue en la imagen en las 25 entregas. El programa no comprobaba los bordes de la imagen, y el cálculo con las posiciones guardadas da 3 de 25. El texto usa este último. Otros indicadores pueden tener errores que no se han visto.
- **El tráfico del vuelo fue unas 2,3 veces más rápido que el reloj** (sección 5.6). El objetivo se perdió de vista en más escenas de las que habría perdido a la velocidad configurada.
- **La espera del vuelo es fija.** Se programaron 4,85 s, que es una medida de la placa con otras imágenes, y no la respuesta del modelo en ese vuelo.

#### La validez externa

- **No ha volado ningún dron real.** El viento, la vibración y la radio quedan fuera. La cámara simulada está perfectamente estabilizada, y su imagen es sintética. El consumo del vuelo es una estimación.
- **El sistema completo no se ha probado de extremo a extremo.** Con el lazo de control completo, los dos modelos solo se ejecutaron a la vez en la placa en la simulación de la cuarta Parte, con el coche a 0,25 m/s. Ni la entrega en caliente ni el vuelo principal se probaron así.
- **Los vuelos son de un solo lugar.** Las 25 escenas comparten cruce, altura, ciudad simulada y modelo de coche.
- **Los objetivos son lentos.** El límite que se defiende con el VLM en el lazo es de 2,5 m/s, en una simulación a baja altura y con SAM2 en la RTX 3090. Los vuelos siguieron objetivos de unos 5 m/s, con la caja inicial verdadera. No hay vuelos con velocidades de carretera.
- **La placa y el modelo son uno.** Los tiempos valen para una Jetson Orin Nano de 8 GB a 15 W con los relojes fijados. Un modelo más rápido u otra placa cambian el tamaño de la espera, y con él la ventaja de tener la caja a tiempo.
- **El lenguaje se ha usado poco.** Las frases de los vídeos son genéricas, como «the car», y las expresiones complejas solo se midieron en imágenes sueltas de RefDrone. Todas están en inglés. No se midió el español ni ningún otro idioma.

La [[tab-5-29]] resume hacia dónde empuja cada amenaza en los resultados principales.

<!-- caption: Sentido del sesgo de las amenazas principales. -->

| Amenaza | Resultado afectado | Sentido |
|---|---|---|
| SAM2 más rápido que en la placa | Velocidad máxima, duración y arranque en caliente | Favorece a la tesis |
| Más tiempo del real antes de la orden | Arranque en caliente | Favorece a la tesis |
| Condición en frío con desventaja | Caja previa frente a caja posterior | Favorece a la tesis |
| Objetivo conocido de antemano | Caja previa frente a caja posterior | Favorece a la tesis |
| Tráfico más rápido que el reloj | Vuelo en frío | Favorece a la tesis |
| Tráfico más rápido que el reloj | Vuelo en caliente | Va en contra |
| Tráfico distinto en cada vuelo | Comparación pareada del vuelo | Desconocido |
| Caja verdadera en lugar del VLM | Vuelo y duración | Favorece a la tesis |
| Validación reutilizada | Acierto del modelo | Favorece a la tesis |
| Medidas que cuentan dos veces | Corrección de Holm y recuento de significativas | En los dos sentidos |
| Un solo cruce y sin dron real | Vuelo en lazo cerrado | Desconocido |
