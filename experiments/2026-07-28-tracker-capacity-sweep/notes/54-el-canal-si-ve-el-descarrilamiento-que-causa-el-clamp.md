# El canal sí ve el descarrilamiento que causa el clamp

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T10:25Z -> 2026-08-05T10:28Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de los JSON de la nota 51.
**Datos:** `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias pareadas de UAV123.
**Código:** `analysis/clamp_derail.py`, pre-registro en
[`PREREG-ve-el-canal-el-descarrilamiento.md`](PREREG-ve-el-canal-el-descarrilamiento.md)
(sellado 10:25Z).

**Toda la tabla de esta nota es DESCRIPTIVA: n = 12 secuencias, por debajo del mínimo de 25**
(regla 4 del pre-registro). Los p aparecen porque estaban pre-registrados, no porque la celda esté
apoderada.

## 1. Por qué existe esta tanda

El §8 de la nota 53 cerró con una recomendación para la Parte VI que **no estaba medida**: si el
clamp entra, que entre con una salvaguarda que detecte el descarrilamiento, "y los canales para
detectarlo ya están medidos y siguen funcionando con el clamp puesto". Eso se apoyaba en un solo
descriptivo (el nivel de `conf_cos` de `person19_3` cayendo de 0.520 a 0.058). Una defensa que falla
en silencio es peor que no tener defensa, porque en lazo cerrado la caja alimenta la ley de control.
Así que la pregunta va directa y por fotograma.

## 2. Qué se midió y con qué comando

Etiqueta por fotograma, sólo donde hay GT:

- **descarrilado** = `IoU(asym_clamp, GT) < 0.1` **y** `IoU(asym_b, GT) >= 0.5`.
- **sano** = `IoU(asym_clamp, GT) >= 0.5`.
- La banda intermedia se descarta, declarado en el §2 del pre-registro y no después de ver números.

La condición sobre `asym_b` es lo que hace la etiqueta específica del clamp: no marca "fotograma
difícil", marca **fotograma que el brazo libre resuelve y el acotado no**. Sobre esos dos grupos,
`auc_pres` del canal del brazo con clamp, con el sano como clase positiva: por encima de 0.5 el canal
está alto cuando el brazo todavía tiene el objetivo.

```
.venv-ft/bin/python analysis/clamp_derail.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

El autocomprobante pasa: `iou` da 1.0, 0.0 y 50/150 en los tres casos a mano, la etiqueta descarta la
banda intermedia en un caso a mano, y `mean_iou` mediano de `asym_b` sale 0.645 como en la nota 51.

## 3. La tabla

Reparto de fotogramas sobre las 33 secuencias: **19 745 sanos**, **2 123 descarrilados por el
clamp** y **498 al revés** (falla el libre y acierta el acotado). El clamp rompe unas cuatro veces
más fotogramas de los que arregla, y arregla algunos.

Familia Holm de 2, una muestra contra 0.5, n = 12 secuencias con 5+5:

| id | canal | n | mediana | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- |
| **D1** | `conf_cos` sano contra descarrilado | 12 | **0.963** | 9.8e-04 | 2.0e-03 | **el coseno ve el descarrilamiento** |
| **D2** | `conf` sano contra descarrilado | 12 | **0.821** | 9.8e-04 | 2.0e-03 | **el pico ve el descarrilamiento** |

Nivel mediano del canal, descriptivo:

| canal | en fotogramas sanos | en descarrilados |
| --- | --- | --- |
| `conf_cos` | 0.645 | **0.104** |
| `conf` | 0.541 | 0.358 |

Por secuencia, las ocho con más fotogramas descarrilados:

| secuencia | sanos | descarrilados | auc `conf_cos` | auc `conf` |
| --- | --- | --- | --- | --- |
| `person19_3` | 300 | 921 | 0.996 | 0.797 |
| `group3_2` | 221 | 498 | 0.880 | 0.969 |
| `person7_1` | 983 | 195 | 0.792 | 0.990 |
| `person16` | 383 | 150 | 0.989 | 0.832 |
| `bird1_3` | 128 | 87 | 0.894 | 0.853 |
| `uav1_3` | 254 | 71 | 0.745 | 0.583 |
| `uav2` | 1 | 52 | — | — |
| `car12` | 13 | 36 | 1.000 | 0.542 |

21 de 33 secuencias quedan fuera por no llegar al mínimo 5+5, casi todas por no tener descarrilamientos.

