# Pre-registro: ¿qué mira la caja cuando puntúa alto y el objetivo no está?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:08Z (Madrid), antes de escribir `analysis/absent_high.py`. Sello corregido:
ver la nota 36 §2.
**Estado:** CORRIDO. Resultados en el §9.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

El §8 de la nota 34 cierra el arco de la puerta con una afirmación que está marcada como
interpretación y **no está medida**:

> "Que `acc_abs` se derrumbe tan de golpe al bajar el umbral dice que las puntuaciones de los
> fotogramas ausentes se apilan justo debajo del percentil 95 en vez de repartirse — el pico de
> respuesta sigue siendo alto cuando el objetivo no está. Eso es una propiedad de la señal, no de la
> puerta."

Las tres notas anteriores agotaron lo que se puede hacer moviendo umbrales. Si el problema es de la
señal, la pregunta siguiente no es dónde cortar sino **qué está puntuando alto**. Los JSON llevan
`box` en cada fotograma, así que se puede contestar sin volver al dispositivo.

Dos explicaciones compiten para un fotograma ausente con `conf` alta:

- **Anclaje.** La caja se queda aparcada donde se vio el objetivo por última vez y el pico es alto
  porque está casando el fondo o el contexto de esa zona. La caja **no se mueve**.
- **Deriva a distractor.** La caja se ha ido a otro objeto que sí casa con la plantilla. La caja
  **se ha alejado**.

Las dos tienen la misma consecuencia para la puerta —un falso "presente"— y arreglos opuestos: contra
el anclaje sirve un término de novedad o de movimiento; contra la deriva sirve una restricción de
desplazamiento o un re-anclaje. Distinguirlas es lo que decide cuál es la palanca siguiente.

## 2. Diseño

Un canal, `conf`; un brazo, `asym_b`; los umbrales **desplegados** (`tau_lo` 0.3920, `tau_hi`
0.7293), que son los que definen "alta" y "baja". Las 27 secuencias de TLP y las 33 de UAV123 con
hueco, las dos, porque la pregunta es sobre la señal y no sobre el traspaso entre conjuntos.

Sólo entran **fotogramas ausentes**. Para cada uno se mide el **desplazamiento** de su caja respecto
a la caja del último fotograma **presente** anterior, en unidades de la diagonal de esa última caja
presente:

    d = ||centro(box_t) - centro(box_ultimo_presente)|| / diagonal(box_ultimo_presente)

Normalizar por la diagonal es lo que hace comparables secuencias con objetivos de tamaños muy
distintos, que en TLP van de un avión lejano a una persona en primer plano. Los fotogramas ausentes
anteriores al primer presente no tienen referencia y se descartan.

Dos grupos dentro de cada secuencia:

- **ALTA**: fotogramas ausentes con `conf > tau_hi` — los que engañan a la puerta.
- **BAJA**: fotogramas ausentes con `conf < tau_lo` — los que la puerta acierta.

Una secuencia necesita al menos **3 fotogramas de cada grupo** para entrar; con menos, la mediana por
secuencia no significa nada. Las que no lleguen se declaran por nombre.

## 3. Métricas

Por secuencia: la **mediana de `d`** dentro de cada grupo. El contraste es sobre esas medianas,
pareado por secuencia.

Descriptivo, sin p: la mediana global de `d` en cada grupo, y el número de secuencias descartadas por
el mínimo de 3.

## 4. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo sobre las diferencias por secuencia. Nunca
diferencia de medianas.

| id | contraste | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **W1** | `d` ALTA − `d` BAJA | TLP | mediana pareada **<= −0.5** diagonales y gana **>= 19** de las que entren y q < 0.05 -> **"anclaje"**; mediana **>= +0.5** y las mismas condiciones -> **"deriva a distractor"**; `abs(mediana) < 0.5` -> **"el desplazamiento no distingue"** |
| **W2** | `d` ALTA − `d` BAJA | UAV123 | mismo umbral. Está para ver si el mecanismo es el mismo en los dos conjuntos, no para replicar |

