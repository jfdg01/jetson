# Qwen2-VL-2B en la placa: ajuste fino y tamaño de la imagen

Primera parte de `vlm-en-la-placa` (#37). El ajuste fino casi duplica el acierto en la Jetson, y bajar la imagen de 1.024 a 768 píxeles cuesta 10 puntos a cambio de responder en algo más de la mitad del tiempo.

| Modelo | Lado mayor | Acierto (IoU ≥ 0,25) | IoU medio | Respuestas legibles | Tiempo por imagen | RAM máxima de la placa | Potencia (`VDD_IN`) |
|---|---|---|---|---|---|---|---|
| Ajustado | 1.024 px | 63,1 % (277/439) | 0,477 | 100 % | 4,32 s | 4.905 MB | 10,9 W |
| Ajustado | 768 px | 53,1 % (233/439) | 0,349 | 100 % | 2,34 s | 4.736 MB | 11,4 W |
| Sin ajustar | 1.024 px | 32,8 % (144/439) | 0,207 | 99,3 % | 5,25 s | 4.685 MB | 10,9 W |
| Sin ajustar | 768 px | 23,0 % (101/439) | 0,130 | 100 % | 3,22 s | 4.503 MB | 11,5 W |

El tiempo y la potencia son medianas. Una respuesta ilegible cuenta como fallo, con IoU 0.

| Comparación | Diferencia de acierto | IC del 95 % |
|---|---|---|
| Ajustado − sin ajustar, a 1.024 px | +30,3 puntos | 26,1 a 34,6 |
| Ajustado − sin ajustar, a 768 px | +30,1 puntos | 25,5 a 34,8 |
| 1.024 − 768 px, ajustado | +10,0 puntos | 6,2 a 13,7 |
| 1.024 − 768 px, sin ajustar | +9,8 puntos | 5,5 a 14,0 |

Los intervalos salen de un *bootstrap* pareado por imagen, porque los 439 ejemplos proceden de 316 imágenes.

## Condiciones

- Jetson Orin Nano 8 GB, 15 W, `jetson_clocks`, `llama-server` en el commit `57fe1f0`, `-ngl 99 -c 4096 -np 1`, pesos en Q8_0 y proyector en F16.
- Los 439 ejemplos de validación de RefDrone con una sola caja, con la imagen completa.
- El VLM va solo, sin el *tracker* y sin vídeo a ritmo real: en la tesis, estas cifras entran como comparativa.
- El tiempo incluye el envío de la imagen desde el PC por ssh, con una mediana de 103 ms a 1.024 px y de 64 ms a 768 px.

## Límites

- Cada modelo recibe su orden: el ajustado, la caja de 0 a 100 con la que se entrenó, y el modelo sin ajustar, un JSON de 0 a 1.000. La comparación mide el modelo junto con su orden. La respuesta en JSON tiene 31 *tokens* y la corta 12, y de ahí sale la diferencia de tiempo.
- El ajustado se entrenó a 1.024 px. Su caída a 768 px no dice qué haría un modelo entrenado a ese tamaño.
- Las cajas verdaderas están redondeadas a la escala de 0 a 100.
- Las tres respuestas ilegibles dan la caja dos veces. Contarlas como aciertos sube el acierto del modelo sin ajustar a 1.024 px en 0,7 puntos como máximo.

## Los modelos

Los dos están en `/home/jfdg/grounding` de la placa. El modelo sin ajustar es `Qwen/Qwen2-VL-2B-Instruct`, convertido con el `convert_hf_to_gguf.py` del mismo commit de llama.cpp, y su copia está en `/mnt/hdd/jetson-data/qwen2vl-base`.
