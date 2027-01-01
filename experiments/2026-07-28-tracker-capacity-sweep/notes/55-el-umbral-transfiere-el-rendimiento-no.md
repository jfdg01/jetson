# El umbral transfiere; el rendimiento, no

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T10:30Z -> 2026-08-05T10:31Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de los JSON de la nota 51.
**Datos:** `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias pareadas de UAV123.
**Código:** `analysis/clamp_gate.py`, pre-registro en
[`PREREG-el-umbral-del-coseno-fuera-de-su-secuencia.md`](PREREG-el-umbral-del-coseno-fuera-de-su-secuencia.md)
(sellado 10:30Z).

**Toda la tabla de esta nota es DESCRIPTIVA: n = 12 secuencias**, por debajo del mínimo de 25.

## 1. Por qué existe esta tanda

La nota 54 mide 0.963 de AUC de `conf_cos` contra el descarrilamiento del clamp, y su §6 avisa de lo
que eso no es: `auc_pres` es orden, no dice dónde cortar. Una salvaguarda de verdad necesita **un
número**, y necesita que el número valga en una secuencia que no se usó para elegirlo — que es el
error que las notas 44 a 49 encontraron una y otra vez en las bandas del barrido.

## 2. Qué se midió y con qué comando

Misma etiqueta congelada de la nota 54 (descarrilado = `IoU(clamp) < 0.1` y `IoU(base) >= 0.5`; sano
= `IoU(clamp) >= 0.5`). **El umbral se elige dejando fuera la secuencia**: maximiza la exactitud
balanceada sobre las *otras* secuencias etiquetadas y se evalúa sólo sobre la que se dejó fuera.
Ninguna secuencia ve su propio umbral. Regla del corte: `conf_cos <= umbral` significa descarrilado.

```
.venv-ft/bin/python analysis/clamp_gate.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

El autocomprobante pasa: con separación perfecta a mano, el umbral dejado fuera da recuperación 1.0 y
falsa alarma 0.0, y la etiqueta reparte 19 712 sanos y 2 123 descarrilados (la nota 54 cuenta 19 745
sanos; la diferencia son 33 fotogramas sin canal, que aquí se caen).

Un detalle del código que importa: los umbrales candidatos son **puntos medios** entre valores
observados, no los valores mismos. Un corte que cae exactamente sobre una muestra de entrenamiento
puede quedar por debajo de todos los valores descarrilados de la secuencia dejada fuera; el
autocomprobante falló así en la primera versión y por eso el candidato es el punto medio.

## 3. La tabla

Familia Holm de 2, una muestra, n = 12:

| id | medida | n | mediana | media | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **U1** | recuperación fuera de muestra | 12 | **0.981** | 0.710 | 4.2e-01 | 8.4e-01 | **lo coge a medias** |
| **U2** | falsa alarma fuera de muestra | 12 | **0.050** | 0.206 | 8.5e-01 | 8.5e-01 | **molesta a medias** |

Los dos veredictos caen en la etiqueta intermedia por **falta de significación**, no por la mediana:
las medianas (0.981 y 0.050) están del lado bueno de los umbrales pre-registrados (0.80 y 0.10), pero
la regla congelada pedía q < 0.05 y el Wilcoxon no lo da.

Umbral elegido: **mínimo 0.300, mediana 0.307, máximo 0.318**.

| secuencia | umbral | recuperación | falsa alarma | sanos | descarrilados |
| --- | --- | --- | --- | --- | --- |
| `uav1_1` | 0.310 | 0.034 | 0.068 | 839 | 29 |
| `person7_1` | 0.300 | 0.051 | 0.001 | 982 | 195 |
| `person10` | 0.307 | 0.312 | 0.002 | 838 | 16 |
| `uav6` | 0.307 | 0.576 | 0.020 | 50 | 33 |
| `uav1_3` | 0.307 | 0.577 | 0.142 | 253 | 71 |
| `group3_2` | 0.306 | 0.978 | **0.432** | 220 | 498 |
| `person19_3` | 0.318 | 0.985 | 0.037 | 299 | 921 |
| `bird1_3` | 0.307 | 1.000 | **0.898** | 127 | 87 |
| `car12` | 0.307 | 1.000 | 0.000 | 12 | 36 |
| `car14` | 0.308 | 1.000 | 0.063 | 918 | 17 |
| `person16` | 0.310 | 1.000 | **0.777** | 382 | 150 |
| `person19_1` | 0.307 | 1.000 | 0.035 | 1085 | 17 |

Seis de doce secuencias tienen recuperación < 0.5 o falsa alarma > 0.3.

## 4. El mecanismo: el número es estable, el mundo no

Lo más llamativo de la tabla es lo **poco** que se mueve el umbral: 0.300 a 0.318 en doce ajustes
independientes, un rango de 0.018. Quitar una secuencia entera —incluida `person19_3`, que aporta 921
de los 2 123 descarrilados— no mueve el corte. Eso es lo contrario de lo que las notas 44 a 49
midieron con las bandas de geometría, donde el umbral se iba con el conjunto.

