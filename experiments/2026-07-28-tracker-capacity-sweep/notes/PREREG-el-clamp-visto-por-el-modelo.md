# Pre-registro: el clamp cambia la ventana, ¿lo nota el modelo?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T10:23Z (Madrid), antes de escribir `analysis/clamp_model.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de los JSON de la nota 51, ya commiteados.

## 1. Por qué existe

Las notas 51 y 52 miraron el clamp por sus salidas: la caja (nulo en mediana, tres secuencias
hundidas) y la geometría como canal (nulo). Ninguna miró **lo que el modelo ve**. Y el clamp actúa
justo ahí: la caja acotada se escribe en `self.t.state`, o sea la **ventana del fotograma siguiente**
sale de una caja distinta en el 14-17% de los fotogramas.

Si `conf` y `conf_cos` no se mueven, el clamp es inerte en la vista del modelo y todo su efecto es
aritmética posterior. Si se mueven hacia arriba, la ventana acotada está encuadrando mejor y eso
sería la primera evidencia a favor del brazo en todo el barrido. Es la pregunta que el §7 de la
nota 52 dejó escrita como no medida.

## 2. Qué se mide

`analysis/clamp_model.py` sobre `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias
pareadas. Dos canales que el dispositivo ya escribe en cada fila, sin recomputar nada:

- **`conf`**: el pico del mapa de respuesta.
- **`conf_cos`**: NCC contra la plantilla del fotograma 0.

Dos medidas por canal y secuencia, y las dos van sin ajuste ni bandas (misma razón que la nota 52:
`asym_clamp` sólo existe en UAV123):

- **`auc_pres`**, área bajo la ROC contra la verdad de presencia — ¿informa igual?
- **nivel mediano en fotogramas PRESENTES** — ¿el modelo ve mejor o peor cuando el objetivo está?

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: H1 y H2.** Pareado por secuencia, Wilcoxon, n = 33.

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **H1** | `auc_pres(conf_cos)` de `asym_clamp` − el de `asym_b` | mediana **>= +0.03** con q < 0.05 -> **"el clamp mejora el coseno como canal"**; mediana **<= −0.03** con q < 0.05 -> **"el clamp empeora el coseno como canal"**; `abs(mediana) < 0.015` -> **"el clamp no cambia el coseno como canal"**; en medio -> "intermedio" |
| **H2** | `auc_pres(conf)` de `asym_clamp` − el de `asym_b` | mismos umbrales y mismas etiquetas, con "el pico" en lugar de "el coseno" |

Descriptivo y sin p:

- Nivel mediano de `conf` y `conf_cos` en fotogramas presentes, por brazo, y la diferencia pareada.
- Las tres secuencias hundidas en caja (`person19_3`, `group3_2`, `uav2`): ¿el modelo las ve peor?
- Secuencias sin `auc_pres` por el mínimo 5+5.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: H1 y H2 salen nulos en mediana (`abs` < 0.015) y el nivel mediano de
  `conf` en presentes NO sube: diferencia pareada entre −0.02 y +0.01.** Razón: el clamp muerde
  mucho en cuenta pero poco en magnitud —recorta el lado a 2x, no lo reencuadra— y las notas 51 y 52
  ya midieron nulo todo lo que sale detrás.
- Si el nivel de `conf` en presentes **sube** de forma clara, hay que decir que el brazo mejora el
  encuadre aunque no se cobre en IoU, y eso cambia la recomendación para la Parte VI.
- Nivel absoluto de `conf` mediano en presentes: **0.5 a 0.8** en los dos brazos.

## 5. Autocomprobante

`analysis/clamp_model.py --self-check` debe reproducir antes de imprimir nada nuevo:

- `auc_pres` de un canal perfectamente separador = 1.0 y de uno constante = 0.5.
- El mismo brazo contra sí mismo da diferencia exactamente 0.
- Las 33 secuencias tienen `conf` y `conf_cos` en la inmensa mayoría de sus filas contestadas (se
  imprime la cuenta de filas sin canal, y si alguna secuencia no tiene ninguno, se dice y se cae).

## 6. Verificación visual

**No aplica y se dirá en la nota:** canales ya escritos por el dispositivo, sin píxeles nuevos.

## 7. Reglas de veredicto

1. Prosa contra código discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**.
   Van trece en el barrido.
2. **Nada se ajusta**: no hay bandas en esta tanda, por diseño.
3. Ninguna secuencia se retira después de ver su número, salvo por el mínimo 5+5.
4. Si n cae por debajo de 25, la celda es **descriptiva** y se dice.
5. Los ledgers del proyecto y `proof/` no se tocan.
6. Si no cierra antes de las 11:00 de Madrid, se documenta el estado real y no se rellena ninguna
   tabla con números a medias.

## 8. Resultados

| id | contraste | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- |
| H1 | `auc_pres(conf_cos)` clamp − base | 33 | **−0.001** | 6.2e-01 | el clamp no cambia el coseno como canal |
| H2 | `auc_pres(conf)` clamp − base | 33 | **+0.000** | 6.2e-01 | el clamp no cambia el pico como canal |

Los dos nulos, y el nivel en presentes cambia +0.0000 de mediana en los dos canales. La predicción
arriesgada del §4 salió entera. Lectura completa en
[`53-el-modelo-no-nota-el-clamp-salvo-donde-lo-pierde-todo.md`](53-el-modelo-no-nota-el-clamp-salvo-donde-lo-pierde-todo.md).
