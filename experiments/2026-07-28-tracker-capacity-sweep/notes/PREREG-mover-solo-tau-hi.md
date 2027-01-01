# Pre-registro: ensanchar la cobertura moviendo sólo `tau_hi`

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:05Z (Madrid), antes de escribir `analysis/tau_hi_sweep.py`.
**Estado:** CORRIDO. Resultados en el §9.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 33 §10 deja escrita, marcada como interpretación, la palanca siguiente:

> "Si hay una puerta mejor, no es 'un umbral en vez de dos'. Sería una que mantenga la asimetría —dos
> umbrales, con el bajo protegido— y sólo mueva el alto hacia dentro, es decir la que gaste la
> anchura sólo del lado presente."

Esta tanda la mide. Las dos notas anteriores dejaron el diagnóstico cerrado por los dos lados:

- la banda desplegada abstiene en el 69% de los fotogramas, y eso viene de la receta 10/95, no del
  canal ni del traspaso entre conjuntos (nota 32 §4);
- pero la colocación asimétrica de esa receta es la que sostiene la exactitud sobre la clase
  ausente: sustituirla por un umbral único cuesta 43 puntos de `acc_abs` (nota 33 §5).

Las dos cosas juntas dicen dónde está la anchura desaprovechada: **en el lado presente**. `tau_hi`
está en el percentil 95 de los ausentes, que es una exigencia de evidencia muy fuerte para declarar
"presente". Bajarlo ensancha la cobertura sin tocar `tau_lo`, que es el umbral que protege la
declaración de pérdida y el que la nota 33 midió que hay que dejar quieto.

## 2. Diseño

Un canal, `conf`, el desplegado. Un brazo, `asym_b`. Calibración sobre las 33 secuencias de UAV123
con hueco (`raw/asym-lt`), evaluación **congelada** sobre las 27 de TLP (`raw/tlp-presence27`).

| id | regla | cómo se ajusta |
| --- | --- | --- |
| **R0** | banda desplegada, control | `tau_lo` = percentil 10 de los presentes, `tau_hi` = percentil 95 de los ausentes |
| **R3** | `tau_lo` intacto, `tau_hi` hacia dentro | `tau_lo` **idéntico** al de R0. `tau_hi` = el valor **más bajo** entre los percentiles de los ausentes de 50 a 95 en pasos de 5 que mantenga `acc_abs >= 0.85` **dentro de muestra**, sobre UAV123 |

El criterio de selección de `tau_hi` se calcula **sólo sobre UAV123** y se congela antes de mirar
TLP. Es una regla, no un barrido de resultados: la rejilla, el paso, la dirección de la búsqueda y el
suelo de 0.85 quedan fijados aquí.

El suelo 0.85 no es arbitrario: es el `acc_abs` que la nota 33 §4 midió para R0 sobre TLP (0.856).
La regla es "ensancha todo lo que puedas sin bajar de lo que ya tenías".

Si ningún percentil de la rejilla cumple el suelo, R3 **no existe** y la tanda se reporta como eso:
no se baja el suelo a posteriori.

## 3. Métricas

Las mismas tres de la nota 33, por secuencia de TLP: `decidido`, `acc_bal` sobre los decididos, y
`acc_abs` sobre los ausentes decididos. NaN y no cero cuando una clase no recibe ninguna decisión.

## 4. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo sobre las diferencias por secuencia. Nunca
diferencia de medianas.

| id | contraste | métrica | umbral del veredicto |
| --- | --- | --- | --- |
| **V1** | R3 − R0 | `decidido` | mediana pareada **>= +0.10** y gana **>= 19/27** y q < 0.05 -> "ensancha"; si `abs(mediana) <= 0.03` -> "no ensancha"; en medio -> "intermedio" |
| **V2** | R3 − R0 | `acc_abs` | **nulo acotado**: mediana **>= −0.05** -> "sin coste en la clase ausente"; por debajo -> "ensancha pagando la clase ausente" |

**Familia Holm de 2: V1 y V2.** Nada más lleva p.

V2 está escrito como nulo acotado a propósito, igual que T2 en la nota 32. Un "no es peor" con n < 30
no prueba equivalencia y la nota lo dirá con esas palabras.

**Descriptivo, sin p:** `acc_bal` de las dos reglas, y la tabla completa de la rejilla dentro de
muestra (percentil -> `tau_hi` -> `decidido` -> `acc_abs` sobre UAV123). Esa tabla es el registro de
por qué salió el percentil que salió.

## 5. Estimaciones, etiquetadas como estimaciones

- El percentil que gana la rejilla: **75 u 80**. Por debajo de 75 espero que `acc_abs` caiga del
  suelo.
- `decidido` de R3 sobre TLP: **0.45-0.60**, contra 0.312 de R0.
- `acc_abs` de R3 sobre TLP: **0.78-0.86**. Aquí está el riesgo: el suelo se impone **dentro de
  muestra**, y nada garantiza que aguante fuera. Si se rompe, la lectura es que el criterio no
  traspasa, que es exactamente lo que hay que saber antes de desplegarlo.
- **Predicción arriesgada:** V1 positivo y V2 dentro del nulo acotado. Es decir, que se puede
  comprar cobertura barata por el lado presente. Si V2 falla, la asimetría de la receta 10/95 estaba
  haciendo más trabajo del que la nota 33 le atribuyó y hay que decirlo.

## 6. Autocomprobante

`analysis/tau_hi_sweep.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123.
- R0 sobre TLP: `decidido` mediano **0.312**, `acc_bal` mediano **0.668**, `acc_abs` mediano
  **0.856**, los tres a tres decimales. Son los de la nota 33 §4.
- El percentil 95 de la rejilla reproduce exactamente el `tau_hi` de R0 (0.7302).

## 7. Verificación visual

**Ninguna.** No renderiza, no simula y no dibuja nada. La nota llevará la frase obligatoria "sin
verificación visual de esta tanda".

## 8. Reglas de veredicto

1. Los umbrales del §4 y la rejilla del §2 son los del código, y el código se sella con este
   documento. Prosa contra código discrepante es **fallo de proceso: se anota, no se resuelve a
   posteriori**. Van seis en el barrido (notas 29, 30, 31 y dos en la 32); la séptima también.
2. Ninguna secuencia se retira después de ver su número. Las de métrica NaN se declaran **por
   nombre** y n baja sólo para esa celda.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice, como pasó con
   las dos de la nota 33.
4. El suelo de `acc_abs` es 0.85 y no se mueve. Si la rejilla queda vacía, se reporta vacía.
5. No se tocan `presence.py`, `presence_band.py`, `gate_transfer.py` ni `abstention.py`. Lo que haga
   falta se importa o se escribe en el fichero nuevo.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 9. Resultados (TBD)

| id | contraste | métrica | n | mediana pareada | gana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V1 | R3 − R0 | `decidido` | 27 | +0.000 | 0/27 | 1.0 | no ensancha |
| V2 | R3 − R0 | `acc_abs` | 26 | +0.000 | 0/26 | 1.0 | sin coste en la clase ausente |

La regla del §2 **selecciona el percentil 95**, que es el desplegado, así que R3 sale idéntica a R0 y
los dos contrastes son degenerados: no informan de nada. Lo que informa es la rejilla dentro de
muestra. La predicción arriesgada del §5 (percentil 75 u 80) falla. Lectura completa en
[`34-el-umbral-alto-esta-al-borde-de-un-acantilado.md`](34-el-umbral-alto-esta-al-borde-de-un-acantilado.md).
