# Pre-registro: ¿la banda [0.5x, 2x] sobre el lado de la caja compra algo, o sólo tapa el desastre?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T09:46Z (Madrid), antes de tocar el dispositivo.
**Estado:** CORRIDO. Resultados en el §7.
**Coste estimado de dispositivo:** **~0.26 h** (30 747 fotogramas a ~30.4 ms p50, un solo brazo).

## 1. Por qué existe

El brazo `AsymClampArm` lo escribió el autor el 2026-08-04 (`6dbc735`, rama `fix/asym-box-clamp`) a
partir de una observación **medida en el panel de CARLA, no supuesta**: con OPTIMAL corriendo, la
caja salió de un coche de 45x55 px y creció hasta 265x225 sobre asfalto vacío. A factor 4.0 esa
ventana son ~977 px de origen remuestreados a una entrada de 384, o sea un coche real llegando a ~18
px: estructuralmente irrecuperable, y el espejo del colapso de la nota 10 (`car9`, 647 px a 52 px).
El brazo acota **la caja**, no la ventana, porque la caja es de donde sale la ventana del fotograma
siguiente y es lo que consume la ley de control.

**Nunca se corrió.** Tiene autocomprobante verde en el dispositivo y cero fotogramas de medida. Esta
tanda es la medida.

Y engancha con lo que acaban de decir las notas 47 y 50: el modo de fallo que rompe la banda de
`g_sig` es **la hinchazón** — cuando el objetivo se va, la caja explota y `log(area/mediana)` se
dispara. Si el clamp corta esa cola, tiene que verse en los canales, no sólo en el acierto.

## 2. Qué corre

Un brazo, `asym_clamp` (`AsymClampArm("base", lo=0.5, hi=2.0)`), sobre **las mismas 33 secuencias de
UAV123** del conjunto `asym-lt`, que es donde `asym_b` ya está medido. Pareado por secuencia contra
esa corrida existente: misma red, mismo `search_factor` 4.0, mismo venv, misma máquina; **la única
diferencia es la banda sobre el lado de la caja**.

```
./jetson.py run --id asym-clamp33 --arms asym_clamp --seqs $S
./jetson.py status asym-clamp33
./jetson.py fetch  asym-clamp33
```

con `$S` = las 33 secuencias de `raw/asym-lt/` (ya estaqueadas en el dispositivo, no se re-envían).

Puntuación en el host con `analysis/aggregate.py` (AUC de OPE y `mean_iou` por secuencia), que es el
mismo camino de siempre; el dispositivo no ve más GT que la caja del fotograma 0.

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: C1 y C2.** Pareado por secuencia, Wilcoxon, n = 33.

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **C1** | `auc(asym_clamp)` − `auc(asym_b)` | mediana **>= +0.02** con q < 0.05 -> **"el clamp compra AUC"**; mediana **<= −0.02** con q < 0.05 -> **"el clamp cuesta AUC"**; `abs(mediana) < 0.01` -> **"el clamp no cambia el AUC"**; en medio -> "intermedio" |
| **C2** | `mean_iou(asym_clamp)` − `mean_iou(asym_b)` | mismos umbrales y mismas etiquetas, con `mean_iou` en lugar de AUC |

Descriptivo y sin p:

- **Cuántos fotogramas toca el clamp** (lado fuera de `[0.5x, 2x]`), por secuencia y en total. Si
  toca casi ninguno, los dos contrastes son nulos por construcción y hay que decirlo así.
- El mismo conteo separado por dirección, **arriba** (hinchazón) y **abajo** (colapso). El caso de
  CARLA es hinchazón; la nota 10 midió colapso en SAM2.
- La cola de `g_sig` = `log(area/mediana de 30)` en los fotogramas **ausentes**, en los dos brazos:
  percentil 95 y máximo. Es el número que rompió la banda de RG en la nota 47 (`tau_hi` +4.615).
- `lost` y `ms` p50 de los dos brazos, para confirmar que el coste no cambia.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: C1 y C2 salen "intermedio" o nulos, con mediana entre −0.01 y +0.03**, y
  el clamp toca **menos del 5%** de los fotogramas. Razón: UAV123 son clips cortos de seguimiento
  aéreo donde el objetivo casi no cambia de escala y el desastre de 5.3x que motivó el brazo se vio
  en CARLA, no aquí. Éste es el conjunto **equivocado** para lucir el clamp, y se corre igual porque
  es donde existe el control pareado.
- **Donde sí espero efecto es en la cola:** percentil 95 de `g_sig` en ausentes bajando de forma
  clara en `asym_clamp` (la banda acota `area` a 4x, o sea `log` a 1.386, así que **por construcción
  la cola no puede pasar de ~1.39** salvo por el propio movimiento de la mediana).
- Coste: **~0.26 h** de dispositivo, `ms` p50 dentro del 5% de los 30.4 ms de `asym_b` (el clamp es
  aritmética, no red).
- Si C1 sale negativo y grande, el brazo es peor de lo que arregla y hay que decirlo: sería el
  primer resultado del barrido que **desaconseja** una defensa que parecía gratis.

## 5. Verificación visual

**Obligatoria y sí aplica**, porque esto sí toca píxeles y cajas. Al cerrar la tanda:

- Se elige la secuencia donde el clamp **más veces toca**, y se rinde un fotograma con las dos cajas
  (`asym_b` y `asym_clamp`) superpuestas sobre el fotograma real, con `analysis/render_overlay.py`.
- El agente **abre esa imagen con la herramienta Read** y describe lo que ve antes de dar veredicto.
- Si no hay fotograma que abrir, la parte visual se declara **no verificada** y se dice en la nota.

## 6. Reglas de veredicto

1. Las definiciones del §2 y §3 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van trece en el barrido.
2. **No se toca `asym_b`.** Es el control de una pre-registración sellada; el clamp es un brazo
   aparte, que es exactamente por lo que el autor lo escribió así.
3. `lo`/`hi` están fijados en 0.5 y 2.0 y **no se barren** en esta tanda.
4. Ninguna secuencia se retira después de ver su número. Si una corrida se cae, se marca INVÁLIDA, se
   dice cuál, y el contraste va sobre las que queden con su n real.
5. Si n cae por debajo de 25, la celda es **descriptiva** y se dice.
6. Los ledgers del proyecto y `proof/` no se tocan.
7. Si la tanda no cierra antes de las 11:00 de Madrid, se documenta el estado real —qué corrió, qué
   no— y no se rellena ninguna tabla con números a medias.

## 7. Resultados (TBD)

| id | contraste | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- |
| C1 | `auc(asym_clamp)` − `auc(asym_b)` | 33 | **−0.001** | 2.1e-01 | el clamp no cambia el AUC |
| C2 | `mean_iou(asym_clamp)` − `mean_iou(asym_b)` | 33 | **−0.000** | 2.1e-01 | el clamp no cambia el IoU |

Los dos nulos, con la media en −0.040 y −0.045 (tres secuencias por debajo de −0.28 de AUC). El clamp
muerde entre el 14 y el 17% de los fotogramas contestados, no el "menos del 5%" estimado, y corta la
cola de `g_sig` en ausentes como se predijo (máximo global +7.522 a +2.796). Verificación visual
hecha sobre `person19_3` f1047. Lectura completa en
[`51-el-clamp-de-la-caja-no-mueve-la-mediana-y-hunde-la-cola.md`](51-el-clamp-de-la-caja-no-mueve-la-mediana-y-hunde-la-cola.md).
