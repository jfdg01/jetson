# La geometría no hace falta: basta el coseno

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T09:14Z -> 2026-08-05T09:22Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de JSON ya commiteados.
**Datos:** `raw/asym-lt/` (calibración, 33 de UAV123), `raw/tlp-presence27/` (evaluación, 27 de TLP).
**Código:** `analysis/gate_ablation.py`, pre-registro en
[`PREREG-la-ablacion-de-la-puerta.md`](PREREG-la-ablacion-de-la-puerta.md) (sellado 09:14Z).

## 1. Por qué existe esta tanda

Las notas 44 y 45 midieron la puerta sobre `s_nuevo` = `z(conf_cos) + z(deform)` contra la banda
desplegada sobre `conf`, y la 45 dio el primer positivo del arco. Pero **el listón de las dos era
`conf`**, nunca el coseno solo. Eso deja sin contestar la única pregunta que decide qué se
recomienda desplegar: **¿hace falta el canal geométrico, o basta con `z(conf_cos)`?**

No es una duda ociosa. La deformación cuesta algo real: **no existe en los primeros 30 fotogramas**
(necesita una mediana de áreas previas) y obliga a mantener un histórico. Si no compra nada, la
recomendación del arco se simplifica a una regla sobre el coseno, disponible desde el fotograma 1.

Esta ablación va contra el resultado que más me gusta del arco, que es exactamente cuándo hay que
hacerla.

## 2. Qué se midió y con qué comando

Cuatro reglas, la **misma receta** (percentil 10 de los presentes, 95 de los ausentes, ajustada en
`asym_b` sobre UAV123 y congelada), evaluadas sobre **los mismos fotogramas**:

- **R0** sobre `conf` — la banda desplegada, 0.3964 / 0.7302.
- **RC** sobre `z(conf_cos)` sola.
- **RD** sobre `z(deform)` sola.
- **RN** sobre `s_nuevo` = RC + RD — la de las notas 44 y 45, sin cambios.

```
.venv-ft/bin/python analysis/gate_ablation.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check
```

El autocomprobante del §5 del pre-registro pasa: banda de `conf` 0.3964 / 0.7302, `RN` − `R0`
reproduce la nota 44 (n 26, mediana +0.092, gana 19) y la nota 45 (n 27, +0.120, gana 19), y una
regla contra sí misma da diferencia 0 exacta en las 27.

**Un detalle heredado, no un fallo nuevo.** La banda de `conf` se ajusta sobre **todos** los
fotogramas contestados, mientras que las otras tres sólo pueden ajustarse donde su canal existe.
Ésa es la resolución escrita del fallo de proceso 12 (§2 del pre-registro de la nota 45), adoptada
antes de correr aquella tanda; aquí se aplica tal cual. El autocomprobante falló la primera vez por
no aplicarla, y se corrigió a la regla ya escrita, no a una nueva.

Umbrales congelados: R0 +0.396/+0.730, RC −1.083/+0.645, RD −0.289/+0.432, RN −1.174/+0.803.

## 3. La tabla

| brazo | conjunto | regla | n | decidido | `acc_bal` | `acc_abs` | sin `acc_bal` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `asym_b` | TLP | R0 | 27 | 0.312 | 0.668 | 0.856 | 1 |
| `asym_b` | TLP | **RC** | 27 | 0.337 | **0.740** | 1.000 | 1 |
| `asym_b` | TLP | RD | 27 | 0.252 | 0.746 | 0.932 | 0 |
| `asym_b` | TLP | RN | 27 | 0.362 | 0.720 | 1.000 | 0 |
| `asym_s` | TLP | R0 | 27 | 0.314 | 0.598 | 0.824 | 0 |
| `asym_s` | TLP | RC | 27 | 0.318 | 0.671 | 1.000 | 3 |
| `asym_s` | TLP | RD | 27 | 0.258 | 0.741 | 0.905 | 0 |
| `asym_s` | TLP | RN | 27 | 0.345 | 0.766 | 1.000 | 0 |
| `asym_b` | UAV123 | R0 | 33 | 0.238 | 0.697 | 0.998 | 1 |
| `asym_b` | UAV123 | RC | 33 | 0.316 | 0.604 | 1.000 | 5 |
| `asym_b` | UAV123 | RD | 33 | 0.220 | 0.718 | 0.965 | 1 |
| `asym_b` | UAV123 | RN | 33 | 0.374 | 0.736 | 1.000 | 1 |

