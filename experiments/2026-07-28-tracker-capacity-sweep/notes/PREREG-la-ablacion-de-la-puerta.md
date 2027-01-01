# Pre-registro: ¿la deformación aporta algo a la puerta, o basta el coseno?

Parte de [`../README.md`](../README.md).

**Sellado:** 2026-08-05T09:14Z (Madrid), antes de escribir `analysis/gate_ablation.py`.
**Estado:** CORRIDO. Resultados en el §8.
**Coste de dispositivo:** **cero**. Reanálisis de JSON ya commiteados.

## 1. Por qué existe

Las notas 44 y 45 midieron la puerta sobre `s_nuevo` = `z(conf_cos) + z(deform)` contra la banda
desplegada sobre `conf`, y la 45 dio el primer positivo del arco (+0.120, q 2.2e-02, transfiriendo
entre brazos). Pero **el listón de las dos era `conf`**, no el coseno. La nota 32 midió que una puerta
sobre el coseno no decide más que la banda, y por eso el coseno no se volvió a usar como listón —pero
esa medida es de antes de la definición actual de las reglas, de antes de la división limpia y de
antes de que existiera el canal geométrico.

La pregunta operativa es simple y hasta ahora no está contestada: **si desplegara una puerta mañana,
¿me hace falta la deformación de la caja, o me basta con `z(conf_cos)`?** La deformación tiene un
coste real —no existe en los primeros 30 fotogramas, necesita mantener un histórico de áreas— y si no
compra nada, la recomendación es una regla sobre el coseno y ya está.

Ésta es la ablación que lo dice, y va contra el resultado que más me gusta, que es exactamente cuándo
hay que hacerla.

## 2. Qué se mide

Todo idéntico a la nota 45 salvo las reglas comparadas. `analysis/gate_ablation.py` **importa**
`channels`, `fit_band` y `per_sequence` de `deform_gate.py` y `run`/`load_arm`/`gains` de
`gate_arm_s.py`, y no reimplementa nada.

Cuatro reglas, las cuatro con la **misma receta** (percentil 10 de los presentes, 95 de los ausentes,
ajustada en UAV123 sobre `asym_b` y congelada), evaluadas sobre **exactamente los mismos fotogramas**
(caja, `conf` y deformación definidas):

- **R0** sobre `conf` — la banda desplegada, el listón de las notas 44 y 45.
- **RC** sobre `z(conf_cos)` sola.
- **RD** sobre `z(deform)` sola.
- **RN** sobre `s_nuevo` = `z(conf_cos) + z(deform)` — la de las notas 44 y 45, sin cambios.

Los dos conjuntos y los dos brazos disponibles: `asym_b` sobre TLP y UAV123, `asym_s` sobre TLP.
**TLP `asym_b` lleva la p**; el resto es descriptivo, para no inflar la familia con las mismas
secuencias contadas tres veces.

Métricas y mínimos, los de siempre (`abstention.py:bal`, 5 presentes y 5 ausentes).

## 3. Hipótesis, umbrales y familia

**Familia Holm de 2: V1 y V2.** Pareado por secuencia, Wilcoxon, sobre TLP `asym_b`.

| id | contraste | umbral del veredicto |
| --- | --- | --- |
| **V1** | `acc_bal(RN)` − `acc_bal(RC)` | mediana **>= +0.05**, gana en **>= 19** de las que entren y q < 0.05 -> **"la geometría hace falta"**; mediana **<= −0.05** -> **"la geometría estorba"**; `abs(mediana) < 0.02` -> **"la geometría no hace falta: basta el coseno"**; en medio -> "intermedio" |
| **V2** | `acc_bal(RC)` − `acc_bal(R0)` | mediana **>= +0.05** con q < 0.05 -> **"el coseno solo ya le gana a la banda desplegada"**; `abs(mediana) < 0.02` -> **"el coseno solo no compra nada"**; en medio -> "intermedio" |

V1 es el contraste que decide qué se recomienda. V2 dice **cuánto del positivo de la nota 45 es del
coseno**, que es la parte barata y siempre disponible.

Descriptivo y sin p: la tabla de las cuatro reglas por brazo y conjunto, y la repetición de V1 sobre
`asym_s` (mismas secuencias, no entra en la familia y se dice).

