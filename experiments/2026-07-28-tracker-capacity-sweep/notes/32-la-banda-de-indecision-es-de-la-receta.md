# La banda de indecisión es de la receta, no del canal ni del dominio

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:35Z -> 2026-08-05T09:20Z
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON ya commiteados
**Datos:** calibración `raw/asym-lt/` (33 secuencias UAV123 con hueco), evaluación `raw/tlp-presence27/` (27 de TLP)
**Código:** `analysis/gate_transfer.py`, pre-registro [`PREREG-gate-channel-transfer.md`](PREREG-gate-channel-transfer.md)

## 1. Por qué existe

La nota 31 §7 midió que la puerta desplegada, aplicada tal cual a TLP, deja el **70% de los
fotogramas en UNSURE**, y su §11 interpretó —marcándolo como interpretación— que el canal a
desplegar es el coseno y no el pico. Esta tanda pone esa interpretación a prueba de la única forma
limpia que permiten los datos existentes: **calibrar sobre un conjunto y puntuar congelado sobre
otro que no se ha usado para ajustar nada**.

Cero tiempo de dispositivo. Todo sale de JSON ya commiteados.

## 2. Qué se hizo

Tres canales (`conf`, el pico; `cos`, el NCC contra la plantilla del fotograma 0; `combo`, el
`min(z, z)` de la nota 30), un solo brazo, `asym_b`. Umbrales ajustados sobre las 33 secuencias de
UAV123 con hueco, con **la receta exacta que produjo la puerta desplegada** — `tau_lo` en el
percentil 10 de los presentes, `tau_hi` en el percentil 95 de los ausentes — y luego congelados y
aplicados a las 27 de TLP.

    analysis/gate_transfer.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

El autocomprobante exige reproducir la nota 31 §7 antes de imprimir nada nuevo, y lo hace: 0.114 /
0.703 / 0.143.

Dos métricas por secuencia, siempre las dos: **`decidido`**, fracción de fotogramas fuera de la banda
UNSURE, y **`acc_bal`**, exactitud balanceada sobre los decididos. Una puerta que no decide nada
tiene `acc_bal` perfecta, así que por separado ninguna de las dos significa nada.

## 3. La predicción arriesgada del pre-registro falla

El §6 del pre-registro predijo que T1 saldría positivo, con el coseno decidiendo entre 0.35 y 0.45
frente a ~0.30 del pico. No.

| id | contraste | métrica | n | mediana pareada | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **T1** | `cos` − `conf` | `decidido` | 27 | **−0.006** | 12/27 | 7.7e-01 | 7.7e-01 | **sin diferencia** |
| T2 | `cos` − `conf` | `acc_bal` | 25 | +0.075 | 14/25 | 1.9e-01 | 3.8e-01 | sin coste de acierto |

El coseno **no decide más**. La mediana pareada cae dentro de la banda de indiferencia
pre-registrada (`abs(d) <= 0.03`) y el signo ni siquiera es el esperado. La ventaja de +0.075 en
exactitud no separa de cero con n = 25 y se reporta como lo que es: un nulo acotado en la dirección
buena, **no** una prueba de que el coseno acierte más.

T2 corre sobre n = 25 y no 27 porque `acc_bal` sale NaN en una secuencia de cada canal, y **no son la
misma**: `Jet3` con `conf` (y también con `combo`) y `BreakfastClub` con `cos`. En las dos, la puerta
no decide ni un solo fotograma de alguna de las dos clases, así que no hay exactitud balanceada que
calcular; se declaran NaN y no cero, y el pareado pierde las dos. n = 25 queda justo en el mínimo del
barrido, no por encima.

**T3, descriptivo y sin p:** `combo` − `cos` da −0.047 en `decidido` (12/27) y −0.028 en `acc_bal`
(11/25). La conjunción decide **menos** que el coseno solo y no acierta más. Esta mitad de la
predicción sí se cumple: `min(z, z)` no aporta sobre el coseno.

## 4. El control es el resultado

Aquí está lo que esta tanda añade de verdad, y no es ninguna de las dos hipótesis.

| conjunto | canal | n | `tau_lo` | `tau_hi` | `decidido` | `acc_bal` | sin `acc` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TLP (congelado, fuera de muestra) | `conf` | 27 | 0.3964 | 0.7302 | **0.312** | 0.668 | 1 |
| TLP | `cos` | 27 | 0.0098 | 0.4912 | **0.344** | 0.738 | 1 |
| TLP | `combo` | 27 | −1.3923 | 0.4173 | **0.248** | 0.728 | 1 |
| UAV123 (control, DENTRO de muestra) | `conf` | 33 | 0.3964 | 0.7302 | **0.224** | 0.699 | 1 |
| UAV123 | `cos` | 33 | 0.0098 | 0.4912 | **0.341** | 0.627 | 5 |
| UAV123 | `combo` | 33 | −1.3923 | 0.4173 | **0.286** | 0.731 | 0 |

Dos lecturas, las dos incómodas para el §7 de la nota 31:

1. **La puerta decide MENOS dentro de muestra que fuera.** `conf` decide el 22.4% de los fotogramas
   sobre el conjunto con el que se calibró y el 31.2% sobre el conjunto que nunca vio. El 70% de
   UNSURE de TLP no es una patología de estar fuera de dominio: sobre UAV123 es el 78%.
