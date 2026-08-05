# Pre-registro: ¿arregla la puerta un desplazamiento calibrado en los primeros fotogramas del clip?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T09:33Z (Madrid), antes de escribir `analysis/warm_offset.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 48 midió que los canales informan (`abs(auc−0.5)` de 0.325 para el coseno y 0.306 para la
geometría sin signo) y que la pérdida está **en la envoltura**: una constante global para una
magnitud cuyo nivel —y en el canal firmado, hasta su orientación— cambia de secuencia a secuencia.
Su §8 deja el residuo escrito: **otra forma de puerta, con umbral relativo a la propia secuencia.**

Un umbral relativo se puede hacer de dos maneras y sólo una vale:

- **La que no vale:** centrar cada canal por su mediana **sobre toda la secuencia**. Es un oráculo —
  usa fotogramas del futuro— y el arco ya lo rechazó por eso (las medias de rango por secuencia de
  las notas anteriores).
- **La que se prueba aquí:** centrar cada canal por su mediana sobre los **primeros K fotogramas
  contestados del clip**, y **excluir esos K de la evaluación**. Es causal, es desplegable, y es
  exactamente la premisa de la Parte V: la ventana previa al prompt es cómputo gratis, el seguidor ya
  está corriendo antes de que llegue la orden.

Ésta es la primera vez en el arco que se prueba una puerta que no es una constante global.

## 2. Qué se mide

`analysis/warm_offset.py` **importa** `split_channels`, `bands`, `contrast` de `gate_ablation.py`,
`load_arm` de `gate_arm_s.py`, `r0` de `abstention.py`, y no toca ningún módulo anterior.

**K = 100 fotogramas contestados**, fijado aquí y no tocado después. Para cada secuencia y cada
canal, el desplazamiento es la **mediana del canal sobre esos primeros 100 fotogramas contestados**;
el canal centrado es `canal − desplazamiento`. Los 100 fotogramas de calibración **se excluyen de la
evaluación** en todas las reglas, centradas y sin centrar, para que la comparación sea sobre los
mismos fotogramas.

Cuatro reglas, todas con la receta de siempre (percentil 10 de los presentes, 95 de los ausentes,
ajustada en `asym_b`/UAV123 **sobre los canales ya centrados** cuando la regla es centrada, y
congelada):

- **RC** sobre `z(conf_cos)` — la recomendación actual de la nota 46, sin centrar.
- **RCr** sobre `z(conf_cos)` centrado.
- **RD** sobre `z(deform)` — sin centrar.
- **RDr** sobre `z(deform)` centrado.

Se reimprime **R0** (`conf`, la banda desplegada) como referencia, también sobre los fotogramas
posteriores a los 100.

**Qué puede salir mal y se declara antes:** si en los primeros 100 fotogramas el objetivo está
ausente buena parte del tiempo, la mediana de calibración se contamina. Es un modo de fallo **real
del despliegue**, no un defecto del diseño, y por eso no se corrige: se mide y se reporta el número
de secuencias donde los 100 primeros tienen más de la mitad de fotogramas ausentes.

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: Y1 e Y2.** Pareado por secuencia, Wilcoxon, sobre TLP `asym_b`.

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **Y1** | `acc_bal(RCr)` − `acc_bal(RC)` | mediana **>= +0.05** con q < 0.05 y `decidido` mediano no más de 0.02 por debajo -> **"centrar en la ventana previa arregla la puerta del coseno"**; mediana **<= −0.05** con q < 0.05 -> **"centrar la empeora"**; `abs(mediana) < 0.02` -> **"centrar da igual"**; en medio -> "intermedio" |
| **Y2** | `acc_bal(RDr)` − `acc_bal(RD)` | mismos umbrales, mismas etiquetas con "geometría" en vez de "coseno" |

Las etiquetas se escriben **en los dos sentidos por separado** para no repetir el fallo de proceso 13.

