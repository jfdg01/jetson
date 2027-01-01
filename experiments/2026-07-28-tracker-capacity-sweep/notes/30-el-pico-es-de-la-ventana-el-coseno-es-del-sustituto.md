# El pico es de la ventana; el coseno sí es del sustituto

Parte de [`../README.md`](../README.md). Ejecuta [`PREREG-presence-across-the-band.md`](PREREG-presence-across-the-band.md).

**Cuándo:** 2026-08-05T02:15Z -> 2026-08-05T03:40Z, hora local de Madrid.
**Coste:** 132 corridas, **0.80 h de dispositivo** — `sum(init_ms + frames * ms_p50)` sobre los JSON.
**Datos:** `raw/lt-presence33/`. Control ya en disco y nunca re-corrido: `raw/asym-lt/`.
**Código:** pre-registro y analizador sellados juntos en `50c9636`, análisis `analysis/presence_band.py`.

## 1. Por qué existe la tanda

La campaña quiere medir reenganche y no puede, porque antes del reenganche está el disparador. La
nota 09 midió el disparador de `asym_b` —el pico del corner-softmax— en `presence_auc` **0.711**, y
un verificador coseno independiente en **0.714**, y lo resumió como *"dos verificadores
independientes, el mismo techo mediocre"*.

El agujero: los dos verificadores son independientes entre sí pero **leen la misma red**. Que ambos
topen en 0.71 admitía dos explicaciones que aquella nota no podía separar —que el techo sea del
sustituto (leer presencia de una red entrenada para regresar una caja) o de AsymTrack-B en concreto.

La banda barata de la nota 29 dejó la factorización exacta y además ya en disco: `asym_s` es
`asym_b` con **solo la geometría de ventana cambiada** (mismas 237 claves, mismas formas; 128/256
contra 192/384) y `asym_t` es `asym_s` con **solo la profundidad cambiada**. Así que ventana y
profundidad se pueden tasar por separado sobre el eje de presencia.

**RQ.** El techo de ~0.71, ¿es del sustituto o de AsymTrack-B? Y en la banda barata, ¿bate algún
canal de pérdida al de `asym_b` sobre el eje de OxUvA?

## 2. Qué se corrió

Las 33 secuencias de UAV123 con al menos un fotograma de GT ausente —30747 fotogramas, 2683 de
ellos ausentes (8.7%)—, derivadas del GT y no copiadas a mano. Es el mismo conjunto sobre el que la
nota 09 midió el 0.711, y **n=33 en toda celda que decide algo**, por encima del mínimo de 25 de la
campaña. De las 33, solo 10 estaban entre las 30 de la nota 29, que es por qué hubo tanda de
dispositivo y no reanálisis.

    G="bike2 bird1_1 bird1_2 bird1_3 car11 car12 car14 car1_2 car1_3 car2 car7 group2_1 group2_2 \
       group2_3 group3_2 group3_4 person10 person12_2 person14_1 person16 person17_1 person19_1 \
       person19_2 person19_3 person7_1 person8_1 person9 uav1_1 uav1_2 uav1_3 uav2 uav6 uav7"
    ./jetson.py run --id lt-presence33 --arms asym_s asym_t cv_nano cv_vit --seqs $G

Sin pausar, que es como se midió el control. El control es `raw/asym-lt/` y no se re-corrió.
Verificado antes de mirar nada: el `--self-check` re-deriva sobre él las cuatro anclas de la nota 09
y peta si alguna se ha movido.

    analysis/presence_band.py raw/asym-lt --self-check
    self-check ok: asym_b sobre 33 secuencias con hueco --
    presence_auc 0.711, f_lt 0.826, maxgm 0.482, cos_auc 0.714

## 3. Niveles

    analysis/presence_band.py raw/lt-presence33 raw/asym-lt

| brazo | n | hueco | `presence_auc` | `cos_auc` | `f_lt` | `maxgm` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `asym_b` (control) | 33 | 70 | **0.711** | 0.714 | 0.826 | 0.482 |
| `asym_s` (ventana) | 33 | 70 | **0.456** | 0.727 | 0.883 | 0.428 |
| `asym_t` (profundidad) | 33 | 70 | **0.465** | 0.715 | 0.893 | 0.442 |

