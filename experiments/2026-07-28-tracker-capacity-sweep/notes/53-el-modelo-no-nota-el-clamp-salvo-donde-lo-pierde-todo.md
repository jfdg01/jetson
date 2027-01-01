# El modelo no nota el clamp, salvo donde lo pierde todo

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T10:23Z -> 2026-08-05T10:27Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de los JSON de la nota 51.
**Datos:** `raw/asym-clamp33/` y `raw/asym-lt/`, las mismas 33 secuencias pareadas de UAV123.
**Código:** `analysis/clamp_model.py`, pre-registro en
[`PREREG-el-clamp-visto-por-el-modelo.md`](PREREG-el-clamp-visto-por-el-modelo.md) (sellado 10:23Z).

## 1. Por qué existe esta tanda

Las notas 51 y 52 miraron el clamp por sus salidas: la caja y la geometría como canal, nulo en las
dos. Ninguna miró **lo que el modelo ve**, que es donde el clamp actúa de verdad: la caja acotada se
escribe en `self.t.state`, así que la ventana del fotograma siguiente sale de una caja distinta en
el 14-17% de los fotogramas. `conf` y `conf_cos` son el único registro de lo que el modelo encontró
en esa ventana. Es la pregunta que el §7 de la nota 52 dejó escrita como no medida.

## 2. Qué se midió y con qué comando

Dos canales que el dispositivo ya escribe en cada fila, sin recomputar nada: **`conf`** (pico del
mapa de respuesta) y **`conf_cos`** (NCC contra la plantilla del fotograma 0). Dos medidas por canal
y secuencia, **sin bandas y sin ajuste** por la misma razón que en la nota 52 (`asym_clamp` sólo
existe en UAV123): `auc_pres` contra la verdad de presencia, y **nivel mediano en fotogramas
presentes**.

```
.venv-ft/bin/python analysis/clamp_model.py --clamp raw/asym-clamp33 --base raw/asym-lt --self-check
```

El autocomprobante pasa: `auc_pres` da 1.0, 0.0 y 0.5 en los tres casos a mano, el mismo brazo contra
sí mismo da diferencia cero, y las 33 secuencias tienen nivel de `conf` en presentes.

## 3. La tabla

| brazo | canal | n | `auc_pres` | nivel en presentes |
| --- | --- | --- | --- | --- |
| `asym_b` | `conf_cos` | 33 | 0.714 | 0.277 |
| `asym_b` | `conf` | 33 | 0.711 | 0.543 |
| `asym_clamp` | `conf_cos` | 33 | 0.721 | 0.243 |
| `asym_clamp` | `conf` | 33 | 0.625 | 0.525 |

Familia Holm de 2, pareada por secuencia, n = 33:

| id | contraste | n | gana | mediana | media | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **H1** | `auc_pres(conf_cos)` clamp − base | 33 | 13/33 | **−0.001** | −0.021 | 3.1e-01 | 6.2e-01 | **el clamp no cambia el coseno como canal** |
| **H2** | `auc_pres(conf)` clamp − base | 33 | 16/33 | **+0.000** | −0.032 | 5.6e-01 | 6.2e-01 | **el clamp no cambia el pico como canal** |

Nivel en presentes, diferencia pareada (descriptivo, sin corrección):

| canal | mediana | media | sube en |
| --- | --- | --- | --- |
| `conf_cos` | **+0.0000** | −0.0098 | 14/33 |
| `conf` | **+0.0000** | −0.0178 | 15/33 |

Las tres secuencias que la nota 51 mide hundidas en AUC de caja:

| secuencia | `conf_cos` auc (nivel) | `conf` auc (nivel) |
| --- | --- | --- |
| `person19_3` | 0.660 -> 0.443 (**0.520 -> 0.058**) | 0.566 -> 0.302 (0.567 -> 0.447) |
| `group3_2` | 0.577 -> 0.620 (0.159 -> 0.180) | 0.753 -> 0.552 (0.524 -> 0.389) |
| `uav2` | 0.634 -> 0.687 (0.614 -> 0.547) | 0.474 -> 0.228 (0.518 -> 0.326) |

## 4. El mecanismo: inerte en conjunto, catastrófico en tres sitios

