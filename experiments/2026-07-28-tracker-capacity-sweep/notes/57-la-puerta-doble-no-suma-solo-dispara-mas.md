# La puerta doble no suma: sólo dispara más

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T10:35Z -> 2026-08-05T10:36Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de los JSON de la nota 51.
**Datos:** `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias pareadas de UAV123.
**Código:** `analysis/clamp_or.py`, pre-registro en
[`PREREG-la-puerta-doble.md`](PREREG-la-puerta-doble.md) (sellado 10:35Z).

**Toda la tabla de esta nota es DESCRIPTIVA: n = 10 secuencias**, por debajo del mínimo de 25.

## 1. Por qué existe esta tanda

El §8 de la nota 56 deja una sugerencia y se prohíbe a sí misma darla por buena: `rel` arregla justo
las dos secuencias donde el coseno crudo no recupera nada, así que los dos canales **parecen**
complementarios, y decirlo sin medirlo sería inventarse el resultado. Ésta es la medida, y es la
última tanda de la sesión.

## 2. Qué se midió y con qué comando

Puerta doble: **descarrilado si `conf_cos <= tau_crudo` o `rel <= tau_rel`**, con los dos umbrales
elegidos por separado dejando fuera la secuencia. Etiqueta, ventana de 30 y esquema de umbral son los
de las notas 54 a 56 y no se tocaron. Sólo entran fotogramas con **los dos** canales finitos, y el
control crudo se recalcula sobre ese mismo subconjunto para que el contraste sea pareado.

```
.venv-ft/bin/python analysis/clamp_or.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

El autocomprobante es el fuerte de esta tanda y pasa: en las 10 secuencias la disyunción **nunca**
baja la recuperación ni mejora la falsa alarma, que es lo único que puede hacer por construcción. Si
hubiera salido otra cosa, sería un fallo de código y no un resultado.

## 3. La tabla

Familia Holm de 2, pareada contra el crudo en el mismo subconjunto, n = 10:

| id | contraste | n | mediana | media | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **O1** | recuperación `or` − crudo | 10 | **+0.000** | +0.045 | 2.5e-01 | 2.5e-01 | **no cambia** |
| **O2** | falsa alarma `or` − crudo | 10 | **+0.019** | +0.032 | 1.6e-02 | 3.1e-02 | **no cambia** |

O2 es el caso raro del barrido: **q = 0.031, o sea el efecto es consistente**, y aun así el veredicto
es "no cambia" porque la regla congelada exige `abs(mediana) >= 0.05` para llamarlo otra cosa. Es un
empeoramiento pequeño y sistemático, y así hay que leerlo.

Los tres canales sobre las mismas 10 secuencias:

| canal | recuperación mediana / media | falsa alarma mediana / media | mal servidas |
| --- | --- | --- | --- |
| `conf_cos` crudo | 0.965 / 0.706 | 0.093 / 0.385 | 7/10 |
| `rel` | 0.326 / 0.399 | 0.146 / 0.156 | 7/10 |
| `or` | 0.965 / **0.751** | 0.181 / **0.416** | **7/10** |

| secuencia | rec crudo | fa crudo | rec `rel` | fa `rel` | rec `or` | fa `or` |
| --- | --- | --- | --- | --- | --- | --- |
| `bird1_3` | 1.000 | 0.979 | 0.264 | 0.309 | 1.000 | 0.979 |
| `group3_2` | 1.000 | 0.821 | 0.339 | 0.337 | 1.000 | 0.821 |
| `person10` | 0.312 | 0.016 | 0.312 | 0.036 | 0.312 | 0.038 |
| `person16` | 1.000 | 0.945 | 0.600 | 0.248 | 1.000 | 0.962 |
| `person19_1` | 1.000 | 0.036 | 0.667 | 0.042 | 1.000 | 0.052 |
| `person19_3` | 1.000 | 0.067 | 0.490 | 0.086 | 1.000 | 0.097 |
| `person7_1` | 0.082 | 0.001 | 0.292 | 0.022 | **0.303** | 0.022 |
| `uav1_1` | 0.069 | 0.120 | 0.207 | 0.188 | **0.241** | 0.232 |
| `uav1_3` | 0.930 | 0.829 | 0.211 | 0.162 | 0.930 | 0.829 |
| `uav6` | 0.667 | 0.032 | 0.606 | 0.129 | 0.727 | 0.129 |

