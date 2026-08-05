# El canal informa, la receta no le vale, y la orientación cambia de secuencia

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T09:29Z -> 2026-08-05T09:38Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de JSON ya commiteados.
**Datos:** `raw/asym-lt/` (33 de UAV123), `raw/tlp-presence27/` (27 de TLP).
**Código:** `analysis/geom_auc.py`, pre-registro en
[`PREREG-informa-el-canal-o-falla-la-receta.md`](PREREG-informa-el-canal-o-falla-la-receta.md)
(sellado 09:29Z).

## 1. Por qué existe esta tanda

Las notas 46 y 47 dieron negativo las dos, y el §5 de la 47 enseñó dos fotogramas donde el canal con
signo separa el ausente del presente con margen enorme. Eso sólo encaja si la pregunta eran dos:
**¿informa el canal?** (de canal, se contesta con AUC) y **¿sabe usarlo la receta de percentiles
10/95?** (de regla, ya contestada: no). Todo el arco desde la nota 43 las mezcla. Esta tanda las
separa y cuesta cero.

Decide el residuo del arco: si el canal informa y sólo falla el umbral, lo que queda abierto es
**probar otra forma de puerta**; si no informa, el arco cierra y la recomendación de la nota 46 —una
puerta sobre `z(conf_cos)`— se queda sin competencia.

## 2. Qué se midió y con qué comando

AUC de presencia por secuencia, `roc_auc(presente, canal)`, **sin umbrales, sin bandas y sin
abstención**, sobre exactamente los mismos fotogramas de las notas 46 y 47, para `conf`, `conf_cos`,
`deform` = `−|log(area/mediana de 30)|` y `g_sig` = `log(area/mediana de 30)`.

```
.venv-ft/bin/python analysis/geom_auc.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check
```

Los dos contrastes van sobre **`abs(auc − 0.5)`**, no sobre `auc`, porque 0.3 informa exactamente
igual que 0.7 con la orientación invertida. Eso quedó sellado en el §2 del pre-registro antes de ver
ningún número, y resulta que es la parte que más importa del resultado.

El autocomprobante del §5 pasa: `auc(conf)` mediano dentro de 0.02 de los 0.663 de la nota 31 §6 y
`auc(conf_cos)` dentro de 0.02 de los 0.781, `roc_auc` sintético 1.0 e invertido 0.0, y las dos
columnas sobre las mismas 27 secuencias.

## 3. La tabla

Mediana por columna del AUC de presencia por secuencia:

| brazo | conjunto | n | `conf` | `conf_cos` | `deform` | `g_sig` | `auc(g_sig) < 0.5` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `asym_b` | TLP | 27 | 0.663 | 0.780 | **0.806** | **0.455** | **17/27** |
| `asym_s` | TLP | 27 | 0.640 | 0.843 | 0.775 | 0.477 | 17/27 |
| `asym_b` | UAV123 | 33 | 0.713 | 0.709 | 0.716 | 0.417 | 20/33 |

Familia Holm de 2, pareada por secuencia, TLP `asym_b`, las dos sobre `abs(auc − 0.5)`:

| id | contraste | n | mediana | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- |
| **X1** | `abs(auc(g_sig)−0.5)` − `abs(auc(deform)−0.5)` | 27 | **−0.149** | 3.0e-05 | 3.0e-05 | **el valor absoluto informa más** |
| **X2** | `abs(auc(g_sig)−0.5)` contra 0 | 27 | **+0.096** | 1.5e-08 | 3.0e-08 | **el canal con signo informa** |

`abs(auc − 0.5)` mediano por canal en TLP `asym_b`: `conf` 0.181, `conf_cos` 0.325, `deform` 0.306,
`g_sig` 0.096.

Las 17 secuencias con `auc(g_sig) < 0.5`: Aquarium1, Bike, Billiards1, Billiards2, Boxing1, Boxing2,
CarChase2, CarChase3, DriftCar1, DriftCar2, Elephants, Jet1, Jet2, Jet3, Jet5, MotorcycleChase, Sam.

## 4. La respuesta a la pregunta que abría la tanda

**Las dos cosas son ciertas a la vez y ya no se contradicen.**

- **El canal con signo informa** (X2, +0.096, q 3.0e-08): no es ruido, y el §5 de la nota 47 lo veía
  bien en los dos fotogramas.
- **Informa mucho menos que el mismo canal sin signo** (X1, −0.149, q 3.0e-05): 0.096 contra 0.306 de
  `abs(auc − 0.5)`, o sea el valor absoluto **triplica** la información utilizable.