Familia Holm de 2, pareada por secuencia, sólo sobre TLP `asym_b`:

| id | contraste | n | gana | mediana | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **V1** | `acc_bal(RN)` − `acc_bal(RC)` | 26 | 13/26 | **+0.002** | 7.8e-01 | 7.8e-01 | **la geometría no hace falta: basta el coseno** |
| **V2** | `acc_bal(RC)` − `acc_bal(R0)` | 25 | 14/25 | +0.066 | 1.9e-01 | 3.8e-01 | intermedio |

Descriptivo, fuera de la familia y sin veredicto: V1 repetido en `asym_s`, mismas 27 secuencias —
n 24, mediana +0.014, gana 15.

**V1 cae en la banda `abs(mediana) < 0.02` del pre-registro.** El veredicto se aplica mecánicamente
y es el que el §4 del pre-registro anunció como "el mejor desenlace posible para el despliegue y el
peor para la historia que cuenta la nota 43". Se reporta sin adornos.

## 4. Estimación contra realidad

El §4 del pre-registro predijo, por escrito y antes de correr:

| predicción | realidad |
| --- | --- |
| V1 "intermedio", mediana entre **+0.02 y +0.06** | **+0.002**, fuera del rango por abajo: "no hace falta" |
| V2 positivo, mediana entre **+0.06 y +0.15** | **+0.066**, dentro del rango, pero q 3.8e-01 lo deja en "intermedio" |
| `acc_bal` de RD sola entre **0.55 y 0.68** | **0.746** en TLP `asym_b`, muy por encima |

Dos estimaciones falladas y las dos informativas. La de V1 falla en la dirección que importa: yo
esperaba que la geometría añadiera poco pero no cero, y añade cero. La de RD falla más aún: el canal
que daba por "de segundo orden" es, **solo**, la mejor de las cuatro reglas en `acc_bal` mediana
(0.746) — a costa de decidir menos que ninguna (0.252 contra 0.362 de RN).

## 5. Verificación visual

Hecha, y el §6 del pre-registro la invirtió automáticamente al salir V1 "no hace falta": el
fotograma pedido es donde **RC acierta y RN no**, para ver qué rompe la geometría. La secuencia con
V1 mayor es `Billiards2` (+0.486, a favor de RN).

```
.venv-ft/bin/python analysis/peek.py raw/tlp-presence27/asym_b__Billiards2.json 609 812 --out /tmp/n46_billiards2.png
```

- **f609, ausente, RN −8.364 (RC −0.561, RD −7.804).** La caja del seguidor ocupa un cuarto del
  fotograma sobre una persona que cruza. `conf` 0.398, apenas por encima de `tau_lo` = 0.3964, o sea
  la banda desplegada lo llama presente por los pelos. RN lo hunde por la geometría. Éste es el caso
  a favor de la geometría, y es real.
- **f812, presente, RN −8.053 (RC +1.124, RD −9.177).** Aquí RC acierta y RN no: el coseno dice
  presente con margen y la deformación lo hunde igual de fuerte que en el fotograma ausente. La caja
  del seguidor es diminuta y está sobre una cara del fondo, mientras la verdad-terreno (verde) está
  en la bola blanca abajo a la izquierda.

Lo que la imagen enseña y la tabla no: **`|log(area/mediana)|` no distingue "la caja se fue" de "la
caja se fue estando el objetivo"**. Los dos fotogramas dan RD ≈ −8, uno con objetivo y otro sin él.
Ese es el mecanismo exacto por el que V1 sale cero: la geometría aporta señal de anomalía, pero no
señal de **presencia**, y el signo de sus errores se cancela.

Segundo aviso que sólo se ve en la imagen: en f812 **RC acierta la presencia con la caja fuera del
objetivo**. Acertar presencia no es acertar objetivo, y ninguna de las cuatro reglas mide lo segundo.