2. **Ningún canal se escapa.** Los tres se quedan entre 0.25 y 0.35 de fracción decidida en los dos
   conjuntos. Cambiar de canal mueve unos pocos puntos; ninguno acerca la puerta a decidir.

Los umbrales reajustados sobre las 33 completas (0.3964 / 0.7302) salen a menos de medio punto
porcentual de los desplegados (0.3920 / 0.7293), así que tampoco es que la calibración original
estuviera mal hecha.

## 5. Corrección a la nota 31 §7

Donde la nota 31 §7 dice que "la puerta está calibrada para UAV123 y fuera de ese dominio no
decide", hay que leer: **la puerta no decide, y tampoco lo hace dentro de su propio dominio de
calibración**. La frase de esa nota sugiere que el problema es el traspaso; el control de aquí dice
que el problema es la receta de percentiles 10/95, que por construcción deja fuera todo lo que caiga
entre el decil malo de los presentes y el ventil bueno de los ausentes, y con dos poblaciones que se
solapan tanto eso es la mayoría de los fotogramas.

La conclusión operativa de la nota 31 —"cualquier despliegue sobre material distinto necesita
recalibrar, no heredar"— **no se sostiene con esta evidencia**: recalibrar sobre las 33 completas
mueve los umbrales tres diezmilésimas y la fracción decidida sigue siendo un tercio.

## 6. Fallos de proceso, anotados

Cuarta y quinta vez en el barrido que la prosa de un pre-registro y su código no coinciden. Se
anotan, no se resuelven a posteriori:

- El §1 del pre-registro nombra `raw/lt-presence33/` como conjunto de calibración. El brazo `asym_b`
  no está ahí, está en `raw/asym-lt/`. Es un error de ruta en la prosa; los datos usados son los que
  el §1 describe en palabras (las 33 secuencias de UAV123 con hueco, brazo `asym_b`) y el
  autocomprobante lo verifica con `n = 33`.
- El §2 dice que `score_combo` se importa congelado. No se puede: devuelve un AUC, no la serie. La
  receta de z está **copiada** literalmente en `gate_transfer.channels`, con la misma aritmética, y
  el docstring de esa función lo dice.

Ya se anotó lo mismo en las notas 29, 30 y 31. Cinco veces es un patrón, no un descuido: el umbral y
la ruta deberían vivir en un sitio y el pre-registro citarlos, no reescribirlos a mano.

## 7. Sin verificación visual de esta tanda

No renderiza, no simula y no dibuja nada. Son umbrales sobre columnas de JSON cuyos píxeles ya se
miraron en la nota 31 §8. Ninguna afirmación de esta nota es sobre píxeles.

## 8. Estimación contra realidad

| | estimado (§6 del pre-registro) | real |
| --- | --- | --- |
| `decidido` de `conf` recalibrado | ~0.30 | 0.312 |
| `decidido` de `cos` | 0.35-0.45 | 0.344 |
| `acc_bal` de los dos | 0.65-0.80 | 0.668 y 0.738 |
| T1 positivo | sí | **no, sin diferencia** |
| T3 plano | sí | sí (−0.047, a favor del coseno solo) |

Los niveles se estimaron bien; el **contraste** se estimó mal. Es el modo de fallo interesante:
acerté dónde caía cada canal y me equivoqué en que la diferencia importara, porque razoné desde el
AUC (0.781 contra 0.663 sobre TLP) y el AUC es un ordenamiento, no dice nada sobre dónde caen los
percentiles 10 y 95 de cada población.

## 9. Qué no se midió

- **Otra receta de umbral.** Sólo se probó 10/95, que es la desplegada. Que la banda sea ancha por la
  receta es una lectura del control, no una comparación contra recetas alternativas: no se midió
  ninguna.
- **El otro brazo.** Sólo `asym_b`, por el §2 del pre-registro.
- **`k`, la histéresis.** El `LOSS_GATE` desplegado tiene `k = 3` fotogramas de confirmación; aquí se
  puntúa fotograma a fotograma y `k` no entra. Una puerta con histéresis decide menos aún, no más.
- **Cualquier cosa sobre IoU o seguimiento.**

## 10. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

El problema de la puerta no es de qué canal la alimenta. Con dos poblaciones que se solapan tanto
como presentes y ausentes en estos datos, cualquier par de percentiles 10/95 deja fuera a la mayoría,
y eso pasa igual dentro y fuera del dominio de calibración. Si se quiere una puerta que decida, la
palanca a mover es la regla de decisión —un solo umbral, o umbrales elegidos por coste en vez de por
percentil fijo— y no la señal.

Esto además desactiva la propuesta del §11 de la nota 31: el coseno seguirá siendo el sustituto más
estable entre dominios (eso lo midió la nota 31 §5 y sigue en pie), pero **cambiar a él no arregla la
puerta**, porque la puerta no estaba rota por el lado de la señal.

## 11. Qué responde

**RQ:** ¿qué canal sostiene una puerta que cruza el dominio? — **Ninguno de los tres, y la pregunta
estaba mal planteada. El coseno no decide más que el pico (−0.006, 12/27, p 0.77) ni la conjunción
más que el coseno (−0.047). Los tres canales dejan entre el 65% y el 75% de los fotogramas sin
decidir, y el control dentro de muestra muestra que eso ocurre también sobre el conjunto de
calibración (78%), así que la banda de indecisión es de la receta de percentiles, no del traspaso
entre conjuntos.**