- Y el porqué está en la última columna: **en 17 de 27 secuencias el AUC del canal con signo cae por
  debajo de 0.5**, o sea la orientación **se invierte de una secuencia a otra**. En unas el fallo
  típico es hincharse y en otras colapsar. Un canal cuya dirección cambia de secuencia no puede
  alimentar un umbral global, y el valor absoluto es precisamente lo que lo arregla: convierte "se
  fue hacia arriba o hacia abajo" en "se fue".

Eso reconcilia las notas 43, 46, 47 y ésta sin tocar ninguna medida: la geometría lleva señal de
**anomalía**, no de **dirección**, y la dirección que sí existe fotograma a fotograma no es
consistente entre secuencias.

## 5. Estimación contra realidad

| predicción del §4 | realidad |
| --- | --- |
| X2 positivo, mediana entre **+0.08 y +0.18** | **+0.096**, dentro |
| X1 "intermedio" o "da igual el signo" | **−0.149**, fuera: el signo resta, y mucho |
| `auc(g_sig) < 0.5` en **8 a 16** de 27 | **17**, justo por encima del rango |
| `auc(conf_cos)` mediano **0.78 ± 0.02** | **0.780**, clavado |

La estimación del mecanismo (la orientación no es estable) la acerté casi exactamente; la de X1
falló porque supuse que perder la dirección cuesta información, y aquí **ganarla cuesta más**: con la
orientación repartida casi mitad y mitad, el canal firmado se cancela al agregar.

## 6. Cómo no sobreleer esta tabla

1. **El AUC no es una puerta.** Mide separabilidad con el umbral óptimo implícito, que no existe en
   despliegue. Un `deform` con `abs(auc−0.5)` 0.306 no contradice que su regla ganara sólo +0.002
   sobre el coseno (nota 46): el coseno ya se lleva esa información.
2. **X2 es un Wilcoxon de una muestra sobre un valor absoluto**, que es positivo por construcción;
   su p pequeña dice "no es cero", no "es grande". Lo que sostiene el veredicto es la **mediana**
   +0.096 contra el umbral +0.05 pre-registrado, no la p.
3. **Las 27 secuencias son las de siempre**, y `asym_s` y UAV123 son las mismas otra vez o casi
   (regla 3): van sin p.
4. **El conteo 17/27 no lleva intervalo.** Con 27 secuencias, "casi la mitad" y "17" son la misma
   afirmación; no se debe leer como una asimetría medida.
5. La columna `conf` en UAV123 (0.713) es más alta que en TLP (0.663) y eso **no** dice que el
   seguidor vaya mejor allí: son conjuntos distintos, con proporciones de ausencia distintas.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.** No produce ni consume píxeles nuevos: reordena números
  ya medidos sobre fotogramas ya inspeccionados en las notas 46 y 47.
- Ninguna forma alternativa de puerta: no se ha probado un umbral por secuencia, ni una banda de dos
  colas sobre `g_sig`, ni un clasificador. Esta tanda dice que **hay margen**, no que se pueda cobrar.
- Nada sobre acierto de caja; todo sigue siendo presencia.
- Ningún coste en milisegundos.

## 8. Interpretación, marcada como interpretación

Lectura mía: el arco tiene un techo estructural y ya se ve dónde. `conf_cos` da 0.325 de
`abs(auc−0.5)` y el canal geométrico sin signo 0.306, pero cuando se convierten en reglas con la
receta 10/95 la ganancia conjunta sobre el coseno solo es +0.002. **La pérdida no está en los
canales, está en la envoltura**, y el conteo 17/27 dice por qué al menos en el canal firmado: una
constante global para una magnitud cuya orientación depende de la secuencia.

Lo desplegable no cambia: puerta sobre `z(conf_cos)`, como recomienda la nota 46. Lo que cambia es el
residuo. Ya no es "más canales" —tres medidos, ninguno cobra— sino **"otra forma de puerta"**, y el
candidato barato que estos números señalan es un umbral **relativo a la propia secuencia** (por
ejemplo sobre los primeros N fotogramas de cada clip) en vez de una constante global. Eso, ojo, ya no
es reanálisis: cambiaría lo que el seguidor tiene que mantener en vuelo, y habría que preguntarse si
cabe en el dispositivo.

**Sin corrección a notas anteriores.** Esta nota no invalida ninguna medida previa; explica por qué
las de las notas 46 y 47 salieron como salieron sin contradecir el §5 de la 47.
