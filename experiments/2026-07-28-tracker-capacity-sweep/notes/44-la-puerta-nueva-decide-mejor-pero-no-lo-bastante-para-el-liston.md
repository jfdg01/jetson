# La puerta nueva decide mejor, pero no lo bastante para el listón

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T08:59Z -> 2026-08-05T09:05Z (reloj leído, no estimado)
**Coste:** 0 corridas, **0 h de dispositivo** — reanálisis de JSON y verdad fundamental ya commiteados
**Datos:** `raw/asym-lt/` (33 de UAV123, calibración) y `raw/tlp-presence27/` (27 de TLP, congelado)
**Código:** `analysis/deform_gate.py`, `analysis/peek.py`, pre-registro [`PREREG-la-puerta-sobre-el-canal-nuevo.md`](PREREG-la-puerta-sobre-el-canal-nuevo.md)

## 1. Por qué existe la tanda

La nota 43 subió el `auc_pres` de 0.781 a **0.862** sobre TLP no visto sumando la deformación de la
caja al coseno, y repitió tres veces el aviso que la nota 32 dejó medido: **eso es un AUC de canal,
no una puerta**. Ésta es la traducción a decisión, con la misma receta de percentiles de la banda
desplegada y la misma división limpia.

    analysis/deform_gate.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check

El canal tiene que ser **desplegable**, así que la media de rangos de las notas 42 y 43 no vale: los
rangos se calculan sobre la secuencia entera, o sea mirando el futuro. En su lugar
`s_nuevo` = `z(conf_cos) + z(deform)`, con media y desviación **de UAV123** y aplicadas tal cual a
TLP. Los cuatro números, declarados como pedía el §2 del pre-registro:

| canal | media (UAV123) | desviación (UAV123) |
| --- | --- | --- |
| `conf_cos` | +0.3083 | 0.2807 |
| `deform` | −0.2808 | 0.6101 |

## 2. Fallo de proceso 12: el §2 y el §5 del pre-registro no se podían cumplir a la vez

