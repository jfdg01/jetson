# El umbral alto está al borde de un acantilado: la regla elige el statu quo

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:05Z -> 2026-08-05T08:08Z (corregido; ver la nota 36 §2)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON ya commiteados
**Datos:** calibración `raw/asym-lt/` (33 secuencias UAV123 con hueco), evaluación `raw/tlp-presence27/` (27 de TLP)
**Código:** `analysis/tau_hi_sweep.py`, pre-registro [`PREREG-mover-solo-tau-hi.md`](PREREG-mover-solo-tau-hi.md)

## 1. Por qué existe

Tercera y última tanda del arco de la puerta de presencia, y la que lo cierra. Las dos anteriores
dejaron el diagnóstico acotado por los dos lados: la banda abstiene en el 69% de los fotogramas por
culpa de la receta de percentiles (nota 32 §4), pero la asimetría de esa receta es lo que sostiene la
exactitud sobre la clase ausente (nota 33 §5). El §10 de la nota 33 nombró la palanca que quedaba:
dejar `tau_lo` quieto —es el que protege la declaración de pérdida— y **gastar la anchura sólo del
lado presente**, bajando `tau_hi`.

Esta tanda mide esa palanca. El resultado es que la palanca no se puede mover.

Cero tiempo de dispositivo.

## 2. Qué se hizo

Un canal, `conf`; un brazo, `asym_b`; `tau_lo` congelado en 0.3964, el desplegado. Sobre las 33
secuencias de UAV123 con hueco se barre `tau_hi` por los percentiles 50 a 95 de la población
ausente, en pasos de 5, y se aplica la regla pre-registrada: **quedarse con el percentil más bajo
que mantenga `acc_abs >= 0.85` dentro de muestra**. Ese suelo es el `acc_abs` que la banda desplegada
ya consigue (0.856, nota 33 §4), o sea "ensancha todo lo que puedas sin perder terreno".

    analysis/tau_hi_sweep.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

El autocomprobante exige reproducir los tres niveles de R0 de la nota 33 §4 (0.312 / 0.668 / 0.856) y
que el percentil 95 de la rejilla devuelva exactamente el `tau_hi` desplegado. Pasa.

## 3. La regla elige el statu quo

| pct | `tau_hi` | `decidido` en muestra | `acc_abs` en muestra | ¿pasa el suelo? |
| --- | --- | --- | --- | --- |
| 50 | 0.4296 | 0.953 | 0.461 | no |
| 60 | 0.4784 | 0.844 | 0.516 | no |
| 70 | 0.5249 | 0.697 | 0.587 | no |
| 75 | 0.5497 | 0.624 | 0.631 | no |
| 80 | 0.5824 | 0.539 | 0.681 | no |
| 85 | 0.6166 | 0.463 | 0.740 | no |
| 90 | 0.6632 | 0.369 | 0.810 | no |
| **95** | **0.7302** | **0.251** | **0.895** | **sí** |

(La tabla está recortada a un punto de cada dos por debajo del 70; la rejilla completa, 50 a 95 en
pasos de 5, la imprime el comando del §2.)

**Un solo punto de la rejilla pasa el suelo, y es el desplegado.** R3 sale por tanto idéntica a R0, y
los dos contrastes pre-registrados son degenerados:

| id | contraste | métrica | n | mediana pareada | gana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | R3 − R0 | `decidido` | 27 | +0.000 | 0/27 | 1.0 | no ensancha |
| V2 | R3 − R0 | `acc_abs` | 26 | +0.000 | 0/26 | 1.0 | sin coste en la clase ausente |

**Esas dos filas no informan de nada** y se imprimen sólo porque el pre-registro las pedía: comparar
una regla consigo misma da cero por construcción, no por evidencia. En particular V2 dice "sin coste
en la clase ausente" porque el coste es exactamente cero, y sería un error leerlo como un nulo
acotado con contenido. El resultado de esta tanda está en la tabla de arriba, no en ésta.

`Jet3` vuelve a salir sin `acc_bal` ni `acc_abs`, igual que en la nota 33 §3, y por lo mismo: la
puerta no decide ni un fotograma de alguna de las dos clases.

## 4. El acantilado, y que también existe fuera de muestra

La forma de la columna `acc_abs` es lo interesante: no es una pendiente, es un escalón. Entre el
percentil 90 y el 95, `acc_abs` sube de 0.810 a 0.895 mientras `decidido` cae de 0.369 a 0.251.

Evaluado **fuera de muestra**, sobre las 27 de TLP con los mismos umbrales congelados, el escalón es
más pronunciado todavía:

| pct | `tau_hi` | `decidido` TLP | `acc_abs` TLP | `acc_bal` TLP |
| --- | --- | --- | --- | --- |
| 70 | 0.5249 | 0.730 | 0.444 | 0.629 |
| 80 | 0.5824 | 0.601 | 0.516 | 0.615 |
| 85 | 0.6166 | 0.509 | 0.600 | 0.641 |
| **90** | 0.6632 | **0.461** | **0.667** | **0.668** |
| **95** | 0.7302 | **0.312** | **0.856** | **0.668** |

**Esto es post-hoc y no lleva p.** No está en el pre-registro, se calculó después de ver el §3 y se
reporta como descriptivo por eso. Y hay una trampa que conviene nombrar antes de que alguien la pise:
**elegir un percentil mirando esta tabla sería ajustar sobre el conjunto de evaluación**, que es
justo lo que las tres notas de este arco se han cuidado de no hacer.

Dicho eso, la tabla enseña una cosa que la de dentro de muestra no: entre el 90 y el 95 la exactitud
**balanceada** no se mueve (0.668 las dos) mientras la cobertura cae a la mitad. El percentil 90
decidiría el 46% de los fotogramas en vez del 31% con la misma exactitud balanceada — y pagando 19
puntos de exactitud sobre la clase ausente. Cuál de las dos métricas importa no es una pregunta
estadística: depende de lo que cueste declarar presente un objetivo que ya se ha perdido.

## 5. Sin verificación visual de esta tanda

No renderiza, no simula y no dibuja nada. Son umbrales sobre columnas de JSON cuyos píxeles ya se
miraron en la nota 31 §8. Ninguna afirmación de esta nota es sobre píxeles.

## 6. Estimación contra realidad

| | estimado (§5 del pre-registro) | real |
| --- | --- | --- |
| percentil ganador de la rejilla | 75 u 80 | **95, el desplegado** |
| `decidido` de R3 sobre TLP | 0.45-0.60 | **0.312**, el de R0 |
| `acc_abs` de R3 sobre TLP | 0.78-0.86 | **0.856**, el de R0 |
| V1 positivo y V2 dentro del nulo | sí | **no: contrastes degenerados** |

Fallo limpio y en un modo nuevo para este barrido: no me equivoqué en el número, me equivoqué en que
hubiera algo que elegir. Di por hecho que `acc_abs` bajaría despacio al mover `tau_hi` y que habría
un punto intermedio cómodo. Baja de golpe, y el único punto cómodo es donde ya estaba la puerta.

## 7. Qué no se midió

- **Rejilla más fina cerca del 95.** El paso es de 5 y el escalón ocurre entre el 90 y el 95, así que
  dentro de ese hueco puede haber un punto mejor. No se buscó: el paso estaba pre-registrado y
  refinarlo después de ver dónde cae el escalón sería elegir la rejilla con el resultado ya visto.
- **Mover `tau_lo`.** Deliberadamente intacto, por el §10 de la nota 33.
- **Un criterio de coste asimétrico.** Sigue sin medirse en todo el arco. El suelo de 0.85 es un
  criterio de coste implícito y grosero, no una función de coste.
- **`k`, la histéresis.** Igual que en las notas 32 y 33: se puntúa fotograma a fotograma.
- **El otro brazo y los otros canales.**
- **Cualquier cosa sobre IoU o seguimiento.**

## 8. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

El arco de tres notas termina absolviendo a la puerta desplegada, que es lo contrario de donde
empezó. La nota 31 la vio abstenerse en el 70% de TLP y lo leyó como un fallo de traspaso de dominio;
la 32 mostró que abstiene igual en su propio dominio y lo cargó a la receta de percentiles; la 33
midió que esa receta compra toda la exactitud sobre la clase ausente; y ésta muestra que el punto
donde está `tau_hi` es el único de la rejilla que sostiene esa compra. La receta 10/95 no está mal
calibrada: está al borde de un acantilado, y del lado bueno.

Lo que sigue abierto no es dónde poner los umbrales sino **qué se está midiendo con `conf`**. Que
`acc_abs` se derrumbe tan de golpe al bajar el umbral dice que las puntuaciones de los fotogramas
ausentes se apilan justo debajo del percentil 95 en vez de repartirse — el pico de respuesta sigue
siendo alto cuando el objetivo no está. Eso es una propiedad de la señal, no de la puerta, y ninguna
regla de decisión la va a arreglar.

## 9. Qué responde

**RQ:** ¿se puede ensanchar la cobertura moviendo sólo `tau_hi`? — **No. La regla pre-registrada
—el percentil más bajo de la población ausente que mantenga `acc_abs >= 0.85` dentro de muestra—
selecciona el percentil 95, que es el desplegado, así que R3 sale idéntica a R0 y los dos contrastes
son degenerados. `acc_abs` cae en escalón, de 0.895 en el percentil 95 a 0.810 en el 90 dentro de
muestra y de 0.856 a 0.667 fuera de ella, así que no hay un punto intermedio que comprar. La
predicción de que ganaría el percentil 75 u 80 falla por completo.**
