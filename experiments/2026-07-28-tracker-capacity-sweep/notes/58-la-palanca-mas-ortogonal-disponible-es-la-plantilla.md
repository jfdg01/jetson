# La palanca más ortogonal disponible es la plantilla

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T10:47Z -> 2026-08-05T11:00Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Descomposición en ejes sobre las 57 notas del
barrido y sobre `device/trackers.py`.
**Datos:** ninguno nuevo. Las 57 notas, su índice en `../README.md`, y el código de los brazos.
**Código:** sin código nuevo. Referencias: `device/trackers.py:652` (`AsymArm`),
`device/trackers.py:714` (`_cosine`), `device/trackers.py:810` (`AsymClampArm`),
`device/trackers.py:889` (la plantilla congelada), y en el dispositivo
`ext/AsymTrack/lib/test/tracker/AsymTrack.py:43` (`self.template`, asignada una vez).

## 1. Por qué existe esta nota

El barrido lleva 57 notas y ~69.6 h de dispositivo, y las últimas veintitantas se han gastado en un
solo eje —el canal de presencia y su puerta— con saldo negativo: la nota 50 le quita el escenario
(en vuelo no hay etiquetas para calibrar la banda) y las notas 55 a 57 cierran tres intentos
seguidos de sacarle un umbral que transfiera. Seguir empujando ahí es empujar una palanca ya
caracterizada.

La pregunta que responde esta nota es de diseño, no de medida: **¿qué eje queda sin tocar, y cuál de
los que quedan es a la vez el más independiente de lo ya medido y el más barato de medir con los
datos y el dispositivo que hay?** No es un resultado experimental. Es un inventario, y se marca como
tal.

Precedente de formato: la nota 18 (ejes de diseño para objetivos pequeños y rápidos), también 0 h,
también un inventario de ejes antes de gastar dispositivo.

## 2. Qué se hizo, y con qué comandos

Descomposición de las 57 notas en ejes de diseño: para cada nota, qué perilla movía. Sin
estadística: es una clasificación, y una clasificación la hace un criterio, no un contraste.

```
grep -n '^### ' README.md
grep -rn 'class .*Arm' device/trackers.py
grep -rn 'template\|frame-0\|init_box' device/trackers.py
grep -ril 'ego\|homograf\|telemetr\|IMU\|flujo óptico\|optical' notes/ analysis/ device/
```

El último comando es el que busca lo **ausente**, y por eso se deja escrito: devuelve solo ficheros
donde la palabra aparece por otra acepción (`ego` dentro de otra palabra), ninguno donde se mida
movimiento de cámara o telemetría.

## 3. Los ejes que el barrido ya movió

| eje | qué perilla mueve | notas | estado |
| --- | --- | --- | --- |
| **E1** arquitectura del modelo | qué red | 2, 6, 7, 11, 16, 27-29 | 4 modelos corridos de 27 candidatos; el catálogo se cerró por revisión de literatura |
| **E2** geometría de la ventana | dónde y cuán grande se recorta | 1, 10, 12, 22, 26 | `c640` es el punto de operación; la ventana escalada al objeto colapsa |
| **E3** resolución de entrada | cuántos píxeles ve la red | 11, 12, 16 | escalera 640/768/960 medida; el recorte gana |
| **E4** ritmo temporal | a qué fps, y qué se hace entre respuestas | 19, 20, 23-28 | ZOH/FOH, rejilla de fps, `lead`; agotado |
| **E5** precisión numérica | bf16/fp16 | 1, 16 | medido, sin efecto útil |
| **E6** canal de presencia y su puerta | cuándo el sistema declara ausencia | 9, 13, 30-50, 54-57 | **25 notas**; el canal informa, ninguna receta transfiere |
| **E7** restricción geométrica de la salida | cuánto puede crecer la caja | 51-53 | `asym_clamp` caracterizado: nulo en mediana, corta la cola |
| **E8** re-detección tras pérdida | cómo se vuelve a enganchar | 14, 15, 17, brazo `asym_lt` | wrapper LT construido y medido; techo conocido (rejilla sin solape) |

## 4. Los ejes que nadie ha tocado

| eje | qué perilla mueve | por qué está sin tocar |
| --- | --- | --- |
| **E9** memoria / plantilla | **contra qué referencia se compara cada fotograma** | congelada por construcción en todos los brazos |
| **E10** multi-hipótesis | cuántos candidatos por fotograma sobreviven al argmax | solo se usa el máximo del mapa de respuesta |
| **E11** fuente no visual | ego-movimiento por telemetría en vez de por píxeles | UAV123 no trae telemetría |

E9 no está sin tocar por descuido: está **declarado y justificado** en el código, en
`device/trackers.py:889`, y la justificación es del autor —

> `5. template -- frame 0, frozen. AsymTrack.initialize assigns self.template once and no line
> reassigns it, so this is free. Deliberately never touched while lost: that is exactly where a
> running template memorises the distractor.`

En el dispositivo se confirma: `AsymTrack.py:43` asigna `self.template` una vez dentro de
`initialize` y `track` la consume en la línea 58. Nada la reasigna nunca.

## 5. El criterio de ortogonalidad, escrito antes de aplicarlo

Una palanca es **ortogonal** si cumple las dos:

1. **(a) No mueve ninguna perilla que un eje ya medido moviera.** Independencia de diseño.
2. **(b) Su modo de fallo no es uno que un eje ya medido ya explique.** Independencia de mecanismo.
   Sin esto, "ortogonal" degenera en "con otro nombre": la nota 46 midió que la geometría no le
   añade nada al coseno precisamente porque los dos fallan por lo mismo.

