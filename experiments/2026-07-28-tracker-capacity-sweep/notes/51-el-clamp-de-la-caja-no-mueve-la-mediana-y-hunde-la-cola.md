# El clamp de la caja no mueve la mediana, y hunde la cola por los dos lados

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T09:47Z -> 2026-08-05T10:21Z (Madrid).
**Coste:** 33 corridas, **0.31 h de dispositivo** — `sum(init_ms + frames * ms_p50)` sobre los JSON.
**Datos:** `raw/asym-clamp33/` (nuevo), pareado contra `raw/asym-lt/` (`asym_b`, ya commiteado).
**Código:** `analysis/clamp_eval.py`, brazo `AsymClampArm` en `device/trackers.py` (`745d399`,
cherry-pick de `6dbc735` del autor), pre-registro en
[`PREREG-el-clamp-de-la-caja.md`](PREREG-el-clamp-de-la-caja.md) (sellado 09:46Z).

## 1. Por qué existe esta tanda

El brazo lo escribió el autor a partir de algo **medido en el panel de CARLA**: con OPTIMAL
corriendo, la caja salió de un coche de 45x55 px y creció hasta 265x225 sobre asfalto vacío. A factor
4.0 eso es una ventana de ~977 px del origen remuestreada a una entrada de 384, o sea el coche real
llegando a ~18 px de entrada: irrecuperable, y el espejo del colapso de la nota 10 (`car9`, 647 px a
52 px). El brazo acota **la caja**, no la ventana, porque la caja es de donde sale la ventana
siguiente y es lo que consume la ley de control.

**Nunca se había corrido.** Tenía autocomprobante verde y cero fotogramas de medida. Ésta es la
medida, y es además la primera tanda de dispositivo del barrido desde la nota 17: las notas 18 y 32 a
50 son todas reanálisis.

## 2. Qué se midió y con qué comando

Un brazo, `asym_clamp` (`AsymClampArm("base", lo=0.5, hi=2.0)`), sobre **las mismas 33 secuencias de
UAV123** donde `asym_b` ya está medido. Misma red, mismo `search_factor` 4.0, mismo venv, misma
máquina; la única diferencia es la banda sobre el lado de la caja. `asym_b` no se tocó (regla 2).

```
./jetson.py run    --id asym-clamp33 --arms asym_clamp --seqs $S
./jetson.py status asym-clamp33
./jetson.py fetch  asym-clamp33
.venv-ft/bin/python analysis/clamp_eval.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check \
    --frame raw/asym-clamp33/clamp-person19_3-f1047.png
```

El autocomprobante pasa: la huella del clamp cuenta 1 arriba y 1 abajo sobre un caso a mano, `g_sig`
da 0 con área constante y `log(2)` al doblarla, y `mean_iou` mediano de `asym_b` sale 0.645 sobre las
33 pareadas.

## 3. La tabla

| métrica | `asym_b` | `asym_clamp` | mediana de la diferencia |
| --- | --- | --- | --- |
| AUC (OPE) | 0.591 | 0.569 | **−0.001** |
| `mean_iou` | 0.645 | 0.623 | **−0.000** |
| `iou@0.5` | 0.808 | 0.735 | −0.001 |
| `lost` | 0 | 0 | 0 |
| `ms` p50 | 30.415 | 30.468 | **+0.035** |

Familia Holm de 2, pareada por secuencia, n = 33:

| id | contraste | n | gana | mediana | media | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **C1** | `auc(asym_clamp)` − `auc(asym_b)` | 33 | 13/33 | **−0.001** | −0.040 | 1.1e-01 | 2.1e-01 | **el clamp no cambia el AUC** |
| **C2** | `mean_iou(asym_clamp)` − `mean_iou(asym_b)` | 33 | 13/33 | **−0.000** | −0.045 | 1.8e-01 | 2.1e-01 | **el clamp no cambia el IoU** |

Descriptivos, sin p:

- El clamp **muerde mucho**: 5188 de 30747 fotogramas contestados (**16.9%**), 3625 arriba
  (hinchazón) y 1563 abajo (colapso), en 31 de 33 secuencias. Contado del otro lado —fotogramas en
  los que el brazo **libre** se sale de la banda— salen 4330 (14.1%), 2883 arriba y 1447 abajo.
- Sólo **2 de 33** secuencias no reciben ningún toque, y ahí las dos corridas coinciden: `|dAUC|`
  mediano 0.0000 y máximo 0.000. El seguidor es determinista sobre estos clips, así que **toda**
  diferencia de la tabla viene del clamp.
- La cola de `g_sig` en fotogramas ausentes cae por los dos lados: p95 mediano **+1.242 a +0.943**,
  máximo mediano **+1.712 a +1.345** y **máximo global +7.522 a +2.796**.

## 4. El mecanismo: mediana nula, media negativa, cola cortada

Las dos cosas de la tabla que no encajan a primera vista son la mediana en −0.001 y la media en
−0.040. No se contradicen: el clamp **no mueve casi ninguna secuencia** y **hunde unas pocas**. Las
tres peores son `person19_3` (−0.432), `group3_2` (−0.302) y `uav2` (−0.284); enfrente hay ganancias
de +0.160 (`bird1_2`) y +0.128 (`group2_1`). 13 de 33 a favor, o sea el signo está repartido.

La cola de `g_sig` sí se comporta exactamente como predijo el §4 del pre-registro, y por construcción:
la banda acota el área a 4x, o sea `log` a 1.386, y el máximo global pasa de +7.522 a +2.796 (lo que
queda por encima de 1.386 es el propio movimiento de la mediana de 30 fotogramas). El modo de fallo
que la nota 47 midió como el que rompe la banda de `g_sig` —la hinchazón— **se corta**. Lo que esta
tanda añade es que cortarlo **no compra acierto de caja** en este conjunto.