Medianas sobre las 33 secuencias con hueco, no agrupadas: `bird1_3` sola aporta el 15% de los
fotogramas ausentes y un número agrupado sería tres clips con gabardina.

## 4. G1 — la respuesta, y no es la que estimé

| brazo | métrica | n | d mediana | gana | p | p Holm |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `asym_s` | `presence_auc` | 33 | **−0.229** | 6/33 | 3.9e-06 | 1.5e-05 |
| `asym_s` | `cos_auc` | 33 | +0.001 | 18/33 | 7.8e-01 | 7.8e-01 |
| `asym_t` | `presence_auc` | 33 | **−0.115** | 5/33 | 3.4e-05 | 1.0e-04 |
| `asym_t` | `cos_auc` | 33 | −0.014 | 13/33 | 1.2e-01 | 2.3e-01 |

Wilcoxon pareado por secuencia contra `asym_b`, una familia Holm de 4, pre-registrada.

**El techo se parte en dos, y cada mitad va por su lado.**

- **El pico del corner-softmax no es una propiedad del sustituto.** Se mueve **0.229** cambiando
  *solo* la geometría de ventana, sin tocar un peso. Y no se mueve a mejor: `asym_s` cae a
  **0.456**, o sea **por debajo del azar**. El disparador de la banda barata pequeña no es mediocre,
  es peor que tirar una moneda.
- **El coseno a la plantilla sí es una propiedad del sustituto.** 0.714 / 0.727 / 0.715 sobre tres
  configuraciones distintas, diferencias pareadas de +0.001 y −0.014, las dos dentro de la banda de
  no-op pre-registrada. Ventana y profundidad le dan igual.

O sea: la frase de la nota 09 —"dos verificadores independientes, el mismo techo mediocre"— **acertó
el número y falló el porqué**. Los dos coinciden en 0.71 sobre `asym_b` por casualidad. Solo uno de
los dos sobrevive a la factorización, y no es el que el `LOSS_GATE` desplegado usa.

**La predicción arriesgada del pre-registro sale ACERTADA.** Se predijo, antes de correr, que el
contraste de ventana movería la presencia más que el de profundidad, porque el sustituto lee el mapa
de respuesta *dentro* de la ventana de búsqueda. Medido: ventana |0.229| contra profundidad |0.064|,
un factor 3.6. Y la contrapredicción también se cumple — la nota 29 midió esas mismas dos aristas en
mIoU en −0.009 y −0.009, empatadas. **Presencia y calidad de caja no dependen de lo mismo**, que es
justo lo que un envoltorio LT necesitaba saber.

## 5. Fallo de proceso: el umbral escrito y el umbral programado no dicen lo mismo

Regla 6 de §7 del pre-registro, se anota y no se dobla.

El pre-registro define el veredicto "ligado a la arquitectura" como *"si alguna celda pasa de
`+0.10`"*. El analizador, sellado en el mismo commit, lo programó como `abs(m) > 0.10`. Con las
celdas negativas que han salido, **la prosa no dispara y el código sí**. No hay celda que supere
+0.10; hay dos que superan −0.10.

No corrijo ninguna de las dos a posteriori. Lo que hago es decir qué decide cada lectura, porque
resulta que **coinciden en la ciencia y difieren solo en la etiqueta**:

- bajo el código (`|d| > 0.10`): ARQUITECTURA, o sea la presencia depende de qué red se lea;
- bajo la prosa (`+0.10`): ninguna celda dispara, y como tampoco están dentro de 0.05, el veredicto
  literal es *intermedio* en `presence_auc` e *intermedio/techo del sustituto* en `cos_auc`.

Las dos lecturas rechazan la hipótesis (A), "el techo es del sustituto", para `presence_auc`: un
brazo que cae 0.229 no está topando contra una propiedad del sustituto. La diferencia es que la
prosa, tal como la escribí, solo contemplaba encontrar un brazo **mejor**, y el dato es que
`asym_b` era ya el mejor de los tres. Eso es un fallo mío al redactar el umbral, no del resultado.

