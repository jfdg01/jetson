# Pre-registro: ¿qué mide `conf`? Presencia con la calidad de seguimiento controlada, y tamaño

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T08:39Z (Madrid), antes de escribir `analysis/what_conf_sees.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

El §7 de la nota 39 deja una hipótesis de una sola imagen y la marca como tal:

> "`conf` por debajo de `tau_lo` sobre una caja perfecta no es la puerta fallando: es la puerta
> contestando la pregunta para la que se calibró —¿se parece esto al patrón inicial?— sobre un oso
> blanco pequeño y lejano. El canal mide dificultad de apariencia."

Viene de `PolarBear2` f4632: `iou_gt` 0.992 y `conf` 0.379, descartado por la puerta. Si eso es un
patrón y no una anécdota, dos cosas siguen:

1. Buena parte de lo que el arco 31-39 midió como "la puerta se equivoca" es en realidad "la caja
   estaba mal" o "el objeto era difícil", no un defecto de la banda.
2. La medida honesta del canal como detector de presencia es la que **controla la calidad de
   seguimiento**: comparar presente contra ausente usando sólo los fotogramas presentes en los que el
   seguidor iba bien.

Las dos son reanálisis. La verdad fundamental y los `box` ya están en el repositorio.

## 2. Qué se mide

Un brazo, `asym_b`; un canal, `conf`; los dos conjuntos, TLP con p y UAV123 descriptivo. La banda no
interviene aquí: se mide el canal, no la regla.

Sobre cada secuencia, con `iou_gt` y el corte `en_objetivo` = `iou_gt >= 0.5` de la nota 38:

- **`auc_pres`** = AUC de `conf` separando fotogramas PRESENTES de AUSENTES, con **todos** los
  presentes. Es la medida de siempre del canal.
- **`auc_pres_bueno`** = lo mismo, pero quedándose sólo con los presentes **en objetivo**. Los
  ausentes son los mismos en las dos. Mide el canal cuando la calidad de seguimiento no lo penaliza.
- **`rho_area`** = Spearman entre `conf` y el **área de la caja de verdad fundamental**, sobre los
  fotogramas presentes **en objetivo**. Si el canal mide dificultad de apariencia y no presencia,
  esto sale claramente positivo: objeto grande, `conf` alta.

Un fotograma es ausente si la verdad fundamental no existe y el seguidor devolvió caja con `conf`
finita. Mínimo **10** presentes en objetivo y **10** ausentes por secuencia; las que no lleguen se
declaran por nombre.

## 3. Hipótesis, umbrales y familia

Pareado por secuencia, Wilcoxon de rangos con signo sobre las diferencias por secuencia. Nunca
diferencia de medianas.

| id | contraste | conjunto | umbral del veredicto |
| --- | --- | --- | --- |
| **V1** | `auc_pres_bueno` − `auc_pres` | TLP | mediana pareada **>= +0.05** y sube en **>= 19** de las que entren con q < 0.05 -> **"la calidad de seguimiento estaba penalizando al canal"**; `abs(mediana) < 0.02` -> **"el canal no mejora al controlar la caja"**; en medio -> "intermedio" |
| **V2** | `rho_area` | TLP | mediana **>= +0.30** con q < 0.05 -> **"`conf` mide tamaño"**; `abs(mediana) < 0.10` -> **"`conf` no mide tamaño"**; en medio -> "intermedio" |

**Familia Holm de 2: V1 y V2.** UAV123 va con las mismas columnas y **sin p**.

V1 y V2 son la hipótesis de la nota 39 partida en dos mitades falsables e independientes: la primera
pregunta si el canal es mejor de lo medido cuando se le quita el ruido del seguidor; la segunda, si lo
que realmente codifica es el tamaño aparente del objeto.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: V1 sale "intermedio" con mediana entre +0.02 y +0.05, y V2 sale
  "`conf` mide tamaño" con `rho_area` mediano entre +0.30 y +0.55.** Es decir: controlar la caja ayuda
  poco, y el tamaño explica bastante.
- `auc_pres` mediano en TLP: **0.60 a 0.75**. Es un canal mediocre y las notas 31-39 lo han enseñado
  de muchas formas.
- Secuencias fuera por los mínimos: **2 a 8** de las 27. Las estimaciones de este tipo han fallado
  tres veces (notas 35, 36 y 38); ésta se apoya en que TLP tiene pocos ausentes por secuencia, que es
  la restricción binding.
- Si V2 sale "`conf` no mide tamaño", la lectura del §7 de la nota 39 estaba equivocada y la nota lo
  dirá con esas palabras.

## 5. Autocomprobante

`analysis/what_conf_sees.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- n = 27 en TLP y n = 33 en UAV123 al cargar.
- `auc` = 1.0 para una separación perfecta y 0.5 para dos clases idénticas (caso sintético).
- Spearman = 1.0 exacto para una relación monótona creciente sintética.
- `PolarBear2` f4632 debe seguir saliendo presente, en objetivo y con `conf` 0.379, que es el
  fotograma de la nota 39 §4. Si no, el cargador no es el mismo y la tanda no se reporta.

## 6. Verificación visual

**Obligatoria, y de dos casos**, fijados aquí, sobre TLP:

- de la secuencia con `rho_area` **más alto**, el fotograma presente en objetivo de **`conf` más
  baja**, y el de **`conf` más alta**, en la misma imagen. Si la hipótesis del tamaño se sostiene, el
  primero debe enseñar un objeto pequeño o lejano y el segundo uno grande o cercano, los dos bien
  seguidos.

Si la imagen contradice lo que dice la tabla, manda la imagen y la nota lo dice. Si no se puede
producir, la nota dirá "no se pudo verificar, sin fotograma".

## 7. Reglas de veredicto

1. El corte `iou_gt >= 0.5`, los mínimos de 10 y las definiciones del §2 son los del código, y el
   código se sella con este documento. Prosa contra código discrepante es **fallo de proceso: se
   anota, no se resuelve a posteriori**. Van diez en el barrido; la undécima también.
2. Ninguna secuencia se retira después de ver su número. Las que no lleguen a los mínimos se declaran
   **por nombre**.
3. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
4. Los cortes no se mueven y no se prueba ningún otro.
5. No se toca ningún módulo anterior de `analysis/`; este script importa lo que necesite.
6. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| V1 | `auc_pres_bueno` − `auc_pres` | TLP | 27 | +0.002 (sube 17/27) | 1.0e+00 | el canal no mejora al controlar la caja |
| V2 | `rho_area` | TLP | 27 | −0.001 (positivo 13/27) | 1.0e+00 | `conf` no mide tamaño |

Las dos celdas con n = 27. Niveles: `auc_pres` mediano 0.663 en TLP y 0.715 en UAV123. Ninguna
secuencia de TLP fuera de los mínimos; en UAV123 se queda fuera `uav6` (5 ausentes). Los dos son
**nulos acotados**, nunca equivalencias, y los veredictos van por tamaño de efecto: p Holm 1.0 en las
dos. Por la regla del §4, la lectura del §7 de la nota 39 queda **corregida con esas palabras**. La
verificación visual del §6 se hizo sobre `BreakfastClub` (`rho_area` +0.587, el más alto) y sus dos
extremos contradicen la hipótesis del tamaño. Lectura completa en
[`40-conf-no-mide-tamano-y-controlar-la-caja-no-lo-arregla.md`](40-conf-no-mide-tamano-y-controlar-la-caja-no-lo-arregla.md).
