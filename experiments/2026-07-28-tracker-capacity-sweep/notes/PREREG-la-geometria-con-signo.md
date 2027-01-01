# Pre-registro: ¿se arregla la geometría al darle signo, y qué cuesta recomendar el coseno solo?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T09:25Z (Madrid), antes de escribir `analysis/signed_geom.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

La nota 46 midió que el canal geométrico no aporta nada sobre el coseno (+0.002, p Holm 7.8e-01) y
su §5 dio el mecanismo mirando la imagen: `|log(area/mediana de 30)|` hunde igual un fotograma
ausente que uno presente, o sea es un **detector de anomalía sin señal de presencia**, y sus errores
se cancelan. El valor absoluto es lo que borra la dirección.

Eso deja una hipótesis concreta y barata: **si la caja se hincha cuando el objetivo se va y se
colapsa por otras razones, el canal con signo sí lleva información de presencia y el sin signo la
destruye.** Es exactamente la corrección que el §7 de la nota 46 apunta como no medida. Si es que sí,
la geometría vuelve a la mesa; si es que no, el arco cierra con "basta el coseno" y con el mecanismo
medido dos veces, no una.

El segundo residuo es de despliegue, no de mecanismo. La nota 46 recomienda `z(conf_cos)` sola pero
deja escrito el pero: RC **se queda sin `acc_bal`** (una clase nunca decidida) en 1 de 27 en TLP
`asym_b`, 3 de 27 en `asym_s` y **5 de 33** en UAV123, mientras RN no lo hace casi nunca. Antes de
recomendar una regla hay que saber cuánto cuesta ese modo de fallo, porque una puerta que en 15% de
las secuencias nunca dice "ausente" es peor de lo que su mediana sugiere.

## 2. Qué se mide

Todo idéntico a la nota 46 salvo el canal nuevo. `analysis/signed_geom.py` **importa**
`split_channels`, `bands`, `score`, `contrast` de `gate_ablation.py` y `load_arm` de
`gate_arm_s.py`, y no reimplementa ni toca ningún módulo anterior.

**Canal nuevo.** `g_sig` = `log(area / mediana de las 30 áreas anteriores)` **sin valor absoluto**,
sobre el índice crudo de fotograma, exactamente la misma ventana y la misma población de fotogramas
que `deform`. Su `z` usa media y desviación de `asym_b` sobre UAV123, como los demás.

Dos reglas nuevas, misma receta de percentiles (10 de los presentes, 95 de los ausentes, ajustada en
`asym_b`/UAV123 y congelada), sobre los mismos fotogramas que las cuatro de la nota 46:

- **RG** sobre `z(g_sig)` sola.
- **RS** sobre `z(conf_cos) + z(g_sig)` — el análogo con signo de RN.

Se reimprimen R0, RC, RD y RN de la nota 46 sin cambios, para que la tabla sea comparable.

**Aviso de dirección, escrito antes de correr.** La receta de percentiles asume que **más alto es
más presente**. Para `g_sig` eso equivale a apostar que el objetivo presente hincha la caja, que es
lo contrario de lo que la nota 46 vio en `Billiards2` f812 (colapso con objetivo presente). Por eso
el veredicto de U1 se define **sobre el valor absoluto de la mediana**: una ganancia grande con el
signo invertido sería igual de informativa y la regla desplegable sería `−z(g_sig)`. Esto queda
sellado aquí y no se decide después de ver el número.

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: U1 y U2.** Pareado por secuencia, Wilcoxon, sobre TLP `asym_b`.

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **U1** | `acc_bal(RS)` − `acc_bal(RC)` | `abs(mediana)` **>= +0.05**, gana (o pierde) en **>= 19** de las que entren y q < 0.05 -> **"el signo rescata la geometría"** (con la dirección que salga, dicha explícitamente); `abs(mediana) < 0.02` -> **"el signo tampoco: la geometría no entra"**; en medio -> "intermedio" |
| **U2** | fracción de secuencias **sin `acc_bal`** de RC menos la de RN, sobre las tres celdas (TLP `asym_b`, TLP `asym_s`, UAV123 `asym_b`) | **descriptivo, sin p**: son 3 pares, no hay contraste con potencia. Se reporta como conteos crudos, nunca como porcentaje solo |

U2 no lleva p a propósito y por eso la familia Holm de 2 la forman **U1 y U3**, donde **U3** =
`acc_bal(RG)` − `acc_bal(RD)`: ¿el canal con signo, solo, le gana al sin signo, solo? Mismo umbral
que U1.

