# Normalizar el coseno aplana los extremos y cuesta la mitad de la recuperación

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T10:32Z -> 2026-08-05T10:34Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de los JSON de la nota 51.
**Datos:** `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias pareadas de UAV123.
**Código:** `analysis/clamp_rel.py`, pre-registro en
[`PREREG-el-coseno-normalizado-por-su-nivel-reciente.md`](PREREG-el-coseno-normalizado-por-su-nivel-reciente.md)
(sellado 10:32Z).

**Toda la tabla de esta nota es DESCRIPTIVA: n = 10 secuencias**, por debajo del mínimo de 25.

## 1. Por qué existe esta tanda

La nota 55 dejó el diagnóstico y el arreglo propuesto sin medir: el corte global de `conf_cos` falla
en las secuencias donde el coseno vive en otra escala, y el arreglo obvio es **normalizarlo por su
propio nivel reciente**, como `deform` hace con el área desde la nota 31. Proponer un arreglo y no
medirlo es exactamente lo que este barrido lleva 55 notas evitando.

## 2. Qué se midió y con qué comando

Canal nuevo: **`rel` = `conf_cos` / mediana de los 30 valores anteriores**, NaN hasta que la ventana
se llena. Todo lo demás es de las notas 54 y 55 y no se tocó: la etiqueta de descarrilamiento
(`IoU(clamp) < 0.1` con `IoU(base) >= 0.5`), el umbral elegido dejando fuera la secuencia, y las dos
métricas fuera de muestra.

```
.venv-ft/bin/python analysis/clamp_rel.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

El autocomprobante pasa: `rel` da 1.0 sobre serie constante y 0.5 al partir el valor a la mitad, y el
control de `conf_cos` crudo **reproduce la nota 55 exactamente** (recuperación 0.981, falsa alarma
0.050).

La ventana cobra peaje: **2 595 fotogramas etiquetados** se quedan sin los 30 previos y salen, y dos
secuencias (`car12`, `car14`) bajan del mínimo 5+5, así que el contraste va sobre **10** secuencias
y las columnas de la tabla se recalculan sobre esas 10 (por eso el crudo aquí es 0.778/0.052 y en la
nota 55, con 12, era 0.981/0.050).

## 3. La tabla

Familia Holm de 2, pareada contra `conf_cos` crudo, n = 10:

| id | contraste | n | mediana | media | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **N1** | recuperación `rel` − crudo | 10 | **−0.350** | −0.252 | 5.5e-02 | 1.1e-01 | **intermedio** |
| **N2** | falsa alarma `rel` − crudo | 10 | **+0.021** | −0.085 | 8.5e-01 | 8.5e-01 | **no cambia** |

Resumen por canal, sobre las mismas 10 secuencias:

| canal | umbral | recuperación mediana / media | falsa alarma mediana / media | mal servidas |
| --- | --- | --- | --- | --- |
| `conf_cos` crudo | 0.300 a 0.318 | 0.778 / 0.651 | 0.052 / **0.241** | 6/10 |
| `rel` | 0.813 a 0.872 | **0.326** / 0.399 | 0.146 / **0.156** | 7/10 |

Por secuencia:

| secuencia | recuperación crudo | recuperación `rel` | falsa alarma crudo | falsa alarma `rel` |
| --- | --- | --- | --- | --- |
| `bird1_3` | 1.000 | 0.264 | **0.898** | **0.309** |
| `group3_2` | 0.978 | 0.339 | 0.432 | 0.337 |
| `person10` | 0.312 | 0.312 | 0.002 | 0.036 |
| `person16` | 1.000 | 0.600 | **0.777** | **0.248** |
| `person19_1` | 1.000 | 0.667 | 0.035 | 0.042 |
| `person19_3` | 0.985 | 0.490 | 0.037 | 0.086 |
| `person7_1` | **0.051** | **0.292** | 0.001 | 0.022 |
| `uav1_1` | **0.034** | **0.207** | 0.068 | 0.188 |
| `uav1_3` | 0.577 | 0.211 | 0.142 | 0.162 |
| `uav6` | 0.576 | 0.606 | 0.020 | 0.129 |

## 4. El mecanismo: aplana la varianza, no mejora el centro

La normalización hace **exactamente** lo que el diagnóstico de la nota 55 predecía en dirección, y
resulta no bastar. Los extremos se aplanan por los dos lados: la falsa alarma de `bird1_3` cae de
0.898 a 0.309 y la de `person16` de 0.777 a 0.248 (media de falsa alarma 0.241 a 0.156), y las dos
secuencias hambrientas de recuperación suben (`uav1_1` 0.034 a 0.207, `person7_1` 0.051 a 0.292).
Nada de eso es gratis: **la recuperación se hunde donde funcionaba**, de 1.000 a 0.264 en `bird1_3`,
de 0.985 a 0.490 en `person19_3`, mediana de 0.778 a 0.326.