## 4. El mecanismo: la complementariedad existe y es irrelevante

La sugerencia de la nota 56 **se confirma en las dos secuencias donde apuntaba**: `person7_1` sube de
0.082 a 0.303 de recuperación por 0.021 de falsa alarma, y `uav1_1` de 0.069 a 0.241 por 0.112. Ahí
los dos canales sí ven cosas distintas. En las otras ocho, `rel` no aporta ningún disparo que el
crudo no tuviera ya, y sí aporta falsas alarmas: la mediana de recuperación no se mueve un milímetro
(+0.000) y la de falsa alarma sube.

O sea, la complementariedad **existe y está mal repartida**: aparece justo donde el crudo ya era
inútil, y no aparece donde el crudo era bueno. Sumar canales con una disyunción no puede arreglar eso
porque una disyunción no elige, sólo añade. Lo que la tabla pide —y esta nota no mide— es un
**selector**, algo que decida por secuencia qué canal mirar, y eso es una cantidad que un sistema en
línea no tiene.

## 5. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| O1 positivo, **>= +0.05** | mediana **+0.000** (media +0.045): fallada en mediana, rozada en media |
| O2 sube, entre **+0.05 y +0.20** | **+0.019**: dirección acertada, magnitud fallada |
| las mal servidas **no bajan** de 6 | **7 de 10 en los tres canales**: acertada |
| la disyunción no puede bajar recuperación ni mejorar falsa alarma | el autocomprobante lo verifica en las 10 |

## 6. Cómo no sobreleer esta tabla

1. **n = 10, descriptiva entera.**
2. **Las columnas de crudo NO son las de las notas 55 ni 56.** Aquí sólo entran fotogramas con los
   dos canales finitos, y eso cambia mucho el crudo (falsa alarma media 0.241 en la nota 56 contra
   **0.385** aquí, porque los fotogramas de arranque que `rel` no puede puntuar eran fáciles para el
   crudo). Las tres notas sólo se comparan por sus contrastes pareados, nunca por sus medianas.
3. **O2 tiene q < 0.05 y el veredicto dice "no cambia".** Eso es la regla congelada haciendo su
   trabajo: significativo no es lo mismo que grande. Citar el q sin la mediana sería tergiversar.
4. **La etiqueta sigue usando GT**, como en las notas 54 a 56.
5. **No se probó la conjunción** (`y` en vez de `o`), que intercambiaría los dos efectos, ni ninguna
   combinación con peso. Sólo la disyunción, declarada en el §2.
6. UAV123, en diferido, sin lazo de control.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.**
- La conjunción, cualquier combinación continua, y cualquier selector por secuencia.
- Nada temporal ni con histéresis.
- Nada en CARLA ni en lazo cerrado.

## 8. Interpretación, marcada como interpretación

Lectura mía, y cierra el arco del clamp: la salvaguarda **no existe todavía como número**, y esta
nota descarta el último atajo barato que quedaba sobre la mesa. La señal está (nota 54, 0.963 de
AUC), el corte transfiere (nota 55, 0.300 a 0.318), el rendimiento no transfiere (nota 55, 6 de 12
mal servidas), normalizar cambia el problema en vez de resolverlo (nota 56) y sumar los dos canales
sólo dispara más (ésta). Cuatro notas y ninguna puerta.

Lo que yo escribiría en el informe: el clamp acota el peor caso de la caja, cuesta tres secuencias de
33 en diferido y **no viene con vigilancia**. Si alguien lo mete en CARLA, que lo meta sabiendo eso;
la alternativa —que la vigilancia salga de la propia física del lazo cerrado, donde hay odometría y
no sólo píxeles— es una idea que este barrido no puede medir porque corre sobre vídeo grabado.

**Sin corrección a notas anteriores.** Mide lo que el §8 de la nota 56 dejó propuesto, y sale en
contra: la complementariedad existe pero está donde no sirve.
