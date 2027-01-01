# Cortar la cola no cuesta canal: la separación no vivía allí

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T10:17Z -> 2026-08-05T10:22Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de los JSON de la nota 51.
**Datos:** `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias pareadas de UAV123.
**Código:** `analysis/clamp_channel.py`, pre-registro en
[`PREREG-el-clamp-contra-el-canal-de-presencia.md`](PREREG-el-clamp-contra-el-canal-de-presencia.md)
(sellado 10:17Z).

## 1. Por qué existe esta tanda

La nota 51 midió que el clamp **corta la cola de `g_sig` en fotogramas ausentes** (máximo global de
+7.522 a +2.796) y que eso no se cobra en acierto de caja. Quedaba la sospecha de coste oculto: la
nota 47 identificó la hinchazón como el modo de fallo que empuja `tau_hi` de RG a +4.615, o sea la
cola **es** de donde la puerta de geometría saca su corte. Si el clamp la acota por construcción a
`log(4) = 1.386`, debería empeorar el canal de presencia. Hay que saberlo antes de recomendar el
brazo en lazo cerrado, porque la Parte VI usa caja y presencia a la vez.

## 2. Qué se midió y con qué comando

`auc_pres` por secuencia: área bajo la ROC del canal contra la verdad de presencia, **sin bandas y
sin ajuste**. Se eligió así por una razón de diseño, no de comodidad: `asym_clamp` sólo existe en
UAV123, y cualquier banda ajustada sobre UAV123 favorecería al brazo sobre el que se ajusta. La ROC
no calibra nada, así que no hay conjunto que partir.

- **`g_sig`** = `log(area / mediana de las 30 anteriores)`, con signo.
- **`deform`** = `abs(g_sig)`, el canal del arco desde la nota 31.

Signo orientado como en la nota 31 (más deformación = más ausencia), así que por encima de 0.5 el
canal informa.

```
.venv-ft/bin/python analysis/clamp_channel.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

El autocomprobante pasa: `auc_pres` da 1.0 con separación perfecta y 0.5 con canal constante, el
mismo brazo contra sí mismo da diferencia cero, y `mean_iou` mediano de `asym_b` sale 0.645 como en
la nota 51.

## 3. La tabla

| brazo | canal | n | `auc_pres` mediano |
| --- | --- | --- | --- |
| `asym_b` | `g_sig` | 33 | 0.583 |
| `asym_b` | `deform` | 33 | **0.716** |
| `asym_clamp` | `g_sig` | 33 | 0.589 |
| `asym_clamp` | `deform` | 33 | **0.643** |

Familia Holm de 2, pareada por secuencia, n = 33:

| id | contraste | n | gana | mediana | media | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **G1** | `auc_pres(g_sig)` clamp − base | 33 | 17/33 | **+0.001** | +0.044 | 3.2e-01 | 3.2e-01 | **el clamp no cambia el canal en la deformación con signo** |
| **G2** | `auc_pres(deform)` clamp − base | 33 | 12/33 | **−0.001** | −0.048 | 1.4e-01 | 2.8e-01 | **el clamp no cambia el canal en la deformación absoluta** |

Descriptivo, las tres secuencias que la nota 51 mide hundidas en AUC de caja:

| secuencia | `g_sig` base -> clamp | `deform` base -> clamp |
| --- | --- | --- |
| `person19_3` | 0.642 -> 0.615 | 0.586 -> 0.603 |
| `group3_2` | 0.608 -> 0.551 | 0.683 -> 0.668 |
| `uav2` | 0.557 -> **0.908** | 0.459 -> **0.890** |

Ninguna secuencia se queda sin `auc_pres` en ninguna celda.

## 4. El mecanismo: la cola era el máximo, no la separación

El resultado se lee junto al de la nota 51 y son coherentes: el clamp corta el **máximo** de `g_sig`
de +7.5 a +2.8 y el `auc_pres` no se mueve. La ROC es un estadístico de **orden**: le da igual que un
fotograma ausente esté 7.5 o 2.8 por encima mientras siga por encima de los presentes. La cola era el
valor extremo, no la separación entre clases.