**Familia Holm de 2: W1 y W2.** Nada más lleva p.

El umbral de media diagonal no es arbitrario: por debajo de media diagonal las dos cajas se solapan,
así que "se ha ido a otro sitio" y "sigue donde estaba" no serían distinguibles.

## 5. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: W1 sale "anclaje"**, con una mediana pareada entre −1 y −3 diagonales.
  Razón: el §8 de la nota 34 apuesta por que el pico alto viene de casar el fondo, y un tracker de
  ventana que pierde el objetivo tiende a quedarse donde estaba porque la ventana de búsqueda va
  centrada en la última posición.
- `d` mediano del grupo BAJA: **2-6 diagonales**. Sin nada que casar, la caja se va.
- `d` mediano del grupo ALTA: **por debajo de 1**.
- Secuencias que no lleguen al mínimo de 3 por grupo: **entre 2 y 6** de las 27. Si son muchas más,
  la celda cae por debajo de 25 y pasa a descriptiva, como en las notas 33 y 34.
- Si W1 sale "deriva a distractor", el §8 de la nota 34 estaba equivocado y la nota lo dirá con esas
  palabras.

## 6. Autocomprobante

`analysis/absent_high.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- Sobre TLP con los umbrales desplegados: fracción mediana por debajo de `tau_lo` **0.114** y por
  encima de `tau_hi` **0.143**, las de la nota 31 §7 y del autocomprobante de la nota 32.
- `d` = 0 exactamente para un fotograma ausente cuya caja coincida con la del último presente
  (comprobación aritmética sobre un caso sintético, no sobre los datos).

## 7. Verificación visual

Aquí **sí la hay, y es obligatoria**: la afirmación "la caja se queda aparcada en el fondo" es una
afirmación sobre píxeles y no se puede sostener con una tabla. Después de la tabla y **sin cambiar
nada de ella**, se abre con `analysis/peek.py` un fotograma ausente del grupo ALTA de una secuencia
elegida por la regla siguiente, fijada aquí: **la secuencia con la mediana de `d` más baja del grupo
ALTA**, y dentro de ella **el fotograma ausente de `conf` más alta**. Si la imagen contradice a la
tabla, manda la nota y se dice.

Si por lo que sea no se puede producir la imagen, la nota dirá "no se pudo verificar, sin fotograma"
y la lectura del mecanismo queda como hipótesis, no como medida.

## 8. Reglas de veredicto

1. Los umbrales del §2 y del §4 son los del código, y el código se sella con este documento. Prosa
   contra código discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van seis
   en el barrido (notas 29, 30, 31 y dos en la 32); la séptima también.
2. Ninguna secuencia se retira después de ver su número. Las que no lleguen al mínimo de 3 por grupo
   se declaran **por nombre** y n baja para esa celda.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
4. El mínimo de 3 fotogramas por grupo y el umbral de media diagonal no se mueven.
5. No se tocan `presence.py`, `presence_band.py`, `gate_transfer.py`, `abstention.py` ni
   `tau_hi_sweep.py`.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 9. Resultados (TBD)

| id | contraste | conjunto | n | mediana pareada | gana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| W1 | `d` ALTA − BAJA | TLP | 15 | −0.210 | 12/15 | 4.3e-02 | el desplazamiento no distingue |
| W2 | `d` ALTA − BAJA | UAV123 | 10 | −0.013 | 5/10 | 1.0 | el desplazamiento no distingue |

Las dos celdas caen muy por debajo del mínimo de 25 y por la regla 3 del §8 son **descriptivas**: 12
secuencias de TLP y 23 de UAV123 no llegan a 3 fotogramas en algún grupo, contra las 2-6 estimadas.
La verificación visual del §7 **contradice la lectura de la tabla** y manda ella. Lectura completa en
[`35-mirar-la-imagen-tumba-la-metrica.md`](35-mirar-la-imagen-tumba-la-metrica.md).
