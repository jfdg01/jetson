# El signo sí separa los dos fotogramas, y aun así la regla se hunde

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T09:25Z -> 2026-08-05T09:33Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de JSON ya commiteados.
**Datos:** `raw/asym-lt/` (calibración, 33 de UAV123), `raw/tlp-presence27/` (evaluación, 27 de TLP).
**Código:** `analysis/signed_geom.py`, pre-registro en
[`PREREG-la-geometria-con-signo.md`](PREREG-la-geometria-con-signo.md) (sellado 09:25Z).

## 1. Por qué existe esta tanda

La nota 46 midió que el canal geométrico no aporta nada sobre el coseno (+0.002) y su §5 dio el
mecanismo mirando la imagen: `|log(area/mediana)|` hunde igual un fotograma ausente que uno presente.
El valor absoluto borra la dirección. La hipótesis obvia y barata: **con signo, el canal sí llevaría
señal de presencia.** Ésta es la tanda que la pone a prueba, con la misma receta, los mismos
fotogramas y las mismas constantes congeladas.

Y el segundo residuo, de despliegue: la nota 46 recomienda `z(conf_cos)` sola pero deja escrito que
RC **se queda sin `acc_bal`** en más secuencias que RN. Aquí se cuenta.

## 2. Qué se midió y con qué comando

`g_sig` = `log(area / mediana de las 30 áreas anteriores)`, **sin valor absoluto**, misma ventana,
misma población de fotogramas, `z` ajustada en `asym_b`/UAV123 (media +0.0195, desviación 0.6714).
Dos reglas nuevas con la receta de siempre (percentil 10 de los presentes, 95 de los ausentes,
ajustada en UAV123 y congelada): **RG** sobre `z(g_sig)` sola y **RS** = `z(conf_cos) + z(g_sig)`.
Las cuatro de la nota 46 se reimprimen sin tocar.

```
.venv-ft/bin/python analysis/signed_geom.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check
```

El autocomprobante del §5 pasa: banda de `conf` 0.3964 / 0.7302, V1 y V2 de la nota 46 reproducidas
(+0.002 en 26 secuencias, +0.066 en 25), y `|g_sig|` ordena igual que el canal sin signo en las 27
(Spearman 0.999996; los empates del canal normalizado se parten por redondeo, ningún par queda
desordenado).

**Fallo de proceso 13.** El §3 del pre-registro escribió **una sola etiqueta** para el umbral de U1 y
U3 (`abs(mediana) >= 0.05` -> "el signo rescata la geometría"), pensando el veredicto en la dirección
favorable y dejando la dirección como una coletilla. Aplicada mecánicamente a una mediana **negativa**
imprime "el signo rescata la geometría (dirección EN CONTRA)", que es literalmente lo contrario de lo
que dice el número. **La etiqueta estaba mal escrita, no el umbral.** Se anota como fallo, no se
reescribe la regla: el número que manda es la mediana y su signo, y el título de esta nota los dice.
Van trece en el barrido.

## 3. La tabla

Seis reglas, TLP `asym_b` es quien lleva la p. Umbrales congelados: R0 +0.396/+0.730,
RC −1.083/+0.645, RD −0.289/+0.432, RN −1.174/+0.803, **RG −0.423/+4.615**, **RS −1.248/+3.788**.

| brazo | conjunto | regla | n | decidido | `acc_bal` | `acc_abs` | sin `acc_bal` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `asym_b` | TLP | R0 | 27 | 0.312 | 0.668 | 0.856 | 1 |
| `asym_b` | TLP | RC | 27 | 0.337 | 0.740 | 1.000 | 1 |
| `asym_b` | TLP | RD | 27 | 0.252 | 0.746 | 0.932 | 0 |
| `asym_b` | TLP | RN | 27 | 0.362 | 0.720 | 1.000 | 0 |
| `asym_b` | TLP | **RG** | 27 | **0.102** | **0.500** | 1.000 | 1 |
| `asym_b` | TLP | **RS** | 27 | **0.055** | **0.500** | 1.000 | 1 |
| `asym_s` | TLP | RG | 27 | 0.101 | 0.500 | 1.000 | 3 |
| `asym_s` | TLP | RS | 27 | 0.061 | 0.500 | 1.000 | 3 |
| `asym_b` | UAV123 | RG | 33 | 0.099 | 0.500 | 1.000 | 5 |
| `asym_b` | UAV123 | RS | 33 | 0.079 | 0.500 | 1.000 | 5 |