Y aun así el rendimiento se parte en dos. Cinco secuencias con recuperación >= 0.98 y falsa alarma
por debajo de 0.07, tres con falsa alarma por encima de 0.4, tres con recuperación por debajo de
0.32. **La mediana y la media dicen cosas distintas otra vez** (0.981 contra 0.710, 0.050 contra
0.206), y la lectura honesta es la de siempre en este barrido: el efecto no se reparte.

La razón que veo en la tabla, marcada como interpretación: `conf_cos` es el parecido con la plantilla
del fotograma 0, así que su escala **depende de lo que sea el objetivo**. `bird1_3` y `person16` son
objetivos que cambian de aspecto sin perderse, así que el coseno vive bajo en fotogramas sanos y el
corte global los marca a todos. `uav1_1` y `person7_1` son lo contrario: el descarrilamiento
mantiene el coseno alto porque el fondo se parece a la plantilla. Un corte global no puede arreglar
eso; haría falta normalizar por secuencia, y eso es exactamente lo que un sistema en línea no puede
hacer sin ver la secuencia entera.

## 5. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| U1 **>= 0.80** | mediana **0.981**, pero q 8.4e-01: la mediana acierta, el veredicto no |
| U2 **<= 0.10** | mediana **0.050**, mismo caso |
| umbrales elegidos **entre 0.15 y 0.35** | **0.300 a 0.318**: acertada, y mucho más agrupados de lo que esperaba |
| riesgo: si los umbrales se dispersan, la puerta no es desplegable | **la dispersión no fue el problema**; el problema fue la varianza del rendimiento con el umbral fijo |

La predicción del riesgo la escribí apuntando al sitio equivocado. Di por hecho que el peligro estaba
en el umbral y estaba en la secuencia: el corte transfiere perfectamente y lo que no transfiere es
para qué sirve.

## 6. Cómo no sobreleer esta tabla

1. **n = 12, descriptiva entera.** Doce muestras y un Wilcoxon contra una constante no apoderan nada.
2. **Los veredictos "a medias" son de la regla, no de los datos.** Las dos medianas caen del lado
   bueno; lo que falta es significación. Decir "la puerta funciona" apoyándose en 0.981 sería saltarse
   la regla congelada, y decir "no funciona" sería peor.
3. **Dejar fuera una secuencia no es dejar fuera un conjunto.** Las once que entrenan comparten
   dataset, cámara y tipo de escena. Esto acota el sobreajuste a la secuencia, no a UAV123.
4. **La etiqueta sigue usando GT** (heredado de la nota 54). En línea no hay GT: esto mide si el
   corte transfiere, no un sistema desplegado.
5. **Las secuencias con pocos descarrilados dominan las medianas buenas.** `car14` y `person19_1`
   tienen 17 cada una; `person7_1`, con 195, recupera el 5%.
6. **Sólo `conf_cos` y sólo un corte.** Ni histéresis, ni ventana temporal, ni combinación con la
   geometría, que es lo que un detector real usaría.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.**
- Ninguna normalización por secuencia del coseno, que es lo que el §4 señala como el arreglo obvio.
- Nada temporal: un descarrilamiento dura muchos fotogramas y una puerta real integraría.
- Qué hacer al disparar la puerta.
- Nada en CARLA ni en lazo cerrado.

## 8. Interpretación, marcada como interpretación

Lectura mía, y corrige el tono del §8 de la nota 54: **la señal existe (0.963 de AUC) y el corte es
estable (0.300 a 0.318), pero eso no basta para una salvaguarda**. Con el corte global puesto, la
mitad de las secuencias quedan mal servidas, y las que quedan mal no son las difíciles sino aquellas
donde el coseno vive en otra escala. La nota 54 decía "el clamp es vigilable"; con esta tanda diría
**"el clamp es vigilable por secuencia, y todavía no sé vigilarlo con un número"**.

Lo que sí deja esta nota es la forma del siguiente paso, si alguien lo da: normalizar `conf_cos` por
su propio nivel reciente —la misma idea que `deform` aplica al área desde la nota 31— en vez de
buscar un corte absoluto. Esa medida no está hecha.

**Corrección de tono, no de número, al §8 de la nota 54:** donde decía que los canales "harían de red
de seguridad del propio clamp", hay que leer que la señal está y el corte global no la explota en la
mitad de las secuencias.

> **Puntero (nota 56):** el arreglo que propone el §8 —normalizar el coseno por su
> nivel reciente— se midió y sale en contra. Ver
> [`56-normalizar-el-coseno-aplana-los-extremos-y-cuesta-la-mitad-de-la-recuperacion.md`](56-normalizar-el-coseno-aplana-los-extremos-y-cuesta-la-mitad-de-la-recuperacion.md).