## 6. Cómo no sobreleer esta tabla

1. **V1 es un nulo acotado, no una equivalencia.** Con n 26 el intervalo compatible con estos datos
   incluye ganancias de la geometría del orden de ±0.05 de `acc_bal`. Lo que se descarta es un efecto
   grande, no un efecto.
2. **La n no puede crecer.** Como fijó la nota 45, sólo 27 de las 48 secuencias de TLP tienen
   fotogramas ausentes, y en UAV123 las 33 usadas son todas. Este nulo se queda con esta potencia.
3. **V2 no dice que el coseno no sirva.** Mediana +0.066 con q 3.8e-01: el punto está donde la
   predicción, la potencia no llega. Es el mismo patrón que la nota 44.
4. **Las n bajan y no son las mismas por fila.** V1 va sobre 26 y V2 sobre 25 de las 27, porque
   `acc_bal` es NaN cuando una clase no se decide nunca; RC lo hace en 1 secuencia de TLP `asym_b`,
   en 3 de `asym_s` y en **5** de UAV123. Ese NaN es una debilidad de RC que la mediana no cobra.
5. **`acc_abs` = 1.000 en RC y RN es artefacto de mediana**, igual que en la nota 44: más de la mitad
   de las secuencias aciertan todos los ausentes que deciden, no todas.
6. **Los tres brazos-conjuntos son las mismas secuencias.** La fila de `asym_s` no es réplica
   independiente (regla 3, heredada de la nota 45) y por eso va sin p.
7. **`decidido` sigue en torno a 0.3**, o sea las cuatro reglas se abstienen en dos de cada tres
   fotogramas. Nada de esta tabla es una puerta que decida siempre.

## 7. Qué no se midió

- Nada sobre **acierto de caja**: todas las métricas son de presencia. El §5 enseña un acierto de
  presencia con la caja fuera del objetivo.
- Nada sobre **coste en el dispositivo** de cada regla. La ventaja de RC que motiva la ablación
  —existe desde el fotograma 1— es estructural, no medida aquí en milisegundos.
- Ninguna otra forma del canal geométrico: sólo `|log(area/mediana de 30)|`. Un canal geométrico
  **con signo** (distinguir hinchazón de colapso) no se ha probado y el §5 sugiere que es justo lo
  que le falta.
- Ningún seguidor fuera de `asym_b` y `asym_s`, ningún conjunto fuera de UAV123 y TLP.

## 8. Interpretación, marcada como interpretación

Lectura mía, no medida: **el arco tenía dos ingredientes y sólo uno era el activo.** El coseno
contra la plantilla del fotograma 0 es lo que lleva la señal de presencia; la deformación aporta un
detector de anomalía cuyo error no está alineado con la pregunta, y al sumarlos con peso 1 lo que
gana en los ausentes lo pierde en los presentes. La tabla es compatible con eso: RC 0.740 y RN 0.720
en TLP `asym_b`, RD sola alta pero decidiendo poco.

Si tuviera que recomendar algo desplegable hoy, sería **una puerta sobre `z(conf_cos)`**, no sobre
`s_nuevo`: mismo `acc_bal` dentro del ruido, un canal menos que mantener y disponible desde el primer
fotograma — lo que además retiraría el aviso 3 de la nota 43. La reserva es el punto 4 del §6: RC se
queda sin `acc_bal` más a menudo, y antes de recomendarla habría que mirar ese modo de fallo.

**Corrección a notas anteriores.** Donde la nota 43 presenta el canal geométrico como la mitad del
mecanismo, y donde las notas 44 y 45 atribuyen su ganancia a `s_nuevo` como conjunto, hay que leer:
la ganancia medida contra `conf` es compatible con venir **entera** del coseno; el aporte de la
geometría por encima del coseno se midió aquí y es +0.002.

Lo que **no** queda tocado: el positivo de la nota 45 sigue siendo válido como estaba enunciado
—`s_nuevo` congelado le gana a la banda desplegada en el otro brazo— y su aviso sobre la n sigue
mandando. Lo que cambia es a qué se le atribuye.
