# Pre-registro: ¿arregla la normalización por nivel reciente lo que el corte global no explota?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T10:32Z (Madrid), antes de escribir `analysis/clamp_rel.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de los JSON de la nota 51.

## 1. Por qué existe

La nota 55 mide que el corte global de `conf_cos` **transfiere como número** (0.300 a 0.318 en doce
ajustes) y **no como rendimiento**: seis de doce secuencias quedan mal servidas, y las que quedan mal
son aquellas donde el coseno vive en otra escala (`bird1_3` con 0.898 de falsa alarma, `uav1_1` con
0.034 de recuperación). Su §8 nombra el arreglo obvio sin medirlo: **normalizar el canal por su
propio nivel reciente**, la misma idea que `deform` aplica al área desde la nota 31.

## 2. Qué se mide

`analysis/clamp_rel.py`, misma etiqueta congelada de la nota 54 y mismo esquema de umbral dejando
fuera la secuencia de la nota 55. Lo único que cambia es el canal:

- **`rel`** = `conf_cos / mediana de los 30 valores anteriores`, con las mismas 30 filas de ventana
  que usa `g_sig` desde la nota 31. Sin fotogramas previos suficientes -> NaN, y el fotograma no
  entra.

Se comparan **los mismos tres números** que la nota 55, con el mismo código de umbral: recuperación y
falsa alarma fuera de muestra, y la dispersión del umbral.

```
.venv-ft/bin/python analysis/clamp_rel.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: N1 y N2.** Pareado por secuencia contra los números de `conf_cos` crudo de la
nota 55, Wilcoxon, n = 12.

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **N1** | recuperación de `rel` − la de `conf_cos` | mediana **>= +0.10** con q < 0.05 -> **"normalizar compra recuperación"**; **<= −0.10** con q < 0.05 -> **"normalizar cuesta recuperación"**; `abs` < 0.05 -> **"no cambia"**; en medio -> "intermedio" |
| **N2** | falsa alarma de `rel` − la de `conf_cos` | mediana **<= −0.10** con q < 0.05 -> **"normalizar reduce la falsa alarma"**; **>= +0.10** con q < 0.05 -> **"la empeora"**; `abs` < 0.05 -> **"no cambia"**; en medio -> "intermedio" |

Descriptivo y sin p: dispersión del umbral de `rel`, número de secuencias mal servidas
(recuperación < 0.5 o falsa alarma > 0.3) en los dos canales, y las dos secuencias que la nota 55
señala como extremos (`bird1_3`, `uav1_1`).

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: N2 sale negativo (menos falsa alarma) y N1 sale nulo o ligeramente
  negativo**, y el número de secuencias mal servidas baja de 6 a **3 o menos**. Razón: la
  normalización quita justo la parte de la escala que depende del objetivo, que es lo que la nota 55
  identifica como causa; a cambio, un descarrilamiento **lento** deja de verse porque la mediana
  reciente lo sigue.
- Umbral de `rel` agrupado cerca de **0.5 a 0.8** (un descarrilamiento parte el coseno respecto a su
  propio nivel).
- **n = 12 < 25: toda la tabla es descriptiva** y se dirá en la cabecera de la nota.

## 5. Autocomprobante

- `rel` = 1.0 sobre una serie constante y 0.5 al partir el valor a la mitad tras 30 fotogramas.
- El reparto de etiquetas coincide con el de la nota 55 salvo por los fotogramas sin ventana previa,
  que se cuentan aparte y se dicen.
- Los números de `conf_cos` crudo que sirven de control **coinciden exactamente** con la tabla de la
  nota 55 (mediana 0.981 y 0.050).

## 6. Verificación visual

**No aplica y se dirá en la nota:** no hay píxeles nuevos.

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van catorce en el
   barrido (el decimocuarto está anotado en el §7 del pre-registro de la nota 55).
2. La etiqueta y el esquema de umbral no se tocan: son los de las notas 54 y 55.
3. La ventana de 30 no se barre.
4. n < 25 -> toda la tabla es descriptiva y se dice en la cabecera.
5. Los ledgers del proyecto y `proof/` no se tocan.
6. Si no cierra antes de las 11:00 de Madrid, se documenta el estado real y no se rellena ninguna
   tabla con números a medias.

## 8. Resultados

| id | contraste | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- |
| N1 | recuperación `rel` − `conf_cos` | 10 | **−0.350** | 1.1e-01 | intermedio |
| N2 | falsa alarma `rel` − `conf_cos` | 10 | **+0.021** | 8.5e-01 | no cambia |

n baja de 12 a 10 porque la ventana de 30 deja a `car12` y `car14` sin el mínimo 5+5. Las cuatro
predicciones del §4 fallaron. **n < 25: descriptiva entera.** Lectura completa en
[`56-normalizar-el-coseno-aplana-los-extremos-y-cuesta-la-mitad-de-la-recuperacion.md`](56-normalizar-el-coseno-aplana-los-extremos-y-cuesta-la-mitad-de-la-recuperacion.md).