## 4. El mecanismo: el coseno mide lo que el clamp rompe

`conf_cos` es NCC contra la plantilla del fotograma 0. Un descarrilamiento es, por definición, la
ventana centrada en otra cosa: el parecido con la plantilla se cae y el canal lo dice casi sin
solaparse (0.963 de AUC mediano, nivel de 0.645 a **0.104**). `conf` separa peor (0.821, nivel de
0.541 a 0.358) y por la razón que predije: es el pico del mapa de respuesta, y un pico alto sobre el
objeto equivocado es perfectamente posible — el modelo está seguro, sólo que de otra cosa.

Esto cierra el arco del clamp con una asimetría útil: **lo que el clamp rompe es exactamente lo que
el canal más barato detecta**. La nota 52 ya había medido que el clamp no cuesta canal de presencia;
ésta añade que además el canal sirve para vigilar al propio clamp.

## 5. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| D1 **>= 0.70** y por encima de D2 | **0.963** contra 0.821: acertada |
| n pequeño, **entre 3 y 10 secuencias** | **12**: fuera por poco, y sigue por debajo de 25 |
| nivel de `conf_cos` en descarrilados **por debajo de 0.15** | **0.104**: acertada |

Tercera predicción seguida que sale, y otra vez con poco mérito: se escribió sabiendo lo que la nota
53 midió en `person19_3`. Lo único que estaba de verdad en duda era si el patrón de una secuencia
aparecía en las demás.

## 6. Cómo no sobreleer esta tabla

1. **n = 12, por debajo del mínimo de 25 del proyecto.** Toda la tabla es descriptiva. Los p son los
   pre-registrados y salen bajos, pero un Wilcoxon de 12 muestras no convierte esto en un resultado
   apoderado.
2. **La etiqueta es circular por construcción y hay que saberlo.** "Descarrilado" se define con la
   GT, y el canal se evalúa contra esa definición. Esto mide **si la señal existe**, no si una puerta
   con umbral fijo la explotaría en línea sin GT. Eso es otra tanda.
3. **No hay umbral.** `auc_pres` es orden, y las notas 49 y 52 ya enseñaron lo caro que sale
   confundir orden con valor. Un AUC de 0.963 no dice dónde poner el corte.
4. **Las 21 secuencias excluidas no son ruido, son la mayoría.** El descarrilamiento se concentra en
   pocas secuencias, así que estas 12 son la cola de la nota 51 mirada de cerca.
5. **Los 498 fotogramas "al revés"** (el clamp acierta y el libre falla) no se analizaron con canal.
   Existen, se cuentan y no se interpretan aquí.
6. **UAV123, en diferido, sin lazo de control.** El clamp nació de un fallo en CARLA que esta serie
   de notas sigue sin reproducir.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.** Son IoU y canales sobre cajas ya medidas; el único
  fotograma del arco (`person19_3` f1047) está abierto e interpretado en el §5 de la nota 51.
- Ninguna puerta ni umbral operativo sobre `conf_cos`: sólo la separabilidad.
- Nada sobre qué hacer al detectar el descarrilamiento (reanclar, soltar el clamp, abstenerse).
- Los fotogramas donde el clamp gana.
- Nada en CARLA ni en lazo cerrado.

## 8. Interpretación, marcada como interpretación

Lectura mía: el clamp es **vigilable**. Cuando descarrila, lo hace de una forma que el canal más
barato del sistema ve casi perfectamente, y con un nivel absoluto (0.104 contra 0.645) que sugiere
que un umbral existe aunque esta tanda no lo fije. Para la Parte VI eso convierte la recomendación
de la nota 53 en algo con apoyo: el clamp acotaría el peor caso del control y `conf_cos` haría de
red de seguridad del propio clamp.

Sigue sin ser una recomendación de despliegue, y ahora por una razón más concreta que antes: falta
la tanda que ponga un umbral y mida la puerta en línea, sin GT, con su tasa de falsa alarma. Hasta
entonces esto dice que la señal está ahí, no que el sistema sepa usarla.

**Sin corrección a notas anteriores.** Da apoyo medido al §8 de la nota 53, que estaba marcado como
interpretación.

> **Puntero (nota 55):** con un corte global elegido fuera de la secuencia, la señal
> sólo se explota en la mitad de las secuencias. Ver
> [`55-el-umbral-transfiere-el-rendimiento-no.md`](55-el-umbral-transfiere-el-rendimiento-no.md).
