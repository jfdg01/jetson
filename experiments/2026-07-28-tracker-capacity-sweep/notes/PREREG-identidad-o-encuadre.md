# Pre-registro: el fuera-de-objetivo, ¿es identidad o es encuadre? Y la otra mitad del marcador

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:34Z (Madrid), antes de escribir `analysis/miss_kind.py`.
**Estado:** CORRIDO. W1 **fallida** por el autocomprobante del §6. Resultados en el §9.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 38 midió que el 25.0% de los aciertos de TLP tienen la caja fuera del objetivo, y su §7 dejó
dos agujeros nombrados y sin medir:

1. **La descomposición de ese 25%.** La verificación visual encontró dos casos de naturaleza distinta:
   `KinBall1` f2803, con `iou_gt` 0.000 y la caja sobre **otro jugador** —deriva de identidad—, y `Sam`
   f2178, con `iou_gt` 0.138 y la caja sobre **la persona correcta** pero de cuerpo entero contra una
   anotación de torso —fallo de encuadre—. Dos imágenes no son una proporción. Y la proporción decide
   si la única vía que queda viva (apariencia contra la última caja presente, la del §9 de la nota 36)
   ataca algo real o persigue un artefacto de convención de anotación.
2. **La otra mitad del marcador**: los fotogramas presentes que la puerta llama AUSENTE y que hoy
   cuentan como fallo. Si muchos de ellos llevan una caja perfectamente sobre el objetivo, el marcador
   también se equivoca en la dirección contraria y el coste que el arco ha atribuido a la puerta está
   inflado por los dos lados.

Ninguna de las dos necesita dispositivo: la verdad fundamental y los `box` ya están en el repositorio.

## 2. Qué se mide

Un brazo, `asym_b`; un canal, `conf`; la banda reajustada sobre UAV123 (0.3964 / 0.7302), la misma de
las notas 33, 37 y 38. Los dos conjuntos, TLP con p y UAV123 descriptivo.

Sólo entran fotogramas **presentes con caja**. Para cada uno, además del `iou_gt` de la nota 38:

- **`d`** = distancia entre el centro de la caja del seguidor y el de la verdad fundamental, dividida
  por la **diagonal de la caja de la verdad fundamental**. Normalizar por el objeto y no por el
  fotograma es lo que hace comparables una avioneta lejana y un bailarín en primer plano.
- **`escala`** = área de la caja del seguidor entre área de la verdad fundamental. Descriptivo.

Y la clasificación de los fotogramas **fuera de objetivo** (`iou_gt < 0.5`), congelada aquí:

| clase | criterio | qué significa |
| --- | --- | --- |
| **ENCUADRE** | `d <= 0.5` | el seguidor está encima del objeto correcto y falla de tamaño o de recorte |
| **IDENTIDAD** | `d > 0.5` | el centro de la caja está a más de media diagonal del objeto: está mirando otra cosa |

Medio diagonal es el corte y no se mueve. Es el mismo orden de magnitud que el 0.5 de IoU y no se
prueba ningún otro valor: la nota 34 §4 midió lo fácil que es elegir un corte mirando el resultado.

Dos poblaciones, las dos sobre fotogramas presentes que la banda **decide**:

- **ACIERTO-HOY**: los que la puerta llama PRESENTE (`conf > tau_hi`). Los de la nota 38.
- **FALLO-HOY**: los que la puerta llama AUSENTE (`conf < tau_lo`). Hoy cuentan como fallo.

## 3. Métricas

Por secuencia:

- **`identidad`** = proporción de los fotogramas ACIERTO-HOY **fuera de objetivo** que son IDENTIDAD.
- **`en_objetivo_fallo`** = proporción de los fotogramas FALLO-HOY que tienen `iou_gt >= 0.5`.

Mínimo **5** fotogramas de la población correspondiente por secuencia; las que no lleguen se declaran
por nombre. Descriptivo y sin p: `d` mediano y `escala` mediana por clase, y los conteos agregados.

## 4. Hipótesis, umbrales y familia

| id | pregunta | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **W1** | ¿es `identidad` mayor que 0.5 en la secuencia? | TLP | sí en **>= 19** de las que entren y binomial de dos colas contra p = 0.5 con q < 0.05 -> **"el fuera-de-objetivo es deriva"**; sí en <= 8 -> **"el fuera-de-objetivo es encuadre"**; en medio -> "intermedio" |
| **W2** | ¿es `en_objetivo_fallo` mayor que 0.5 en la secuencia? | TLP | sí en **>= 19** con q < 0.05 -> **"el marcador también castiga cajas buenas"**; sí en <= 8 -> **"lo que la puerta descarta estaba mal de todos modos"**; en medio -> "intermedio" |

**Familia Holm de 2: W1 y W2.** UAV123 va con las mismas columnas y **sin p**.

W1 decide si la vía de apariencia sigue viva; W2 dice si el marcador se equivoca en las dos
direcciones o sólo en una. Son preguntas independientes sobre poblaciones disjuntas de fotogramas.