La mediana pareada del nivel de los dos canales es **exactamente 0.0000**, y sube en 14 y 15 de 33.
Es decir: en la mitad larga de las secuencias el clamp **no cambia nada de lo que el modelo ve**, ni
para bien ni para mal, pese a morder el 14-17% de los fotogramas. Recortar el lado a 2x no reencuadra
la ventana, la recorta; y una ventana recortada sobre un objetivo que el seguidor todavía tiene sigue
conteniendo al objetivo.

Donde el efecto existe es en la cola, y ahí es enorme. `person19_3`: el nivel de `conf_cos` en
fotogramas presentes pasa de **0.520 a 0.058**. Eso no es un encuadre peor, es el modelo mirando otra
cosa — y coincide con la imagen del §5 de la nota 51, donde en el fotograma 1047 la caja con clamp
está en la esquina del fotograma y la libre sobre la persona. Los tres canales de esa secuencia caen
a la vez (`conf_cos` auc 0.660 a 0.443, `conf` 0.566 a 0.302), que es la firma de una pérdida, no la
de un recorte.

O sea, el patrón de las tres notas es el mismo visto desde tres sitios: **el clamp o no hace nada, o
descarrila la secuencia entera.** No hay término medio en estos datos.

## 5. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| H1 y H2 nulos en mediana (`abs` < 0.015) | **−0.001** y **+0.000**: acertada |
| nivel de `conf` en presentes NO sube, diferencia pareada entre −0.02 y +0.01 | **+0.0000** de mediana, −0.0178 de media: acertada |
| nivel absoluto de `conf` mediano en presentes **0.5 a 0.8** | **0.543** y **0.525**: acertada |

Es la segunda predicción del arco que sale entera (la otra fue la de la nota 50), y por la misma
razón: se escribió **después** de que dos tandas anteriores midieran nulos sobre los mismos datos.
Predecir bien aquí tiene poco mérito y hay que decirlo así.

## 6. Cómo no sobreleer esta tabla

1. **"No cambia" es un nulo acotado**, no equivalencia. Con n 33, medias de −0.02 y −0.03 y esta
   dispersión, un efecto pequeño no se distingue de cero.
2. **Las medianas por brazo de la primera tabla no son el contraste.** `auc_pres(conf)` cae de 0.711
   a 0.625 entre brazos y el contraste pareado es +0.000: son cosas distintas y comparar las dos
   medianas es el error que `aggregate.paired` existe para evitar.
3. **Los tres descriptivos por secuencia se eligieron por su AUC de caja**, medido en la nota 51. Son
   la cola de otra medida, así que van sin p y no se generalizan.
4. **`conf` y `conf_cos` salen del dispositivo**, con sus propias lagunas de filas (`conf_frames` no
   siempre iguala a `frames`). Aquí se usan tal cual, sin rellenar.
5. **UAV123 y sólo estos dos brazos.** No hay réplica en TLP ni en `asym_s`.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.** Canales ya escritos por el dispositivo; la única imagen
  del arco del clamp es la del §5 de la nota 51, ya abierta e interpretada allí.
- Nada de la ventana en sí: se infiere de la caja, no se registró su tamaño por fotograma.
- Ninguna banda ni puerta sobre estos canales con clamp.
- Nada en CARLA ni en lazo cerrado.

## 8. Interpretación, marcada como interpretación

Lectura mía, cerrando el arco de tres notas sobre el clamp: **el brazo es barato y raro**. Barato
porque no cuesta milisegundos (+0.1%), no cuesta canal de presencia (nota 52) y no cambia lo que el
modelo ve en la mitad larga de las secuencias (ésta). Raro porque su efecto no se reparte: se
concentra en tres secuencias de 33 y ahí es terminal.

Para la Parte VI eso es una recomendación con forma concreta: si el clamp entra, entra **con una
salvaguarda que detecte el descarrilamiento**, no solo. Y los canales para detectarlo ya están
medidos y siguen funcionando con el clamp puesto — `conf_cos` cae de 0.520 a 0.058 en la secuencia
descarrilada, que es exactamente la señal que una puerta de presencia leería. Lo que no puedo decir
con estos datos es si el clamp **causa** esos descarrilamientos o si sólo cambia cuáles son las
secuencias que descarrilan; para eso hace falta la medida en lazo cerrado, que sigue sin hacerse.

**Sin corrección a notas anteriores.** Completa las notas 51 y 52 sin contradecir ninguna medida.