La razón está en la propia definición y era predecible: la mediana de 30 fotogramas **persigue** al
canal. Un descarrilamiento que dura cientos de fotogramas —y los de `person19_3` duran 921— arrastra
consigo la referencia, así que a los 30 fotogramas de haberse perdido el objetivo el cociente vuelve
a 1 y la puerta se apaga. `rel` detecta **el instante de romperse**, no el estado de estar roto.
Contra una etiqueta que marca todos los fotogramas rotos, eso es media recuperación perdida por
construcción.

El umbral de `rel` transfiere igual de bien que el crudo (0.813 a 0.872, rango 0.059), o sea el
problema de la nota 55 nunca fue el umbral, y esta nota lo confirma desde el otro canal.

## 5. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| **N2 negativo** (menos falsa alarma) | mediana **+0.021**, "no cambia": fallada en mediana, aunque la media baja de 0.241 a 0.156 |
| N1 nulo o ligeramente negativo | **−0.350**: fallada, y en la dirección que sí anticipé en la razón |
| mal servidas de 6 a **3 o menos** | **7 de 10**: fallada |
| umbral de `rel` entre **0.5 y 0.8** | **0.813 a 0.872**: fuera por poco |

Cuatro predicciones y cuatro falladas, después de tres notas seguidas acertando. La causa es
identificable y la dejo escrita: **acerté el mecanismo y fallé su magnitud**. El propio §4 dice "a
cambio, un descarrilamiento lento deja de verse porque la mediana reciente lo sigue" y aun así puse
N1 en "nulo o ligeramente negativo". Ese efecto no era un matiz, era el efecto dominante.

## 6. Cómo no sobreleer esta tabla

1. **n = 10, descriptiva entera**, y dos secuencias menos que la nota 55.
2. **Las columnas de crudo no son las de la nota 55.** Aquí se recalculan sobre 10 secuencias
   (0.778/0.052 contra 0.981/0.050). Comparar la mediana de esta tabla con la de la nota 55 sería el
   error; el contraste pareado es lo que vale.
3. **La etiqueta favorece al crudo por construcción.** Marca todos los fotogramas rotos, y `rel` es
   un detector de transición. Con una etiqueta de *inicio* de descarrilamiento el resultado podría
   invertirse, y esa medida no está hecha.
4. **2 595 fotogramas etiquetados se pierden** por la ventana. No son ruido: son el arranque de cada
   secuencia, donde los descarrilamientos tempranos viven.
5. **La ventana de 30 no se barrió** (regla 3). Una más corta perseguiría más, una más larga menos.
6. Sigue sin haber histéresis, combinación de canales ni nada temporal, que es lo que una puerta real
   usaría.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.**
- Ninguna etiqueta de inicio de descarrilamiento, que es la que corresponde a un detector de
  transición.
- Ningún barrido de la ventana ni combinación `rel` + crudo, que es lo que la tabla sugiere y esta
  nota **no** mide.
- Nada en CARLA ni en lazo cerrado.

## 8. Interpretación, marcada como interpretación

Lectura mía: **normalizar cambia el problema en vez de resolverlo**. Cambia una puerta con varianza
enorme entre secuencias por otra más pareja y peor en el centro, y lo hace porque mide otra cosa —el
instante de romperse en vez del estado de roto. Las dos son señales legítimas y la tabla sugiere que
se complementan (`rel` arregla justo las dos secuencias donde el crudo no recupera nada), pero
combinarlas es otra tanda y decir aquí que funcionaría sería inventarse el resultado.

Para el arco del clamp esto cierra donde estaba: la señal existe (nota 54), el corte transfiere y su
rendimiento no (nota 55), y el arreglo obvio no lo arregla (ésta). La salvaguarda que la nota 53
recomendaba **sigue sin existir como número**, y esa es la conclusión honesta con la que el brazo
llegaría a CARLA.

**Sin corrección a notas anteriores.** Mide lo que el §8 de la nota 55 dejó propuesto, y lo mide en
contra.

> **Puntero (nota 57):** la complementariedad que sugiere el §8 se midió con una
> disyunción y sale en contra. Ver
> [`57-la-puerta-doble-no-suma-solo-dispara-mas.md`](57-la-puerta-doble-no-suma-solo-dispara-mas.md).