## 5. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: W1 sale "intermedio" con `identidad` mediano entre 0.45 y 0.75, y W2 sale
  "lo que la puerta descarta estaba mal de todos modos" con `en_objetivo_fallo` mediano entre 0.10 y
  0.35.** Es decir: el 25% de la nota 38 se reparte más o menos a medias, y la puerta descarta sobre
  todo cajas que ya estaban mal.
- `d` mediano de la clase IDENTIDAD: **1.5 a 6** diagonales. `escala` mediana de ENCUADRE: **1.5 a
  4**, por el patrón cuerpo-entero-contra-torso de `Sam`.
- Secuencias que no lleguen a los mínimos: **4 a 12** de las 27 para W1 (hacen falta 5 fotogramas
  fuera de objetivo, y hay secuencias casi perfectas) y **0 a 4** para W2. La estimación de la nota 38
  falló por sobrada (0 contra 3-8); ésta se reajusta hacia abajo sólo en W2, donde la población es
  grande.
- Si W1 sale "el fuera-de-objetivo es encuadre", entonces buena parte del 25% de la nota 38 es
  convención de anotación y no fallo del seguidor, y la nota lo dirá con esas palabras.

## 6. Autocomprobante

`analysis/miss_kind.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- La banda reajustada sobre UAV123: **0.3964 / 0.7302**.
- Los agregados de la nota 38 sobre ACIERTO-HOY: **27594** fotogramas en TLP con el **0.750** en
  objetivo, y **3627** con el **0.895** en UAV123. Si no salen, el cargador no es el mismo y la tanda
  no se reporta.
- `d` = 0 exactamente para dos cajas idénticas y 1.0 para una caja de 30x40 desplazada 50 píxeles
  respecto a otra igual (caso sintético, no datos; el mismo de las notas 35 y 37).
- `Sam` f2178 debe salir **ENCUADRE** y `KinBall1` f2803 **IDENTIDAD**, que es lo que se vio en las
  imágenes de las notas 38 §5 y 37 §4. Si la clasificación contradice las dos imágenes, el corte del
  §2 no sirve y la tanda se reporta como fallida, sin retocarlo.

## 7. Verificación visual

**Obligatoria, y de dos casos**, uno por clase nueva, fijados aquí:

- el fotograma **FALLO-HOY en objetivo** de `iou_gt` más alto de todo TLP: presente, la puerta lo
  llama ausente, la caja está encima. Debe verse el objetivo bien seguido;
- el fotograma **IDENTIDAD** de `conf` más alta de todo TLP entre los que **no** son `KinBall1` f2803,
  para no volver a mirar el mismo caso.

Si la imagen contradice la clase que le asigna la tabla, manda la imagen y la nota lo dice. Si no se
puede producir, la nota dirá "no se pudo verificar, sin fotograma".

## 8. Reglas de veredicto

1. El corte `d <= 0.5`, el `iou_gt >= 0.5`, los mínimos de 5 y la banda del §2 son los del código, y
   el código se sella con este documento. Prosa contra código discrepante es **fallo de proceso: se
   anota, no se resuelve a posteriori**. Van nueve en el barrido; la décima también.
2. Ninguna secuencia se retira después de ver su número. Las que no lleguen a los mínimos se declaran
   **por nombre**.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
4. Los cortes no se mueven y no se prueba ningún otro.
5. No se tocan `presence.py`, `presence_band.py`, `gate_transfer.py`, `abstention.py`,
   `tau_hi_sweep.py`, `absent_high.py`, `false_present.py`, `jump_veto.py` ni `on_target.py`.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 9. Resultados

| id | pregunta | conjunto | n | resultado | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| W1 | ¿`identidad` > 0.5? | TLP | 23 | 16/23, mediana 0.872 — **no se lee** | 1.9e-01 | **sin veredicto: el corte falla su ancla visual** |
| W2 | ¿`en_objetivo_fallo` > 0.5? | TLP | 27 | 15/27, mediana 0.804 | 7.0e-01 | intermedio |

El autocomprobante aborta con `Sam f2178: iou 0.138 d 0.693 -> IDENTIDAD`, contra la imagen de la nota
38 §5. Por la regla del §8 el corte no se retoca y W1 se reporta como fallida; n = 23 la dejaba
descriptiva de todos modos. Agregado: de los 28145 fotogramas presentes que la puerta descarta en TLP
el **69.7%** tenía la caja en objetivo (UAV123: 2803 y 45.7%). Las dos verificaciones visuales del §7
se hicieron y la segunda es la que tumba el corte. Décima discrepancia prosa-código anotada en el §2
de la nota: el §6 no aclara si "la tanda se reporta como fallida" alcanza a W2, que no depende de `d`.
Lectura completa en
[`39-el-corte-de-identidad-falla-y-la-puerta-tira-cajas-buenas.md`](39-el-corte-de-identidad-falla-y-la-puerta-tira-cajas-buenas.md).