Eso explica de paso por qué la banda de RG fallaba en la nota 47 y el canal informaba igual: un
`tau_hi` de +4.615 lo fija la cola, y una banda es un corte en valor, no en orden. **El clamp arregla
lo que rompía la banda sin tocar lo que la banda desperdiciaba.** No es una recomendación —la banda
de RG sigue siendo peor que la del coseno, y esta tanda no la vuelve a medir— pero sí es la primera
vez en el arco que una intervención de caja mueve la escala del canal y deja su orden intacto.

El descriptivo por secuencia sostiene lo mismo desde el ruido: `uav2` **gana** 0.35 de `auc_pres` con
el clamp mientras pierde 0.284 de AUC de caja. Caja y canal no se mueven juntos.

## 5. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| G1 **negativo**, entre −0.03 y −0.12 | **+0.001**: nulo, fallada |
| G2 **más negativo que G1** | −0.001 contra +0.001: más negativo sí, pero los dos nulos |
| `auc_pres(deform)` de `asym_b` entre **0.60 y 0.70** | **0.716**: fuera por 0.016 |
| si salen nulos, la separación no vive en la cola | es la rama que salió |

Fallé la principal y por el mismo error de tipo que la nota 49: tratar un estadístico de orden como
si fuera de valor. El pre-registro dejó escrita la rama correcta ("si G1 y G2 salen nulos, la
separación no vive en la cola") y es la que hay que leer, pero la predicción con número era la otra.

## 6. Cómo no sobreleer esta tabla

1. **"No cambia" es un nulo acotado.** Con n 33 y medias de ±0.045, un efecto de una o dos
   centésimas de `auc_pres` no se distingue de cero aquí. No es equivalencia.
2. **Mediana y media vuelven a discrepar**, igual que en la nota 51: mediana ±0.001 con medias de
   +0.044 y −0.048. Hay secuencias que se mueven mucho en las dos direcciones (`uav2` +0.35, y en
   `deform` la mediana entre brazos cae de 0.716 a 0.643). El clamp **redistribuye** el canal entre
   secuencias sin moverlo en conjunto.
3. **Las dos medianas de la primera tabla no son el contraste.** 0.716 contra 0.643 son medianas
   entre secuencias de cada brazo por separado; el contraste pareado es −0.001. Comparar las dos
   medianas es exactamente el error que `aggregate.paired` existe para evitar.
4. **Esto es `auc_pres`, no una puerta.** Un canal que informa igual puede rendir distinto bajo una
   banda concreta, y ninguna banda se midió aquí (regla 2 del pre-registro: nada se ajusta).
5. **UAV123 y sólo `asym_b`/`asym_clamp`.** No hay réplica en TLP ni en `asym_s` porque el brazo con
   clamp no corrió allí.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.** No hay píxeles nuevos: son ROC sobre las cajas ya
  medidas y ya inspeccionadas en el §5 de la nota 51.
- Ninguna banda sobre el canal con clamp, ni RG ni RD ni el coseno: eso es otra tanda.
- Nada del coseno (`conf_cos`), que el clamp también podría mover indirectamente al cambiar la
  ventana. Sólo se miró la geometría.
- Nada en CARLA ni en lazo cerrado, que sigue siendo la pregunta que motivó el brazo.

## 8. Interpretación, marcada como interpretación

Lectura mía: el clamp sale **más barato** de lo que la nota 51 dejaba temer. Cuesta tres secuencias
de caja y no cuesta canal, porque lo que corta es el extremo y la información de presencia estaba en
el orden. Para la Parte VI eso importa: la defensa que acota el peor caso del control **no** degrada
la señal con la que el sistema decide que el objetivo se fue.

Sigue sin ser una recomendación de despliegue. En diferido no compra nada medible y hunde tres
secuencias; su motivo de existir es un fallo terminal visto en lazo cerrado, y esa medida no está
hecha. Lo que estas dos notas hacen es dejar el brazo **caracterizado** antes de que alguien lo meta
en CARLA: se sabe cuánto muerde (14-17% de los fotogramas), qué corta (la cola, no el orden) y qué
rompe (tres secuencias, la peor `person19_3`).

**Sin corrección a notas anteriores.** Completa la nota 51 y matiza el §8 de la nota 47 (la cola que
rompía la banda de RG es acotable sin perder el canal) sin contradecir su tabla.