La rama de §8 que esto autoriza queda igual en la práctica: el brazo ganador es `asym_b`, que es
sobre el que `asym_lt` ya se construyó.

## 6. G2 — y la trampa de siempre, otra vez

| brazo | métrica | n | d mediana | gana | p | p Holm |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `asym_s` | `f_lt` | 33 | −0.007 | 12/33 | 4.4e-01 | 4.8e-01 |
| `asym_s` | `maxgm` | 33 | −0.059 | 6/33 | 1.8e-06 | 7.0e-06 |
| `asym_t` | `f_lt` | 33 | −0.005 | 12/33 | 2.4e-01 | 4.8e-01 |
| `asym_t` | `maxgm` | 33 | −0.024 | 9/33 | 6.0e-04 | 1.8e-03 |

**Cómo no sobreleer esta tabla.** En §3 las medianas de `f_lt` son 0.826 para `asym_b` y 0.883 /
0.893 para los otros dos: parece que los brazos pequeños ganan por ~0.06. La mediana de las
diferencias pareadas es **−0.007** y **−0.005**, o sea nada, y en dirección contraria. Es la misma
confusión entre *diferencia de medianas* y *mediana de diferencias pareadas* que la nota 29 §2 ya
tuvo que corregir en el pre-registro anterior. La tabla de niveles y la de contrastes **no son
comparables celda a celda**; la que decide es esta.

Sobre `maxgm` los dos brazos pierden, poco y significativamente. Es coherente con G1: `maxgm` premia
abstenerse, ninguno de los tres se abstiene nunca, así que lo único que queda por medir es la
calidad del orden de `conf` — y el orden de `conf` es lo que se rompe al encoger la ventana.

## 7. G3 — el canal binario de fábrica empata con la puerta calibrada

| brazo | n | `maxgm` de un punto | cobertura del hueco | falsa alarma |
| --- | ---: | ---: | ---: | ---: |
| `cv_nano` | 33 | 0.000 | 0.000 | 0.000 |
| `cv_vit` | 33 | 0.274 | 0.456 | 0.554 |
| `asym_b` en `tau_lo` = 0.3920 | 33 | 0.283 | — | — |
| `asym_b` en `tau_hi` = 0.7293 | 33 | 0.276 | — | — |

Contra `asym_b` en `tau_lo`: d −0.048, gana 14/33, p 0.13. Contra `tau_hi`: d −0.016, gana 14/33,
p 0.45. El umbral pre-registrado para "`cv_vit` bate al control" era >= 22/33 con Holm < 0.05, y no
se cumple. **Nulo acotado, no equivalencia**: con n=33 no se distingue el canal binario gratis de
`cv_vit` de la puerta de histéresis calibrada sobre `asym_b`, y eso no prueba que sean iguales.

`cv_nano` marca 0.000 exacto en las tres columnas, confirmando sobre 33 secuencias lo que la nota 29
§8 vio sobre 10: tiene `ok=False` en la API y **nunca lo usa**.

Comparación punto contra punto y no punto contra máximo, que es la trampa que la nota 13 ya pagó: un
canal binario no tiene tau que barrer, así que su MaxGM es un punto, y enfrentarlo al máximo sobre
tau del control lo hundiría por construcción.

**Y de ahí sale el dato más incómodo para el panel desplegado.** El `maxgm` de `asym_b` barriendo
tau es **0.482**; en el punto donde el `LOSS_GATE` está desplegado vale **0.283**. El punto de
operación tira ~40% de lo que la propia señal daba. No estaba pre-registrado y es una observación,
no un veredicto, pero es medible y está medido.

## 8. G4 — los dos verificadores sí suman, donde hay algo que sumar (descriptiva)

| brazo | `conf` | `cos` | `min(z, z)` | ganancia |
| --- | ---: | ---: | ---: | ---: |
| `asym_b` | 0.711 | 0.714 | **0.816** | **+0.101** |
| `asym_s` | 0.456 | 0.727 | 0.690 | −0.037 |
| `asym_t` | 0.465 | 0.715 | 0.723 | +0.008 |

El AND más perezoso posible de dos detectores débiles: tipificar cada canal *dentro* de su secuencia
y quedarse con el mínimo. Sobre el control sube de 0.711/0.714 a **0.816**.