Descriptivo y sin p: la tabla de las cinco reglas en las tres celdas (TLP `asym_b`, TLP `asym_s`,
UAV123 `asym_b`), el conteo de secuencias que se quedan sin `acc_bal`, el conteo de secuencias con
calibración contaminada (más de 50 ausentes entre los 100 primeros), y las secuencias que caen por
debajo del mínimo de 5+5 al quitar los 100 primeros.

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: Y1 sale "intermedio" positivo, mediana entre +0.02 y +0.06, e Y2 sale
  positivo por encima de +0.05.** Razón: el coseno se mide contra la plantilla del fotograma 0, así
  que ya está anclado a la secuencia y centrar debería añadir poco; la geometría es una razón de
  áreas cuyo nivel base sí depende del objeto y de la escala, así que ahí es donde el centrado
  debería cobrar.
- **Secuencias con calibración contaminada: 2 a 6 de 27.**
- **Secuencias que caen por debajo de 5+5 al quitar 100 fotogramas: 0 a 3 de 27.** Si caen más de 5,
  la celda pasa a descriptiva y se dice.
- Si Y1 e Y2 salen los dos "da igual", el residuo del arco se cierra: ni canales nuevos ni umbral
  relativo, y la recomendación queda como está. Sería un cierre limpio y se diría así.

## 5. Autocomprobante

`analysis/warm_offset.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- La banda de `conf` en UAV123 `asym_b` sobre **todos** los fotogramas contestados: **0.3964 /
  0.7302** — el ancla de las notas 33, 44, 45, 46 y 47.
- Con desplazamiento **cero** forzado, `acc_bal` de RCr coincide con la de RC en las 27 secuencias
  hasta 1e-12. Si no, el centrado no es la única diferencia entre las dos reglas.
- El desplazamiento de una secuencia sintética con canal constante `c` sale exactamente `c`.

## 6. Verificación visual

**No aplica y se dirá en la nota:** no hay píxeles nuevos, sólo un desplazamiento aritmético sobre
canales ya medidos. La nota llevará "Sin verificación visual de esta tanda". Si Y2 sale positivo, la
nota **nombrará** la secuencia donde más gana para que una tanda posterior la mire.

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van trece en el barrido.
2. **Nada se ajusta sobre TLP.** Los percentiles se ajustan sólo en UAV123 `asym_b`. K = 100 está
   fijado aquí y **no se prueba ningún otro valor en esta tanda**: barrer K sería ajustar sobre el
   conjunto de evaluación.
3. Los brazos no se juntan para ganar n.
4. Ninguna secuencia se retira después de ver su número, salvo por el mínimo de 5+5 declarado en el §2.
5. Si n cae por debajo de 25 en la celda que lleva la p, esa celda es **descriptiva** y se dice.
6. No se toca ningún módulo anterior de `analysis/`.
7. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| Y1 | `acc_bal(RCr)` − `acc_bal(RC)` | TLP `asym_b` | **21** | **−0.089** | 8.6e-02 | **descriptivo** por regla 5 (n < 25) |
| Y2 | `acc_bal(RDr)` − `acc_bal(RD)` | TLP `asym_b` | 27 | **−0.241** | 2.6e-06 | centrar empeora la puerta de la geometría |

Centrar por la ventana previa **no arregla la puerta: la rompe.** `decidido` cae de 0.335 a 0.201
(coseno) y de 0.253 a 0.103 (geometría), y `acc_bal` se hunde a 0.500 en las tres celdas de las
reglas centradas. La n de Y1 cae a 21 porque RCr pierde `acc_bal` en 5 secuencias contra 1 de RC.
El mecanismo: **0 de 27** secuencias tienen la calibración contaminada, así que el desplazamiento que
se resta es el nivel del canal **con el objetivo presente**, y ese nivel era señal — la banda global
estaba cobrando también la diferencia entre secuencias, no sólo la de dentro de cada una. Tres de las
cuatro estimaciones del §4 fallaron. Lectura completa en
[`49-el-nivel-del-canal-era-senal-no-estorbo.md`](49-el-nivel-del-canal-era-senal-no-estorbo.md).