Se anota, no se resuelve a posteriori, como manda la regla 1 del pre-registro ("Van once en el
barrido; la duodécima también"). **Van doce.**

El §2 exige que los fotogramas sin 30 cajas previas **no entren en ninguna de las dos reglas**, para
que R0 y RN se midan sobre exactamente los mismos fotogramas. El §5 exige que los `tau_lo` / `tau_hi`
de `conf` ajustados en UAV123 salgan **0.3964 y 0.7302**, los de la nota 33, y que si no salen la
tanda no se reporte. Las dos cosas juntas son imposibles: la nota 33 ajustó su banda sobre **todos**
los fotogramas contestados, y sobre la población recortada del §2 el percentil 10 sale **0.39652** en
vez de 0.3964. La diferencia es de 1.2e-4 y su causa está entendida —los primeros 30 fotogramas de
cada secuencia, que el §2 saca— pero el §5 no da tolerancia y el §7 no dice cuál de los dos manda.

Resolución mecánica adoptada, declarada aquí y no en el código: **la banda de `conf` se ajusta sobre
todos los fotogramas contestados** (es la banda desplegada de la nota 33, la que el §5 nombra, y es
literalmente lo que dice el §2 al definir R0 — "percentil 10 de los presentes de `conf` sobre
UAV123", sin recorte); **la evaluación de las dos reglas sí va sobre los fotogramas comunes** del §2.
La banda de `s_nuevo` sólo puede ajustarse donde su canal existe, no hay alternativa.

Lo que esto cuesta: R0 se evalúa con una banda ajustada sobre una población ligeramente mayor que la
que se evalúa. Es el sentido conservador —favorece a R0, no a RN, porque es la banda que la nota 33
midió en su óptimo— pero es una elección hecha **después** de ver que el autocomprobante fallaba, y
por eso va aquí y en negrita. Un pre-registro futuro que use dos canales con dominios distintos tiene
que decir cuál manda **antes**.

## 3. Las dos reglas

Recuerdo: `x < tau_lo` -> ausente, `x > tau_hi` -> presente, en medio no decide. `decidido` es la
fracción de fotogramas decididos, `acc_bal` la exactitud balanceada sobre los decididos, `acc_abs` la
exactitud sobre los ausentes decididos. Medianas por secuencia.

| regla | canal | `tau_lo` | `tau_hi` |
| --- | --- | --- | --- |
| **R0** | `conf` | +0.3964 | +0.7302 |
| **RN** | `s_nuevo` | −1.1735 | +0.8029 |

| conjunto | regla | n | `decidido` | `acc_bal` | `acc_abs` | sin `acc_bal` |
| --- | --- | --- | --- | --- | --- | --- |
| TLP (27, no visto) | R0 | 27 | 0.312 | 0.668 | 0.856 | 1 |
| TLP (27, no visto) | **RN** | 27 | **0.362** | **0.720** | **1.000** | 0 |
| UAV123 (calibración) | R0 | 33 | 0.238 | 0.697 | 0.998 | 1 |
| UAV123 (calibración) | **RN** | 33 | **0.374** | **0.736** | **1.000** | 1 |

| id | contraste | conjunto | n | mediana | gana | p | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Z1 | `acc_bal(RN)` − `acc_bal(R0)` | TLP | **26** | **+0.092** | 19/26 | 4.6e-02 | 9.3e-02 | **intermedio** |
| Z2 | `decidido(RN)` − `decidido(R0)` | TLP | 27 | +0.000 | 14/27 | 7.7e-01 | 7.7e-01 | descriptivo |

El veredicto es la aplicación mecánica de la tabla del §3 del pre-registro. La mediana (+0.092) pasa
el +0.05, las victorias (19) empatan con el mínimo de 19, la condición de cobertura se cumple con
holgura (`decidido` mediano de RN **+0.050 por encima** del de R0, contra el −0.02 permitido), y
**q = 9.3e-02 no pasa el 0.05**. Falla una de las cuatro condiciones, así que **no** es "la puerta
nueva compra": es **intermedio**, y así se reporta.

**Cómo no sobreleer esto.** Cinco avisos:

1. **El veredicto es negativo por un pelo y el pelo es real.** Con 19 de 26 y p sin corregir 4.6e-02,
   esto pasaría sin la corrección de Holm. La familia de 2 estaba pre-registrada y se aplica. Lo que
   la tanda autoriza a decir es "prometedor y sin potencia", no "funciona".
2. **La n de Z1 es 26, no 27.** `Jet3` se queda sin `acc_bal` en R0 —la banda de `conf` no decidió
   nunca una de las dos clases ahí— y el par no existe. Es la misma secuencia que el §7 declara por
   nombre, no un descarte posterior.
3. **`acc_abs` 1.000 en las cuatro celdas de RN es sospechosamente redondo**, y no es un empate a la
   perfección: es la mediana por secuencia de una fracción con pocos ausentes decididos por
   secuencia. Con esa n por secuencia la mediana llega a 1.0 sin que la regla sea perfecta. Va
   descriptivo y sin p, como decía el §3.
4. **Z2 sale +0.000 en pareado y +0.050 en columna.** No se contradicen (la mediana de las
   diferencias no es la diferencia de las medianas) pero sí desmienten la predicción del §4: la
   cobertura no sube de forma consistente secuencia a secuencia, sube en el agregado.
5. **UAV123 replica la dirección** en las tres métricas, y es el conjunto donde se ajustó todo. No
   cuenta como confirmación independiente.

## 4. La verificación visual

    analysis/peek.py raw/tlp-presence27/asym_b__KinBall3.json 2233 5228 --out /tmp/kinball3.png

El §6 fijó la secuencia donde RN más le gana a R0 —`KinBall3`, `acc_bal` 0.937 contra 0.356— y en
ella un ausente que RN decide bien y R0 no decide, más un presente que RN decide bien.

- **f2233, presente, `conf` 0.679, `cos` +0.738, deformación 0.004, `s_nuevo` +1.984.**
- **f5228, ausente, `conf` 0.638, `cos` −0.069, deformación 3.697, `s_nuevo` −6.944.**

Abierta la imagen: en el f2233 la caja magenta está sobre la pelota gris, encima de la verde, en
mitad de la pista. En el f5228 la pelota ya no está en plano y la caja del seguidor se ha ido al
**borde derecho del fotograma**, reducida a una astilla: `exp(3.697)` = **40 veces** de cambio de
área, y por la imagen es un encogimiento, no un hinchado.

Es el complemento del f1887 de la nota 43, donde la caja se desparramaba hasta llenar el fotograma.
El canal es el valor **absoluto** del logaritmo por decisión sellada en la nota 41, y aquí se ve para
qué: los dos fallos son el mismo fallo geométrico con signos opuestos, y un canal orientado sólo
habría cogido uno.

Y por tercera vez el mismo contraejemplo: `conf` vale **0.638** en el fotograma ausente, muy por
encima de `tau_lo` (0.3964) y casi en `tau_hi`. R0 no tiene forma de saber que la pelota no está.

## 5. Estimación contra realidad

| | estimado (§4 del pre-registro) | real |
| --- | --- | --- |
| Z1 | "la puerta nueva compra", +0.05 a +0.12 | **+0.092, pero "intermedio" por q = 9.3e-02** |
| Z2 | positivo, +0.02 a +0.10 | **+0.000 pareado** (+0.050 en columna) |
| `acc_bal` de R0 en este subconjunto | 0.62 a 0.70 | **0.668** |
| `acc_abs` de RN | 0.80 a 0.92 | **1.000** |
| secuencias fuera o sin `acc_bal` | 0 a 4 de 27 | **1** (`Jet3`) |

La predicción arriesgada acierta el tamaño del efecto (+0.092, dentro del rango) y falla el
veredicto, porque el rango se fijó sin pensar en la potencia: con n = 26 y una familia de 2, una
mediana de +0.09 con 19 victorias **no llega**. La estimación de `acc_abs` se queda corta por el
artefacto del aviso 3.

## 6. Qué no se midió

- **Nada del arranque.** RN no existe en los primeros 30 fotogramas de cada secuencia, que es donde
  vive el problema de la Parte V. Esta tanda mide régimen permanente y sólo eso.
- **Ningún barrido de umbrales.** Los percentiles 10 y 95 son los heredados; no se probó si RN tiene
  su óptimo en otro sitio. Hacerlo ahora sería ajustar sobre el conjunto de evaluación.
- **Ningún peso entre los dos canales.** Suma de z sin pesos, regla 2 del pre-registro.
- **La ventana de 30**, heredada de la nota 36 vía la 41, sigue sin barrer.
- **El otro brazo**, y el efecto de la resolución.
- **El coste en cómputo** de calcular el canal en línea. Es aritmética sobre áreas ya guardadas, así
  que se espera despreciable, pero **no está medido**.
- La verificación visual cubre **dos fotogramas de una secuencia**, la más favorable a RN y elegida
  de antemano por la regla del §6. Nada de UAV123.

## 7. Interpretación (marcada como interpretación)

Lo medido está arriba. Lo que leo:

El AUC de la nota 43 **sí** sobrevive a la traducción a puerta, en dirección y en tamaño: +0.092 de
exactitud balanceada, decidiendo **más**, no menos, que la banda desplegada. Eso es exactamente lo
que la nota 32 midió que no pasaba con el coseno solo, y es la primera vez en el barrido que un canal
mejor produce una regla mejor. Lo que no hay es potencia: 26 pares y una familia de 2 no bastan para
un efecto de este tamaño con esta varianza.

La lectura que me parece más probable, marcada como interpretación: RN gana donde gana porque los dos
canales fallan de formas distintas y la suma cubre las dos —el coseno ve que el contenido cambió, la
geometría ve que la caja se descompuso— y `KinBall3` es el caso extremo (0.356 a 0.937) porque ahí
`conf` está sistemáticamente alto con el objetivo fuera de plano, o sea el peor caso posible para R0.
Si eso es general, el efecto debería crecer con la proporción de ausentes de la secuencia, y eso es
medible sin dispositivo.

Lo honesto sobre el arco: **no cierra**. Trece notas y la conclusión operativa sigue siendo "hay algo
ahí y no está demostrado". La diferencia con las doce anteriores es que ahora el "algo" tiene un
mecanismo visto en dos fotogramas de dos secuencias distintas y un tamaño de efecto estable en dos
conjuntos, en vez de ser un número que no replica.

## 8. Qué responde

**RQ:** ¿una puerta sobre el canal nuevo decide mejor que la banda desplegada? — **Mejor sí, pero no
lo bastante para el listón pre-registrado. Z1 da mediana +0.092 de `acc_bal` a favor de RN, ganando
en 19 de 26 secuencias de TLP no vistas y decidiendo un 5% más de fotogramas (la condición de
cobertura se cumple), pero p Holm = 9.3e-02 no pasa el 0.05 de la familia de 2, así que el veredicto
mecánico es "intermedio" y no "la puerta nueva compra". Por columnas, `acc_bal` sube de 0.668 a 0.720
y `acc_abs` de 0.856 a 1.000 en TLP, con UAV123 replicando la dirección. La verificación visual en
`KinBall3` f2233 contra f5228 enseña el mecanismo por el lado contrario al de la nota 43: con la
pelota fuera de plano la caja se encoge 40 veces contra el borde del fotograma mientras `conf` marca
0.638, muy por encima de `tau_lo`. La tanda arrastra el fallo de proceso 12 (§2), y el canal no
existe en los primeros 30 fotogramas.**