(Las filas de R0, RC, RD y RN en `asym_s` y UAV123 son las de la nota 46, sin cambios.)

Familia Holm de 2, pareada por secuencia, TLP `asym_b`:

| id | contraste | n | del lado de la mediana | mediana | p | p Holm |
| --- | --- | --- | --- | --- | --- | --- |
| **U1** | `acc_bal(RS)` − `acc_bal(RC)` | 26 | 22/26 | **−0.250** | 5.2e-05 | 5.2e-05 |
| **U3** | `acc_bal(RG)` − `acc_bal(RD)` | 26 | **26/26** | **−0.281** | 3.0e-08 | 6.0e-08 |

**Las dos cruzan el umbral de efecto y de q, y las dos en contra.** El signo no rescata la geometría:
la empeora, y con el efecto más grande y la p más pequeña de todo el arco. U3 pierde en **las 26
secuencias sin excepción**. Descriptivo, fuera de la familia: U1 en `asym_s` da −0.249 sobre 23.

**U2, conteos crudos de secuencias sin `acc_bal`** (una clase nunca decidida) sobre las tres celdas,
87 secuencias en total: **R0 2, RC 9, RD 1, RN 1, RG 9, RS 9.**

## 4. El mecanismo, que está en los umbrales

`acc_bal` mediana **exactamente 0.500** en las seis celdas de RG y RS no es "acierta la mitad": es que
la regla apenas decide. `decidido` cae a 0.102 en RG y a **0.055** en RS, contra 0.337 de RC.

La causa está en el umbral: **`tau_hi` de RG sale +4.615**, más de seis desviaciones por encima de la
media del canal, porque el percentil 95 de `g_sig` **sobre los fotogramas ausentes** se lo lleva la
cola de hinchazón — cuando el objetivo se va, la caja explota y `log(area/mediana)` se dispara a
valores enormes. La receta de percentiles, que funciona con un canal donde ausente significa "valor
bajo", se rompe con un canal donde ausente significa "valor extremo **en los dos sentidos**". Al
sumarlo al coseno, RS hereda el umbral roto y decide todavía menos.

O sea: el valor absoluto de la nota 43 no era un descuido, era **lo que hacía el canal utilizable con
esta receta**. Quitarlo no revela información escondida; rompe el ajuste de la banda.

## 5. Verificación visual

Hecha, sobre los **mismos dos fotogramas de `Billiards2`** que la nota 46 (imagen abierta y descrita
allí; aquí sólo se añaden los valores del canal nuevo, así que no hay render nuevo de esta tanda).

| fotograma | verdad | `g_sig` | RG | RD | RC | RS |
| --- | --- | --- | --- | --- | --- | --- |
| f609 | **ausente** | **+5.042** | +7.481 | −7.804 | −0.561 | +6.920 |
| f812 | **presente** | **−5.880** | −8.787 | −9.177 | +1.124 | −7.663 |

**El signo separa estos dos fotogramas, y con margen enorme:** +5.042 contra −5.880, donde el canal
sin signo daba −7.8 y −9.2, o sea casi lo mismo. La imagen y el número coinciden: el ausente es una
hinchazón (la caja ocupa un cuarto del fotograma), el presente es un colapso (la caja es diminuta y
está en el fondo).

Y sin embargo el signo va **al revés** de lo que la receta necesita: ausente sale **alto** y presente
**bajo**, mientras la banda asume que alto es presente. Por eso RG y RS no sólo no ganan, sino que en
los fotogramas que sí deciden **aciertan al revés**, y los umbrales inflados esconden ese error
detrás de la abstención.

