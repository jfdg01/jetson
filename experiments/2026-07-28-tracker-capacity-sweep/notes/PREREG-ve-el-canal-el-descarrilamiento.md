# Pre-registro: ¿ve el canal el descarrilamiento que causa el clamp?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T10:25Z (Madrid), antes de escribir `analysis/clamp_derail.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de los JSON de la nota 51.

## 1. Por qué existe

El §8 de la nota 53 termina con una recomendación **que no está medida**: "si el clamp entra, entra
con una salvaguarda que detecte el descarrilamiento, y los canales para detectarlo ya están medidos
y siguen funcionando con el clamp puesto". Eso es interpretación apoyada en un solo descriptivo
(`person19_3`, nivel de `conf_cos` de 0.520 a 0.058). Antes de que alguien lo lea como resultado hay
que preguntarlo directamente: **en los fotogramas concretos donde el brazo con clamp ha perdido el
objetivo y el libre lo tiene, ¿el canal lo dice?**

Es la pregunta que hace falta para la Parte VI, porque una defensa que falla en silencio es peor que
no tener defensa: en lazo cerrado la caja alimenta la ley de control.

## 2. Qué se mide

`analysis/clamp_derail.py` sobre `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias.

**Etiqueta de descarrilamiento, por fotograma**, sólo en fotogramas con GT presente:

- **descarrilado** = `IoU(asym_clamp, GT) < 0.1` **y** `IoU(asym_b, GT) >= 0.5`.
- **sano** = `IoU(asym_clamp, GT) >= 0.5`.
- El resto (zona intermedia) **se descarta**, declarado aquí y no después de ver números.

La condición sobre `asym_b` es lo que hace la etiqueta específica del clamp: no marca "fotograma
difícil", marca "fotograma que el brazo libre resuelve y el acotado no".

**Medida:** `auc_pres` del canal del brazo `asym_clamp` separando sano de descarrilado, por
secuencia, mismo mínimo de 5+5 del arco. Sin bandas y sin ajuste, por la misma razón que en las
notas 52 y 53.

```
.venv-ft/bin/python analysis/clamp_derail.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: D1 y D2.** Contraste de una muestra (Wilcoxon contra 0.5), n = secuencias con
5+5.

| id | canal | umbral del veredicto |
| --- | --- | --- |
| **D1** | `conf_cos` del brazo con clamp | mediana **>= 0.70** con q < 0.05 -> **"el coseno ve el descarrilamiento"**; entre 0.55 y 0.70 -> **"lo ve a medias"**; `<= 0.55` -> **"el coseno no ve el descarrilamiento"** |
| **D2** | `conf` del brazo con clamp | mismos umbrales y mismas etiquetas |

Descriptivo y sin p:

- Cuántos fotogramas caen en cada etiqueta, en total y por secuencia, y cuántas secuencias quedan
  fuera por no llegar al 5+5.
- El nivel mediano de los dos canales en fotogramas sanos y en descarrilados.
- Lo mismo con la etiqueta simétrica (el libre falla y el acotado acierta), para no contar sólo el
  daño del clamp.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: D1 sale >= 0.70 y por encima de D2.** Razón: el descarrilamiento es la
  caja mirando otra cosa, y `conf_cos` compara contra la plantilla del fotograma 0, así que debería
  desplomarse; `conf` es el pico del mapa de respuesta y un pico alto sobre el objeto equivocado es
  perfectamente posible.
- **n va a ser pequeño, probablemente entre 3 y 10 secuencias.** Sólo tres secuencias se hunden en
  la nota 51. Si n < 25 la celda es **descriptiva** y se dirá en la nota, sin excepción.
- Nivel de `conf_cos` en descarrilados: **por debajo de 0.15**.

## 5. Autocomprobante

`analysis/clamp_derail.py --self-check` debe reproducir antes de imprimir nada nuevo:

- `iou` de dos cajas idénticas = 1.0, de dos disjuntas = 0.0, y de un solapamiento a mano el valor
  exacto.
- La etiqueta sobre un caso a mano da el reparto esperado, con la zona intermedia descartada.
- `mean_iou` mediano de `asym_b` = **0.645**, el ancla de la nota 51.

## 6. Verificación visual

**No aplica y se dirá en la nota:** son IoU y canales sobre cajas ya medidas, y el único fotograma
del arco (`person19_3` f1047) ya está abierto e interpretado en el §5 de la nota 51.

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van trece en el barrido.
2. **Nada se ajusta.** Los umbrales 0.1 y 0.5 quedan fijados aquí y no se barren.
3. Ninguna secuencia se retira después de ver su número, salvo por el mínimo 5+5 ya declarado.
4. Si n cae por debajo de 25, **toda** la tabla es descriptiva y se dice en la cabecera de la nota.
5. Los ledgers del proyecto y `proof/` no se tocan.
6. Si no cierra antes de las 11:00 de Madrid, se documenta el estado real y no se rellena ninguna
   tabla con números a medias.

## 8. Resultados

| id | canal | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- |
| D1 | `conf_cos` | 12 | **0.963** | 2.0e-03 | el coseno ve el descarrilamiento |
| D2 | `conf` | 12 | **0.821** | 2.0e-03 | el pico ve el descarrilamiento |

**n = 12 < 25, así que toda la tabla es descriptiva** por la regla 4. La predicción arriesgada del
§4 (D1 >= 0.70 y por encima de D2, nivel del coseno en descarrilados < 0.15) salió entera: 0.963,
0.821 y 0.104. Lectura completa en
[`54-el-canal-si-ve-el-descarrilamiento-que-causa-el-clamp.md`](54-el-canal-si-ve-el-descarrilamiento-que-causa-el-clamp.md).