## 5. Verificación visual, y lo que muestra

Sí hubo. Se rindió el fotograma **1047 de `person19_3`**, la secuencia donde el clamp más veces
toca (686 fotogramas), con las tres cajas superpuestas:
[`../raw/asym-clamp33/clamp-person19_3-f1047.png`](../raw/asym-clamp33/clamp-person19_3-f1047.png).

Lo que se ve, abierto con la herramienta: vista cenital de una plaza empedrada con una persona de
sombrero blanco en el centro. **La caja verde (GT, 36x74) y la azul (`asym_b`, 39x75) están las dos
sobre la persona y prácticamente coinciden.** La naranja (`asym_clamp`, 79x61) **no está sobre la
persona**: está pegada a la esquina superior izquierda del fotograma, sobre un trozo de pared y
seto. En ese fotograma el brazo con clamp ha perdido el objetivo y el brazo libre lo tiene.

Eso es consistente con el −0.432 de AUC de esa secuencia, pero **una imagen no establece la
causa**: dice dónde está cada caja en ese instante, no que el clamp provocara la pérdida.

## 6. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| C1 y C2 "intermedio" o nulos, mediana entre **−0.01 y +0.03** | **−0.001** y **−0.000**: nulos y dentro |
| el clamp toca **menos del 5%** de los fotogramas | **16.9%** (14.1% contado sobre el brazo libre): fallada, y por mucho |
| p95 de `g_sig` en ausentes **bajando claro**, cola acotada a ~1.39 | +1.242 a **+0.943**, máximo global +7.522 a **+2.796**: acertada |
| `ms` p50 dentro del 5% de 30.4 ms | **30.47**, +0.1%: acertada |
| coste ~0.26 h | **0.31 h** |

La estimación que fallé es la interesante. Di por hecho que UAV123 era el conjunto equivocado para el
clamp porque el objetivo casi no cambia de escala — y la escala de la **caja** sí se sale de
[0.5x, 2x] uno de cada seis fotogramas. Lo que no cambia mucho es el objetivo; la caja del seguidor
se va sola. El razonamiento confundió la escala del mundo con la escala de la estimación.

## 7. Cómo no sobreleer esta tabla

1. **"No cambia" es un nulo acotado, no equivalencia.** Con n 33 y esta dispersión, un efecto real de
   una o dos centésimas de AUC no se distingue de cero aquí.
2. **La media y la mediana dicen cosas distintas y las dos son la medida.** Quedarse con la mediana
   −0.001 y no decir que la media es −0.040 con tres secuencias por debajo de −0.28 sería contar la
   mitad.
3. **El 16.9% no es exacto.** Las cajas se escriben con esquinas enteras, así que "está sobre el
   tope" se detecta con una tolerancia de un píxel de lado, y eso sobrecuenta cajas que rozan el tope
   por su cuenta. El 14.1% del brazo libre es el mismo fenómeno contado sin redondeo pero sobre otro
   brazo. La cifra honesta es "entre el 14 y el 17%", y lo que importa es que **no es un 5%**.
4. **`lo` y `hi` no se barrieron** (regla 3): 0.5 y 2.0 son la única banda medida. Una banda más
   ancha tocaría menos y quizá no hundiría `person19_3`.
5. **Esto es UAV123, no CARLA.** El desastre que motivó el brazo se vio en un renderizado urbano
   cenital con la ley de control cerrada. Esta tanda no lo reproduce ni lo refuta: mide otro
   conjunto, en diferido y sin control.
6. **AUC y `mean_iou` son casi la misma medida aquí** y comparten el conjunto: la familia Holm de 2
   corrige por dos contrastes muy correlacionados, o sea es conservadora de forma poco informativa.

## 8. Qué no se midió

- Nada en CARLA ni con la ley de control cerrada, que es donde el brazo nació.
- Ninguna otra banda: sólo [0.5x, 2x].
- Nada sobre la ventana, sólo sobre la caja. El brazo `sam2_f5_floor` de la nota 10 acota la ventana
  y es otro mecanismo.
- Nada sobre presencia: `g_sig` aparece aquí como descriptivo de la cola, no como puerta. Si alguien
  quiere saber si el clamp **mejora la puerta**, eso es otra tanda y no está hecha.
- El brazo `asym_s` no corrió con clamp.

## 9. Interpretación, marcada como interpretación

Lectura mía: el clamp es una **defensa contra la cola, no una mejora de la media**, y así habría que
venderlo. Su efecto medido es exactamente eso: mediana nula en las dos métricas de caja, y un tope
duro sobre el estadístico que se dispara cuando el seguidor se va (`g_sig` máximo global de +7.5 a
+2.8). En un sistema en lazo abierto sobre vídeo grabado eso no se cobra en ninguna métrica. En lazo
cerrado, donde la caja alimenta la ventana **y** la ley de control, acotar el peor caso es
justamente lo que evita el fallo terminal que el autor vio en el panel.

El contra honesto, y por eso el veredicto no dice "gratis": tres secuencias se hunden más de 0.28 de
AUC, y en la peor la imagen del §5 muestra al brazo con clamp fuera del objetivo mientras el libre lo
mantiene. Un tope que corta la hinchazón también le quita al seguidor la única forma que tiene de
recuperar un objetivo que de verdad creció. Yo lo dejaría fuera del despliegue en diferido y lo
volvería a medir **en CARLA con el lazo cerrado**, que es la única pregunta que esta tanda no
contesta y la única que motivó el brazo.

**Sin corrección a notas anteriores.** Completa la nota 10 (que midió el colapso de la ventana en
SAM2) con la dirección contraria sobre AsymTrack, sin contradecir ninguna medida previa.