Y es **disponible** si se puede medir con UAV123, los brazos que ya existen y el dispositivo, sin
rig nuevo.

## 6. La determinación

| candidato | (a) independiente | (b) mecanismo propio | disponible | veredicto |
| --- | --- | --- | --- | --- |
| **E9 plantilla** | **sí** | **sí** — la deriva de identidad (nota 36) es un fallo que ningún eje medido gobierna | **sí** — subclase de `AsymArm`, 33 secuencias, ~0.31 h | **elegida** |
| E10 multi-hipótesis | sí | **no** — resolver entre los top-k exige exactamente la señal de identidad que E6 no consiguió umbralizar en 25 notas; hereda el bloqueo del eje muerto | media (hay que exponer el mapa completo) | descartada |
| E11 telemetría | sí, y es la más independiente de todas (información **no visual**) | sí | **no** — UAV123 no la tiene; requiere el rig de la Parte VI | descartada por disponibilidad |

**La palanca más ortogonal disponible es E9: la política de plantilla.**

E11 es más ortogonal en abstracto —cambia la fuente de información, no la perilla— y merece quedar
anotada como la siguiente si alguna vez se mide dentro del rig de la Parte VI. Pero el objetivo
pedía la más ortogonal **disponible**, y E11 no lo está aquí. Este intercambio es la decisión de la
nota, y se deja explícito para que se pueda discutir.

## 7. Por qué E9 además es carga, no solo hueco

Un eje puede estar sin tocar por irrelevante. Este no:

- **La nota 36** midió que el falso "presente" es **deriva a otro objeto**, no anclaje al fondo. La
  política de plantilla es la perilla que gobierna exactamente ese compromiso (memorizar el
  distractor contra no seguir al objetivo cuando cambia de pose). Ningún eje medido la mueve.
- **La nota 17** midió que por debajo de 640 el brazo no redetecta, y que el reenganche es un
  problema de E8. Una plantilla que se actualiza cambia qué se busca al reenganchar.
- **La nota 54** midió que el descarrilamiento del clamp se ve en el coseno con AUC 0.963, y el
  coseno se mide **contra la plantilla del fotograma 0**.

Ese último punto es también el confundido, y hay que decirlo antes que nadie lo mida:
`_cosine` (`device/trackers.py:714`) está definido como correlación cruzada normalizada **contra
`self._z`, el parche del fotograma 0**. Si la plantilla del tracker se actualiza y el canal se
actualiza con ella, el canal cambia de significado y ninguna comparación con las notas 30 a 57
sigue siendo válida. **El diseño obligatorio es separar las dos cosas**: `self._z` congelado para el
canal, plantilla propia y actualizable para el seguimiento. Eso convierte el confundido en un
control, y es lo que hace la tanda medible.

## 8. Cómo no sobreleer esta nota

1. **No hay ningún número nuevo.** Es una clasificación de 57 notas en 11 ejes. Otra persona con
   otro criterio puede cortar los ejes en otro sitio; el criterio del §5 está escrito para que se
   pueda atacar.
2. **"Sin tocar" es sin tocar *en este barrido*.** La Parte V movió cosas vecinas (P5.21, re-anclaje
   por ROI) y la Parte III desplegó re-anclaje de ROI; no son la misma perilla —aquellas mueven
   *dónde se mira*, E9 mueve *contra qué se compara*— pero quien vaya a correr E9 debe leerlas
   antes.
3. **Elegida no es prometedora.** Ortogonal significa que su resultado no está ya implícito en lo
   medido, no que vaya a salir positivo. La justificación del autor en la línea 889 es una
   predicción razonada de que **salga negativo** (la plantilla que corre memoriza el distractor), y
   esa predicción no está medida en ningún sitio: ese es justamente el hueco.
4. **La disponibilidad se estima, no se ha medido.** ~0.31 h por brazo sale de que la nota 51 gastó
   eso con la misma forma de subclase sobre las mismas 33 secuencias. Es una estimación.

## 9. Qué no se midió

- **Sin verificación visual de esta tanda.** No hay píxeles: es una lectura de notas y de código.
- No se corrió nada. No hay brazo de plantilla escrito, ni pre-registro de su tanda.
- No se comprobó en el dispositivo cuánto cuesta reasignar `self.template` (una llamada a
  `sample_target` más `preprocessor.process`); se supone barato porque `init` ya lo hace una vez,
  pero no está cronometrado.
- E10 se descarta por argumento, no por medida: nadie ha comprobado que los top-k del mapa de
  respuesta sean de hecho inseparables con las señales que hay.

## 10. Interpretación, marcada como interpretación

Lectura mía: el barrido tiene un sesgo de eje. Veinticinco de las cincuenta y siete notas empujan la
misma perilla (E6) y el motivo es que era la barata —reanálisis a 0 h sobre JSON ya commiteados— no
que fuera la que más informaba. Los ejes que exigen dispositivo se han tocado menos, y el único que
exige dispositivo **y** está intacto es E9.

Que la plantilla congelada esté justificada en un comentario y no en una tabla es el tipo de cosa
que esta campaña existe para cazar: una decisión de diseño razonable, heredada, que gobierna el modo
de fallo que la nota 36 midió, y que nadie ha falsado. Sea cual sea el signo, medirla produce
contenido.

**Sin corrección a notas anteriores.** Reordena lo ya medido, no lo contradice.
