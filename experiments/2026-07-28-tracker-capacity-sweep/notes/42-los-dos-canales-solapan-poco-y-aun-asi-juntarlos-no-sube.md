# Los dos canales solapan poco, y aun así juntarlos no sube

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:51Z -> 2026-08-05T08:54Z (reloj leído, no estimado)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON y verdad fundamental ya commiteados
**Datos:** `raw/tlp-presence27/` (27 de TLP, con p) y `raw/asym-lt/` (33 de UAV123, descriptivo)
**Código:** `analysis/id_combo.py`, `analysis/peek.py`, pre-registro [`PREREG-los-dos-canales-son-el-mismo.md`](PREREG-los-dos-canales-son-el-mismo.md)

## 1. Por qué existe la tanda

La nota 41 dejó dos canales gratis que ven la identidad (`conf_cos` con `auc_id` 0.693, la deformación
de la caja con 0.727) y dos cabos sueltos que ella misma declaró en su §6: si son redundantes entre sí,
y si juntos cruzan el **0.75** que su pre-registro fijó como mínimo para construir una regla encima.

    analysis/id_combo.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

El combinado es la **media de los rangos normalizados** de los dos canales dentro de cada secuencia.
Rangos y no valores porque las escalas no son comparables, y sin ajustar ningún peso: el §7.4 del
pre-registro lo prohíbe explícitamente, porque un peso ajustado sobre estas mismas 27 secuencias sería
elegir el clasificador después de ver el resultado. El autocomprobante exige n = 27 y 33, `auc_id(conf)`
mediano 0.549 otra vez, Spearman sintético 1.0, AUC 1.0 y 0.5, y que el combinado de un canal **consigo
mismo** reproduzca su propio AUC exacto. Pasa entero.

## 2. Los dos contrastes

Todo sobre el subconjunto común de fotogramas presentes donde los dos canales están definidos; las dos
últimas columnas son los números de la nota 41, sobre poblaciones ligeramente distintas, para que se
vea cuánto mueve el recorte (nada).

| conjunto | n | `cos` | deformación | **combinado** | `rho_canales` | `cos` (41) | def (41) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TLP (27, no visto) | 27 | 0.691 | 0.727 | **0.712** | +0.135 | 0.693 | 0.727 |
| UAV123 (calibración) | 27 | 0.698 | 0.669 | **0.743** | +0.115 | 0.704 | 0.669 |

| id | contraste | conjunto | n | mediana | positivo | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| X1 | `rho_canales` | TLP | **27** | **+0.135** | 24/27 | 1.4e-04 | 2.9e-04 | **solapan en parte** |
| X2 | `auc_id(combo)` − mejor suelto | TLP | **27** | **−0.017** | 12/27 | 9.5e-02 | 9.5e-02 | **intermedio** |

**Nivel absoluto: `auc_id(combo)` mediano en TLP 0.712. NO cruza el 0.75.**

**Cómo no sobreleer esto.** Cinco avisos, y el segundo es el importante:

1. n = 27 en las dos celdas, familia Holm de 2. Correcto por potencia.
2. **X1 es positivo y consistente pero pequeño.** Spearman mediano +0.135, positivo en 24 de 27: la
   correlación existe casi siempre y casi nunca es grande. Esto **no** es "son el mismo canal" ni "son
   independientes", y el pre-registro ya tenía nombre para el medio. Un `rho` de 0.135 deja la mayor
   parte de la varianza sin compartir.
3. **X2 sale "intermedio" con el signo al revés del previsto.** La mediana es **negativa** (−0.017) y
   el combinado gana en 12 de 27: contra el **mejor de los dos canales por secuencia**, que es el
   listón exigente fijado de antemano, juntarlos empeora ligeramente más veces de las que mejora. No
   se puede decir "combinar no compra nada" —el umbral para eso era `abs(mediana) < 0.01` y no se
   cumple— ni "compra algo". Es un **intermedio con tendencia negativa**, y con p Holm 9.5e-02 no se
   rechaza nada; el veredicto va por tamaño de efecto, como todo el arco.
4. **UAV123 sí sube y TLP no.** Allí el combinado (0.743) supera a los dos canales sueltos por
   columna. Pero UAV123 es el conjunto de calibración, va sin p, y sobre todo la comparación de
   columnas **no es la del contraste**: X2 compara contra el mejor canal **de cada secuencia**, y la
   mediana de los máximos por secuencia es mayor que el máximo de las medianas. La discrepancia entre
   la fila de UAV123 y el signo de X2 es exactamente ese artefacto, no un desacuerdo entre conjuntos.
5. Fuera por los mínimos de 5: **ninguna de las 27 de TLP**; en UAV123 seis —**`car11`, `person10`,
   `person19_1`, `person19_2`, `person7_1`, `person8_1`**—, una más que en la nota 41 porque exigir
   los dos canales a la vez recorta la población.

## 3. La verificación visual

    analysis/peek.py raw/tlp-presence27/asym_b__KinBall1.json 67 3226 --out /tmp/kinball1-combo.png

El §6 del pre-registro fijó la secuencia donde el combinado **más gana** al mejor canal suelto, que es
`KinBall1` (0.814 contra 0.740), y en ella los dos extremos del combinado.

- **f67, combinado 0.999, `cos` +0.873, deformación 0.000, `conf` 0.272, en objetivo.**
- **f3226, combinado 0.001, `cos` −0.249, deformación 1.627, `conf` 0.408, fuera de objetivo.**