Descriptivo y sin p: la tabla de las seis reglas por brazo y conjunto, y U1 repetido sobre `asym_s`
(mismas secuencias, fuera de la familia, se dice).

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: U1 sale "intermedio" con `abs(mediana)` entre +0.02 y +0.05, y con signo
  negativo** — o sea `RS` peor que `RC`. Razón: si la dirección fuera limpia, `RD` sin signo no
  habría salido 0.746 de `acc_bal`; el valor absoluto suele destruir información, y que aun así el
  canal sin signo puntúe alto sugiere que **las dos direcciones señalan ausencia**, en cuyo caso el
  signo no rescata nada y además parte los umbrales.
- **U3 sale entre −0.10 y 0.00**: espero que `RG` sea peor que `RD`, por lo mismo.
- **U2**: espero que RC pierda `acc_bal` en 8 a 12 secuencias de las 87 (27+27+33) y RN en 0 a 3.
- Si U1 sale positivo y grande, la nota 46 queda tocada en su §8: la geometría entraría, sólo que
  con la definición equivocada. Se diría en el título.

## 5. Autocomprobante

`analysis/signed_geom.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- La banda de `conf` en UAV123 `asym_b`: **0.3964 / 0.7302**.
- V1 de la nota 46: `acc_bal(RN)` − `acc_bal(RC)` en TLP `asym_b`, n **26**, mediana **+0.002**.
- V2 de la nota 46: `acc_bal(RC)` − `acc_bal(R0)`, n **25**, mediana **+0.066**.
- `abs(z(g_sig))` reproduce `z(deform)` hasta la normalización: comprobado como que el orden de
  `|g_sig|` y el de `deform` coincide en un caso sintético (Spearman +1.0). Si no, el canal nuevo no
  es el mismo canal con signo y la tanda no se reporta.

## 6. Verificación visual

**Obligatoria.** Los dos fotogramas de `Billiards2` de la nota 46 (f609 ausente, f812 presente) con
el valor de `g_sig` impreso: si el signo separa esos dos casos, se ve ahí y U1 debería ser positivo;
si `g_sig` sale del mismo signo en los dos, eso **es** el mecanismo del nulo y se dice.

Si contradice la tabla, manda la imagen.

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van doce en el barrido.
2. **Nada se ajusta sobre TLP.** Las constantes de las reglas viejas son las de la nota 44, sin tocar;
   las del canal nuevo se ajustan sólo en UAV123 `asym_b`.
3. Los brazos no se juntan para ganar n.
4. Ninguna secuencia se retira después de ver su número.
5. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
6. No se toca ningún módulo anterior de `analysis/`.
7. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| U1 | `acc_bal(RS)` − `acc_bal(RC)` | TLP `asym_b` | 26 | **−0.250** (22/26 del lado) | 5.2e-05 | el signo **empeora** la regla |
| U3 | `acc_bal(RG)` − `acc_bal(RD)` | TLP `asym_b` | 26 | **−0.281** (26/26) | 6.0e-08 | el canal con signo **pierde** contra el sin signo, sin excepción |
| U2 | secuencias sin `acc_bal` sobre 87 | las tres celdas | 87 | R0 2, RC 9, RD 1, RN 1, RG 9, RS 9 | — | descriptivo |

**Fallo de proceso 13:** el §3 escribió una sola etiqueta para los dos sentidos del umbral, así que
aplicada a una mediana negativa imprime "el signo rescata la geometría (dirección EN CONTRA)". La
etiqueta estaba mal escrita; el umbral no. Se anota y no se reescribe.

El mecanismo está en el umbral: `tau_hi` de RG sale **+4.615** porque el percentil 95 de `g_sig`
sobre los ausentes se lo lleva la cola de hinchazón, y la regla acaba decidiendo el 10% de los
fotogramas (RS, el 5.5%). La verificación visual del §6 sale **a favor de la hipótesis a nivel de
fotograma** y en contra a nivel de regla: en `Billiards2`, `g_sig` +5.042 en el ausente y −5.880 en
el presente. Lectura completa en
[`47-el-signo-si-separa-los-dos-fotogramas-y-aun-asi-la-regla-se-hunde.md`](47-el-signo-si-separa-los-dos-fotogramas-y-aun-asi-la-regla-se-hunde.md).