> **CORREGIDA por `PREREG-presence-out-of-domain.md` §1bis (2026-08-05T04:40Z), antes de que esta
> nota se usara para nada.** El **+0.101** de la columna "ganancia" es la **diferencia de medianas**
> (0.816 menos 0.714), no la mediana de las diferencias pareadas. Pareado por secuencia sobre las
> mismas 33: `min(z,z)` − `conf` = **+0.055** (22/33, p 0.018), `min(z,z)` − `cos` = **−0.005**
> (16/33, ns). O sea que el AND bate al pico pero **no bate al coseno**, y cae la frase de abajo
> sobre romper el techo: el techo es el del coseno y el AND lo iguala. Es la misma trampa que §6 de
> esta nota documenta dos secciones más arriba.

**Esto es descriptivo y no decide nada**, por dos razones que no son formalismo: la señal se
construyó *después* de ver los datos de esta misma tanda, y se evalúa sobre esos mismos datos. Es
una hipótesis para pre-registrar, no un resultado. Pero si aguanta fuera de muestra, el techo de la
nota 09 nunca fue del sustituto: era el techo de **leer cada canal por separado**.

## 9. Verificación visual

Hecha, sobre las dos secuencias que el pre-registro nombró. Imágenes abiertas, no inferidas del log.

**`uav6`, la anticorrelada (AUC 0.34 en la nota 09) — y el pre-registro se equivocaba.** §6 del
pre-registro decía que *"un AUC de 0.34 es tan improbable que la hipótesis por defecto debe ser un
problema de etiqueta"*. **No lo es.** Mirando los fotogramas 66 a 72 del control: el dron, ~10 px, no
sale de escena en ningún momento; lo que pasa es que la barra oscura del arco de la playa **le pasa
por delante** durante 5 fotogramas y vuelve a aparecer en el mismo vecindario de píxeles. Es una
anotación de oclusión legítima de UAV123. El AUC bajo sale de que la apariencia apenas cambia
justo en los fotogramas etiquetados ausentes, que son además solo 5.

**`bird1_3`, el 15% de todos los fotogramas ausentes.** Dos hallazgos, y ninguno estaba en el plan:

- El **control** `asym_b` tiene la caja explotada a casi el encuadre entero en pleno hueco (fotograma
  450) y su `conf` **sube** en un fotograma ausente (200, conf 0.527) por encima de uno presente
  (160, conf 0.503). Es la misma explosión de escala que la nota 29 §10 midió en `cv_vit`, ahora
  sobre el brazo que la campaña recomienda.
- `asym_s` **no** explota la caja — y hace algo peor: se engancha a los **glifos de telemetría del
  OSD** del vídeo, que no se mueven nunca, y se queda ahí. Su `conf` se queda plana entre 0.35 y
  0.46 con el objetivo dentro o fuera del encuadre, y su `cos` se queda en torno a cero o negativo
  (−0.090, −0.064, −0.071, +0.002), diciendo correctamente que eso no es el objetivo.

Ese contraste es el mecanismo de §4 visto en píxeles: **el pico del corner-softmax mide lo picuda
que es la respuesta dentro de la ventana, no si el objetivo está**. Con ventana pequeña siempre hay
algo picudo dentro —un glifo, una esquina de textura— y el pico se satura en un valor medio
constante. El coseno no se deja: compara contra la plantilla y dice que no.

En `uav6`, en cambio, `asym_s` se porta: caja pequeña, `conf` baja en los dos huecos (0.229, 0.287)
y sube al reaparecer (0.447, 0.503). O sea que el fallo es dependiente del clip, no uniforme.

## 10. Estimación contra realidad

| | estimado | real |
| --- | ---: | ---: |
| coste de dispositivo | ~0.65 h | **0.80 h** |
| reloj de pared | ~1.2 h | **1.17 h** |
| `asym_s` ms p50 | 28.8 | 29.4 |
| `asym_t` ms p50 | 25.9 | 26.8 |
| `cv_nano` ms p50 | 10.5 | 11.2 |
| `cv_vit` ms p50 | 11.8 | 11.8 |