Abierta la imagen: en el f67 la caja magenta está sobre el balón oscuro en mitad de la pista. En el
f3226 la verdad fundamental es una caja pequeña arriba —el balón está entre el grupo— y el seguidor ha
puesto un rectángulo ancho sobre dos jugadores del lado izquierdo. Los dos canales lo dicen a la vez y
por vías distintas: el coseno se hunde a −0.249 (eso no es el balón) y la caja se ha hinchado
`exp(1.627)` = **5.1 veces**. Es la mejor secuencia para el combinado y se ve por qué.

Y de regalo el contraejemplo más limpio del arco: **`conf` va al revés en este par**, 0.272 en el
fotograma bueno y 0.408 en el malo. El canal sobre el que se construyeron nueve notas de reglas
prefiere el fallo.

## 4. Estimación contra realidad

| | estimado (§4 del pre-registro) | real |
| --- | --- | --- |
| X1 | "solapan en parte", +0.10 a +0.25 | **+0.135, "solapan en parte"** |
| X2 | "combinar compra algo", +0.03 a +0.07 | **−0.017, "intermedio"** |
| `auc_id(combo)` mediano en TLP | 0.74 a 0.79 | **0.712, no cruza** |
| secuencias fuera por los mínimos | 0 a 2 en TLP, 5 o 6 en UAV123 | **0** y **6** |

X1 acierta de lleno, clase y rango. X2 falla el signo: se predijo que combinar compraría entre +0.03 y
+0.07 y sale −0.017. El nivel absoluto se predijo "en el borde del 0.75, no me atrevo a decir de qué
lado" y cae del lado de abajo, con margen. La estimación de secuencias cortas acierta por segunda vez
seguida, y otra vez porque el §4 razonó el motivo en vez de repetir el número.

## 5. Qué no se midió

- **Ninguna otra combinación.** Media de rangos o nada, por la regla 4 del pre-registro. Un máximo, un
  mínimo, un producto o un peso ajustado podrían dar otra cosa; medirlos ahora, después de ver este
  resultado, sería elegir el clasificador a posteriori. Si se prueban, van en su propio pre-registro.
- **Ninguna regla ni puerta.** Sigue siendo un AUC de canal, con el aviso de la nota 32 vigente.
- **Presencia.** `auc_id` es identidad dentro de los presentes; los ausentes, que son para lo que la
  banda se calibró, no entran.
- **Por qué solapan poco.** Que `rho` sea +0.135 dice que comparten poco, no en qué se diferencian.
- **El otro brazo.** Todo es `asym_b`.
- La verificación visual cubre **dos fotogramas de una secuencia de TLP**, la más favorable al
  combinado y elegida de antemano. Nada de UAV123.

## 6. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

Los dos resultados juntos son incómodos y por eso vale la pena decirlos despacio. Los canales comparten
poca varianza (`rho` +0.135) —o sea, la nota 41 tiene **dos** hallazgos y no uno— y sin embargo
juntarlos con la combinación más neutra posible no mejora al mejor de los dos, e incluso lo empeora
un poco. La lectura que me parece más probable, y es interpretación: no son independientes en el
sentido que haría falta. Fallan **en los mismos fotogramas** (la caja se va del objeto y se hincha en
el mismo instante, como en `KinBall1` f3226) pero **ordenan distinto los fotogramas fáciles**, que son
la mayoría; promediar rangos mete ese ruido de los fáciles dentro de la decisión de los difíciles.

Lo segundo: el listón de 0.75 salió del pre-registro de la nota 41 y era arbitrario, pero era
**previo**, y por eso vale. 0.712 no lo cruza y no lo cruza por poco. Lo honesto es decir que la vía
de los canales gratis se ha explorado hasta el final —tres canales, una combinación, dos conjuntos— y
se queda en un AUC de identidad en torno a 0.72 en datos no vistos. Eso es bastante mejor que el 0.549
de `conf` y sigue sin ser suficiente para una puerta.

Y la observación que más me interesa del §3, aunque sea de un solo par de fotogramas: `conf` prefiere
el fallo. Si el arco continúa con píxeles, la pregunta no es cómo mejorar la puerta sobre `conf` sino
**por qué se eligió `conf` como canal en la nota 31 sin compararla con las alternativas que ya estaban
en el mismo JSON**. Ese es el fallo de diseño de todo el barrido, y sale gratis reconocerlo ahora.

## 7. Qué responde

**RQ:** ¿son el mismo canal `conf_cos` y la deformación de la caja, y juntos cruzan el 0.75? — **Ni lo
uno ni lo otro. Solapan poco pero de forma consistente (Spearman mediano +0.135, positivo en 24/27, p
Holm 2.9e-04, n = 27), así que son dos hallazgos y no uno; y el combinado por media de rangos no supera
al mejor de los dos por secuencia (mediana −0.017, gana en 12/27, p Holm 9.5e-02, "intermedio" con
tendencia negativa). El nivel absoluto se queda en `auc_id` mediano 0.712 sobre TLP, por debajo del
0.75 que la nota 41 pre-registró como mínimo para construir una regla encima. En `KinBall1`, la
secuencia más favorable al combinado, la verificación visual enseña los dos canales delatando el mismo
fallo por vías distintas —coseno −0.249 y caja 5.1 veces mayor— mientras `conf` puntúa más alto el
fotograma malo (0.408) que el bueno (0.272).**
