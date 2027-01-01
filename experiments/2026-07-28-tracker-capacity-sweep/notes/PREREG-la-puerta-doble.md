# Pre-registro: ¿se complementan el coseno crudo y el normalizado?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T10:35Z (Madrid), antes de escribir `analysis/clamp_or.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de los JSON de la nota 51.

## 1. Por qué existe

La nota 56 mide que `rel` arregla justo las dos secuencias donde el crudo no recupera nada
(`uav1_1` 0.034 a 0.207, `person7_1` 0.051 a 0.292) y hunde aquellas donde el crudo iba bien. Su §8
dice literalmente que la tabla **sugiere** que se complementan y que decir que funcionaría sin
medirlo sería inventarse el resultado. Esto lo mide. Es la última tanda de la sesión: cierra el arco
del clamp con la única combinación que las notas 54 a 56 dejan sobre la mesa.

## 2. Qué se mide

`analysis/clamp_or.py`. Misma etiqueta congelada (nota 54), mismo esquema de umbral dejando fuera la
secuencia (nota 55), mismos dos canales (nota 56). El canal nuevo es la **disyunción**:

- **`or`**: descarrilado si `conf_cos <= tau_crudo` **o** `rel <= tau_rel`, con los dos umbrales
  elegidos por separado sobre las **otras** secuencias, como en las notas 55 y 56.
- Sólo entran fotogramas con los dos canales finitos, o sea el subconjunto con ventana previa. El
  control crudo se recalcula sobre **ese mismo subconjunto** para que la comparación sea pareada.

```
.venv-ft/bin/python analysis/clamp_or.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: O1 y O2.** Pareado por secuencia contra el crudo en el mismo subconjunto,
Wilcoxon, n = las secuencias con 5+5 en el subconjunto (10 en la nota 56).

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **O1** | recuperación de `or` − la del crudo | mediana **>= +0.10** con q < 0.05 -> **"la puerta doble compra recuperación"**; **<= −0.10** con q < 0.05 -> **"la cuesta"**; `abs` < 0.05 -> **"no cambia"**; en medio -> "intermedio" |
| **O2** | falsa alarma de `or` − la del crudo | mediana **<= −0.05** con q < 0.05 -> **"la reduce"**; **>= +0.10** con q < 0.05 -> **"la empeora"**; `abs` < 0.05 -> **"no cambia"**; en medio -> "intermedio" |

Descriptivo: secuencias mal servidas (recuperación < 0.5 o falsa alarma > 0.3) en los tres canales, y
la tabla por secuencia de los tres.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: O1 sale positivo (>= +0.05) y O2 también sube, entre +0.05 y +0.20**, y el
  número de mal servidas **no baja** de las 6 del crudo. Razón: una disyunción sólo puede añadir
  disparos, así que la recuperación no puede bajar y la falsa alarma no puede bajar. La pregunta real
  es si el reparto entre las dos compensa, y con `rel` disparando de más en `uav1_1` y `uav1_3` no lo
  espero.
- Una disyunción **nunca** empeora la recuperación ni mejora la falsa alarma: si el código dice otra
  cosa, hay un fallo y se anota como tal. Ese es el autocomprobante fuerte de esta tanda.
- **n = 10 < 25: descriptiva entera.**

## 5. Autocomprobante

- Sobre los datos reales, `recuperación(or) >= recuperación(crudo)` y `falsa alarma(or) >= falsa
  alarma(crudo)` en **todas** las secuencias, por construcción de la disyunción.
- El control crudo del subconjunto reproduce los números de la nota 56 cuando el subconjunto coincide.

## 6. Verificación visual

**No aplica y se dirá en la nota:** no hay píxeles nuevos.

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van catorce en el
   barrido.
2. Etiqueta, ventana de 30 y esquema de umbral no se tocan.
3. n < 25 -> toda la tabla es descriptiva y se dice en la cabecera.
4. Los ledgers del proyecto y `proof/` no se tocan.
5. **Son las 10:35 de Madrid y la sesión acaba a las 11:00.** Si no cierra a tiempo, se documenta el
   estado real y no se rellena ninguna tabla con números a medias.

## 8. Resultados

| id | contraste | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- |
| O1 | recuperación `or` − crudo | 10 | **+0.000** | 2.5e-01 | no cambia |
| O2 | falsa alarma `or` − crudo | 10 | **+0.019** | 3.1e-02 | no cambia |

O2 sale consistente (q 0.031) y pequeño, así que la regla congelada lo deja en "no cambia". La
predicción de que las mal servidas no bajarían se cumplió (7 de 10 en los tres canales); las de
magnitud fallaron. **n < 25: descriptiva entera.** Lectura completa en
[`57-la-puerta-doble-no-suma-solo-dispara-mas.md`](57-la-puerta-doble-no-suma-solo-dispara-mas.md).