## 4. Estimaciones, etiquetadas como estimaciones

- **Predicción arriesgada: V1 sale "intermedio" con mediana entre +0.02 y +0.06, y V2 sale positivo
  con mediana entre +0.06 y +0.15.** O sea: espero que **la mayor parte** del efecto de las notas 44 y
  45 sea del coseno, y que la geometría añada poco pero no cero. Razón: la nota 43 midió que el
  coseno solo ya vale `auc_pres` 0.781 y que la combinación sube a 0.862, o sea el coseno pone la
  mayor parte del nivel.
- `acc_bal` de RD sola: **0.55 a 0.68**. Es un canal de segundo orden y como regla debería ser flojo.
- Si V1 sale "la geometría no hace falta", la recomendación desplegable del arco pasa a ser una puerta
  sobre `z(conf_cos)`, que además **sí existe en los primeros 30 fotogramas** y arreglaría de paso el
  aviso 3 de la nota 43. Sería el mejor desenlace posible para el despliegue y el peor para la
  historia que cuenta la nota 43. Se reportará sin adornos.

## 5. Autocomprobante

`analysis/gate_ablation.py --self-check` debe reproducir, antes de imprimir nada nuevo:

- La banda de `conf` en UAV123 `asym_b`: **0.3964 / 0.7302**.
- `acc_bal(RN)` − `acc_bal(R0)` sobre TLP `asym_b`: mediana **+0.092**, gana **19** de **26** — la
  nota 44 — y sobre TLP `asym_s`: mediana **+0.120**, gana **19** de **27** — la nota 45. Si no salen
  las dos, el módulo no es el mismo y la tanda no se reporta.
- Una regla comparada consigo misma da diferencia 0 exacta en las 27.

## 6. Verificación visual

**Obligatoria.** Un fotograma donde **RN y RC discrepan** y RN acierta, de la secuencia donde V1 sea
mayor, junto a uno donde acierten las dos. Si V1 sale "la geometría no hace falta", entonces el
fotograma pedido es el inverso: donde **RC acierta y RN no**, para ver qué rompe la geometría.

Si no existe ningún fotograma donde discrepen, se dice y eso **es** el resultado.

## 7. Reglas de veredicto

1. Las definiciones del §2 son las del código, sellado con este documento. Prosa contra código
   discrepante es **fallo de proceso: se anota, no se resuelve a posteriori**. Van doce en el barrido.
2. **Nada se ajusta sobre TLP.** Las constantes son las de la nota 44, sin tocar.
3. Los brazos no se juntan para ganar n (regla heredada de la nota 45).
4. Ninguna secuencia se retira después de ver su número.
5. Si n cae por debajo de 25 en alguna celda, esa celda es **descriptiva** y se dice.
6. No se toca ningún módulo anterior de `analysis/`.
7. Los ledgers del proyecto y `proof/` no se tocan.

## 8. Resultados

| id | contraste | conjunto | n | mediana | p Holm | veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| V1 | `acc_bal(RN)` − `acc_bal(RC)` | TLP `asym_b` | 26 | +0.002 (gana 13/26) | 7.8e-01 | la geometría no hace falta: basta el coseno |
| V2 | `acc_bal(RC)` − `acc_bal(R0)` | TLP `asym_b` | 25 | +0.066 (gana 14/25) | 3.8e-01 | intermedio |

V1 cae en la banda `abs(mediana) < 0.02`: es el desenlace que el §4 anunció como el mejor para el
despliegue y el peor para la historia de la nota 43. Por columnas en TLP `asym_b`: R0 0.668,
RC 0.740, RD 0.746, RN 0.720. Las tres estimaciones del §4 fallaron (V1 por abajo, V2 en el punto
pero sin q, y RD sola salió 0.746 contra el 0.55-0.68 estimado). Verificación visual invertida según
el §6, sobre `Billiards2` (f609 contra f812): la deformación hunde igual un fotograma ausente y uno
presente, que es el mecanismo del cero. Lectura completa en
[`46-la-geometria-no-hace-falta-basta-el-coseno.md`](46-la-geometria-no-hace-falta-basta-el-coseno.md).