Esto es lo que el §2 del pre-registro dejó sellado por escrito antes de correr ("una ganancia grande
con el signo invertido sería igual de informativa y la regla desplegable sería `−z(g_sig)`"). La
ganancia grande está —U3 pierde en 26 de 26— pero **no es una ganancia con el signo cambiado**: RG
decide tan poco que invertirlo no arregla la cobertura, sólo la mitad de un 10% de fotogramas.

## 6. Estimación contra realidad

| predicción del §4 | realidad |
| --- | --- |
| U1 "intermedio", `abs(mediana)` entre 0.02 y 0.05, **signo negativo** | **−0.250**: signo acertado, magnitud errada por un factor de 5 |
| U3 entre −0.10 y 0.00 | **−0.281**, casi el triple del extremo estimado |
| U2: RC pierde `acc_bal` en 8 a 12 de 87, RN en 0 a 3 | **RC 9, RN 1**: las dos dentro |

La dirección la acerté y el tamaño no, por el mismo error dos veces: di por hecho que el problema
sería de información del canal, y es de **ajuste del umbral**. El razonamiento escrito en el §4 ("el
valor absoluto suele destruir información") apuntaba al sitio equivocado.

## 7. Cómo no sobreleer esta tabla

1. **Esto mide la regla, no el canal.** `g_sig` con la receta de percentiles fracasa; `g_sig` como
   canal para un clasificador que no asuma monotonía **no se ha medido aquí**. La tabla no autoriza
   "la geometría con signo no lleva información" — el §5 enseña justo lo contrario en dos fotogramas.
2. **`acc_bal` 0.500 con `decidido` 0.055 casi no es una medida.** Con el 5% de fotogramas decididos,
   la mediana por secuencia es ruido con forma de número.
3. **U1 y U3 son las mismas 26 secuencias** que todo el arco, y `asym_s` son las mismas otra vez
   (regla 3). La p pequeña es de un efecto grande en una n que no puede crecer, no de más datos.
4. **U2 es un conteo, no un contraste**: 9 contra 1 sobre 87 secuencias, sin p y sin intervalo. Dice
   que el modo de fallo de RC existe y es tres veces el de R0, no cuánto cuesta.
5. Las filas viejas de la tabla son **copia** de la nota 46, no una medida nueva.

## 8. Qué no se midió

- **`auc_pres(g_sig)`**, que es la medida que separaría "el canal no informa" de "la receta no le
  vale". Es el experimento siguiente evidente y cuesta cero.
- Cualquier otra forma de umbral para un canal de dos colas: por ejemplo `|z|` con dos bandas, o el
  percentil sobre los presentes en vez de los ausentes.
- Otra vez, nada sobre acierto de caja: todo es presencia.
- Coste en milisegundos de cada regla en el dispositivo.
- **Sin render nuevo en esta tanda**: la verificación visual reutiliza la imagen de la nota 46.

## 9. Interpretación, marcada como interpretación

Lectura mía: el arco lleva tres notas confundiendo dos preguntas, **"¿este canal informa?"** y
**"¿esta receta de banda sabe usarlo?"**. La nota 43 midió lo primero con AUC y salió bien; las notas
46 y 47 miden lo segundo y sale mal, primero por cancelación (sin signo) y ahora por umbral (con
signo). El §5 de esta nota es la evidencia más directa de que la información está ahí y que lo que
falla es la envoltura.

Eso **no** cambia la recomendación desplegable de la nota 46 —una puerta sobre `z(conf_cos)`—, pero
sí cambia el residuo: lo que queda abierto no es "probar más canales geométricos" sino **"probar otra
forma de puerta"**, empezando por medir `auc_pres(g_sig)` para saber si merece la pena.

**Corrección a la nota 46.** Donde su §7 dice que un canal geométrico con signo "es justo lo que le
falta", hay que leer: con la receta de percentiles actual, el signo **empeora** la regla (−0.250 y
−0.281, q < 1e-4). La intuición del mecanismo era correcta a nivel de fotograma y equivocada a nivel
de regla.