Los tiempos, bien. **Los números, mal, y en la dirección que importa.** El pre-registro estimó
`asym_s` en `presence_auc` ~0.70 y `asym_t` ~0.69, y dijo explícitamente *"se espera resultado (A)
—techo del sustituto—"*. Salieron 0.456 y 0.465. Es un error de 0.24 en la celda principal, y es la
razón por la que la tanda valía la pena: la estimación era exactamente la creencia que la nota 09
había dejado instalada.

Anotado también un error mío **durante** la tanda, no en el pre-registro: a mitad de corrida conté
los JSON en disco y anuncié una proyección de ~5.5 h de reloj. Estaba contando antes de que el
ritmo se estabilizara; el ritmo real medido sobre los timestamps era ~45 s por corrida y la
proyección buena era ~1.7 h. La proyección correcta se sacó de restar timestamps, no de contar
ficheros.

## 11. Qué no se midió

- **Reenganche.** Esta tanda mide el disparador, no la recuperación. No hay protocolo de anclas, no
  hay tiempo de re-detección, no hay ningún envoltorio LT nuevo corriendo.
- **Pausa.** Todo sin pausar. La nota 29 §6 declaró la pausa no-op en esta banda y no se re-midió.
- **`cv_nano` y `cv_vit` sobre presencia continua.** No graban `conf`; solo entran en G3.
- **Transferencia de dominio.** Todo es UAV123. El síntoma que abrió esto —la puerta desplegada
  permanentemente en banda UNSURE sobre CARLA aéreo— sigue sin medirse.
- **Fuera de muestra para G4.** La combinación `min(z, z)` no tiene mitad de evaluación.

## 12. Interpretación (marcada como interpretación)

El envoltorio de reenganche que esta campaña quería construir necesita un disparador, y ahora
sabemos tres cosas sobre él que antes no:

1. El disparador que el `LOSS_GATE` usa hoy —el pico del corner-softmax— **no es transferible entre
   configuraciones de la misma red**. Cambiar la ventana lo tira por debajo del azar. Cualquier
   número de presencia de esta campaña que se cite sin decir sobre qué geometría se midió está mal
   citado.
2. El verificador coseno **sí** es estable en 0.71-0.73 a través de las tres configuraciones. Es peor
   candidato en `asym_b` (empata) pero es el único de los dos que se puede llevar a otro brazo sin
   re-calibrar. Para un sistema desplegado eso importa más que el número.
3. El punto de operación desplegado vale 0.283 sobre una señal cuyo mejor punto vale 0.482. Antes de
   cambiar de señal habría que preguntarse si el problema era la señal o el punto.

Lo siguiente que yo pre-registraría, en este orden: **(a)** la combinación `min(z, z)` con mitad de
ajuste y mitad de evaluación, que es la única pista de que el techo de 0.71 se puede romper sin red
nueva; **(b)** la transferencia de umbral UAV123 -> CARLA aéreo, que es el síntoma real y el hueco
que la revisión de literatura dijo que nadie ha medido. Reenganche, después — un reenganche montado
sobre un disparador por debajo del azar no mide reenganche, mide el disparador otra vez.

## 13. Respuesta a la RQ

*El techo de ~0.71 del sustituto de presencia, ¿es del sustituto o de AsymTrack-B?* **Depende de cuál
de los dos sustitutos**, y esa es la respuesta, no una evasiva. El pico del corner-softmax es de la
**geometría de ventana** de AsymTrack-B: se mueve −0.229 (Holm 1.5e-05) cambiando solo la ventana, y
cae a 0.456, por debajo del azar. El coseno a la plantilla sí es del **sustituto**: 0.714 / 0.727 /
0.715 a través de ventana y profundidad, diferencias pareadas de +0.001 y −0.014.

*¿Bate algún canal de la banda barata al de `asym_b` sobre el eje de OxUvA?* **No, y `cv_vit` empata**
—d −0.048 y −0.016 contra los dos puntos desplegados, 14/33, p 0.13 y 0.45. Nulo acotado con n=33,
nunca equivalencia probada. `cv_nano` no tiene canal: 0.000 exacto.
