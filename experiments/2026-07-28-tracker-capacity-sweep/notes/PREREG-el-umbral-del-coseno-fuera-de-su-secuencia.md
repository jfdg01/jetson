# Pre-registro: ¿aguanta un umbral fijo del coseno fuera de la secuencia donde se eligió?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T10:30Z (Madrid), antes de escribir `analysis/clamp_gate.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de los JSON de la nota 51.

## 1. Por qué existe

La nota 54 mide que `conf_cos` separa el descarrilamiento del clamp con 0.963 de AUC, y su §6 avisa
de lo que eso **no** es: `auc_pres` es orden, no dice dónde cortar, y las notas 49 y 52 ya midieron
lo caro que sale confundir las dos cosas. Una salvaguarda real necesita **un número**, y necesita que
ese número valga en una secuencia que no se usó para elegirlo.

## 2. Qué se mide

`analysis/clamp_gate.py` sobre las mismas 33 secuencias y la **misma etiqueta congelada de la nota
54** (descarrilado = `IoU(clamp) < 0.1` y `IoU(base) >= 0.5`; sano = `IoU(clamp) >= 0.5`; banda
intermedia descartada).

**Umbral elegido dejando fuera la secuencia**: para cada secuencia con 5+5, el umbral sale de
maximizar la exactitud balanceada sobre **las otras** secuencias etiquetadas, y se evalúa **sólo**
sobre la que se dejó fuera. Ninguna secuencia ve su propio umbral. Es la única forma honesta de
poner un número aquí, porque `asym_clamp` sólo existe en UAV123.

Métricas por secuencia dejada fuera: **recuperación** (fracción de descarrilados con
`conf_cos <= umbral`) y **falsa alarma** (fracción de sanos con `conf_cos <= umbral`).

```
.venv-ft/bin/python analysis/clamp_gate.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: U1 y U2.** Una muestra, Wilcoxon, n = secuencias con 5+5 (12 en la nota 54).

| id | medida | umbral del veredicto |
| --- | --- | --- |
| **U1** | recuperación fuera de muestra | mediana **>= 0.80** con q < 0.05 -> **"la puerta coge el descarrilamiento fuera de su secuencia"**; entre 0.50 y 0.80 -> **"lo coge a medias"**; `<= 0.50` -> **"la puerta no transfiere"** |
| **U2** | falsa alarma fuera de muestra | mediana **<= 0.10** con q < 0.05 -> **"la puerta no molesta"**; entre 0.10 y 0.30 -> **"molesta a medias"**; `>= 0.30` -> **"la puerta es inusable"** |

Descriptivo y sin p: dispersión de los umbrales elegidos (mínimo, mediana, máximo), y las secuencias
donde la recuperación cae por debajo de 0.5 o la falsa alarma pasa de 0.3.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: U1 >= 0.80 y U2 <= 0.10**, y los umbrales elegidos se agrupan **entre 0.15
  y 0.35**. Razón: los niveles medianos de la nota 54 (0.645 sano contra 0.104 descarrilado) dejan un
  hueco ancho, y un hueco ancho es lo que hace que un umbral transfiera.
- **n = 12, por debajo de 25: toda la tabla será descriptiva** y se dirá en la cabecera de la nota.
- Riesgo real: la dispersión de umbrales. Si van de 0.05 a 0.6, la mediana de recuperación puede
  seguir alta y la puerta no ser desplegable, y eso hay que decirlo aunque U1 salga bien.

## 5. Autocomprobante

- Sobre datos a mano con separación perfecta, el umbral dejado fuera da recuperación 1.0 y falsa
  alarma 0.0.
- El reparto de etiquetas coincide **exactamente** con el de la nota 54: 19 745 sanos y 2 123
  descarrilados.

## 6. Verificación visual

**No aplica y se dirá en la nota:** no hay píxeles nuevos.

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van **catorce** en el
   barrido: el decimocuarto es de esta sesión, a las 10:28 un `git commit -am` metió en el índice las
   55 líneas del autor en `runners/carla_debug_ui.py`; se deshizo con `reset --soft` en el momento y
   el fichero sigue sin commitear, pero la regla se rompió y queda anotado.
2. **La etiqueta no se toca**: es la de la nota 54, con sus 0.1 y 0.5.
3. Ninguna secuencia ve su propio umbral. Si eso deja una celda vacía, se dice.
4. n < 25 -> toda la tabla es descriptiva y se dice en la cabecera.
5. Los ledgers del proyecto y `proof/` no se tocan.
6. Si no cierra antes de las 11:00 de Madrid, se documenta el estado real y no se rellena ninguna
   tabla con números a medias.

## 8. Resultados

| id | medida | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- |
| U1 | recuperación fuera de muestra | 12 | **0.981** | 8.4e-01 | lo coge a medias |
| U2 | falsa alarma fuera de muestra | 12 | **0.050** | 8.5e-01 | molesta a medias |

Las dos medianas caen del lado bueno de los umbrales, pero sin q < 0.05 el veredicto es el
intermedio. Umbrales elegidos 0.300 a 0.318 (predicho 0.15 a 0.35); el riesgo que predije —dispersión
del umbral— no ocurrió, y el que sí ocurrió fue la varianza del rendimiento. **n = 12 < 25:
descriptiva entera.** Lectura completa en
[`55-el-umbral-transfiere-el-rendimiento-no.md`](55-el-umbral-transfiere-el-rendimiento-no.md).
