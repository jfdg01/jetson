# El nivel del canal era señal, no estorbo

Parte de [`../README.md`](../README.md).

**Cuándo:** 2026-08-05T09:33Z -> 2026-08-05T09:44Z (Madrid).
**Coste:** 0 corridas, **0.00 h de dispositivo**. Reanálisis de JSON ya commiteados.
**Datos:** `raw/asym-lt/` (calibración, 33 de UAV123), `raw/tlp-presence27/` (evaluación, 27 de TLP).
**Código:** `analysis/warm_offset.py`, pre-registro en
[`PREREG-el-umbral-relativo-a-la-secuencia.md`](PREREG-el-umbral-relativo-a-la-secuencia.md)
(sellado 09:33Z).

## 1. Por qué existe esta tanda

La nota 48 cerró el residuo de "más canales" —tres medidos, ninguno cobra— y dejó otro escrito:
**otra forma de puerta**, con umbral relativo a la propia secuencia en vez de una constante global.
Su argumento era fuerte: los canales informan (`abs(auc−0.5)` de 0.325 el coseno y 0.306 la
geometría) y aun así las reglas ganan +0.002, luego la pérdida está en la envoltura.

La versión causal de ese umbral es la única que vale y es además gratis de justificar: **centrar cada
canal por su mediana sobre los primeros K fotogramas contestados del clip y excluir esos K de la
evaluación.** No usa futuro, y es exactamente la premisa de la Parte V — la ventana previa al prompt
es cómputo que el seguidor ya está gastando. Es la primera puerta del arco que no es una constante
global.

## 2. Qué se midió y con qué comando

**K = 100**, fijado en el pre-registro y no barrido (barrer K sería ajustar sobre el conjunto de
evaluación, regla 2). Por secuencia y canal, desplazamiento = mediana del canal sobre esos 100
fotogramas; el canal centrado es `canal − desplazamiento`. Los 100 se quitan de la evaluación **en
las cinco reglas**, centradas y sin centrar, así que el contraste va sobre los mismos fotogramas.

- **RC** = `z(conf_cos)`, **RD** = `z(deform)` — sin centrar, la referencia.
- **RCr**, **RDr** — los mismos, centrados.
- **R0** = `conf` con la banda desplegada, de referencia.

```
.venv-ft/bin/python analysis/warm_offset.py --fit raw/asym-lt --eval raw/tlp-presence27 --self-check
```

El autocomprobante del §5 pasa: banda de `conf` 0.3964 / 0.7302, con desplazamiento **cero** forzado
las reglas centradas coinciden con las suyas en las 27 secuencias (o sea, el centrado es la única
diferencia entre RC y RCr), y el desplazamiento de un canal constante sale su propio valor.

## 3. La tabla

Umbrales congelados: R0 +0.396/+0.730, RC −1.114/+0.600, RD −0.288/+0.433, **RCr −1.572/+0.322**,
**RDr −0.577/+0.466**.

| brazo | conjunto | regla | n | decidido | `acc_bal` | `acc_abs` | sin `acc_bal` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `asym_b` | TLP | R0 | 27 | 0.313 | 0.672 | 0.861 | 1 |
| `asym_b` | TLP | RC | 27 | 0.335 | **0.753** | 1.000 | 1 |
| `asym_b` | TLP | RD | 27 | 0.253 | 0.741 | 0.947 | 0 |
| `asym_b` | TLP | **RCr** | 27 | **0.201** | **0.500** | 1.000 | **5** |
| `asym_b` | TLP | **RDr** | 27 | **0.103** | **0.500** | 1.000 | 0 |
| `asym_s` | TLP | RCr | 27 | 0.227 | 0.500 | 1.000 | 4 |
| `asym_s` | TLP | RDr | 27 | 0.102 | 0.500 | 1.000 | 0 |
| `asym_b` | UAV123 | RCr | 30 | 0.216 | 0.500 | 1.000 | 6 |
| `asym_b` | UAV123 | RDr | 30 | 0.112 | 0.500 | 1.000 | 1 |

(Las filas de UAV123 salen sobre 30 secuencias, no 33: `uav6` no llega a 100 fotogramas contestados,
y `person9` y `uav2` se quedan por debajo del mínimo de 5+5 al quitar los 100 primeros. En TLP no
cae ninguna.)

Familia Holm de 2, pareada por secuencia, TLP `asym_b`:

| id | contraste | n | gana | mediana | p | p Holm | veredicto (regla congelada) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Y1** | `acc_bal(RCr)` − `acc_bal(RC)` | **21** | 5/21 | **−0.089** | 8.6e-02 | 8.6e-02 | **descriptivo**: n < 25 (regla 5) |
| **Y2** | `acc_bal(RDr)` − `acc_bal(RD)` | 27 | 2/27 | **−0.241** | 1.3e-06 | 2.6e-06 | **centrar empeora la puerta de la geometría** |

`decidido` mediano en las secuencias del contraste: Y1 0.351 (RCr) contra 0.416 (RC); Y2 0.103 (RDr)
contra 0.253 (RD).

**Y1 se queda sin veredicto por una razón que ya es el resultado:** su n cae de 27 a **21** porque
RCr pierde `acc_bal` en 5 secuencias, cinco veces más que RC. La regla 5 del pre-registro obliga a
declararla descriptiva, y así se declara.

Descriptivo: **0 de 27** secuencias tienen la calibración contaminada (más de 50 ausentes entre los
100 primeros), y **0 de 27** caen por debajo del mínimo de 5+5 al quitar los 100.

Nota menor de forma: la etiqueta impresa por el código dice "la puerta del geometria" — el
pre-registro mandaba reutilizar la etiqueta cambiando la palabra, y sale sin concordancia. La
etiqueta no cambia de sentido, así que no es fallo de proceso; siguen siendo trece.

## 4. El mecanismo: el nivel era señal

`acc_bal` **0.500** con `decidido` 0.103 vuelve a ser la firma de la nota 47: la regla apenas decide.
Pero aquí la causa es la contraria y es más interesante.

La calibración **no está contaminada en ninguna secuencia**: los 100 primeros fotogramas contestados
son casi todos presentes en las 27. O sea, el desplazamiento que se resta es, casi exactamente, **el
nivel del canal cuando el objetivo está presente en esa secuencia**. Centrar por él manda ese nivel a
cero en todas las secuencias a la vez, que es justo lo que un umbral relativo pretende — y lo que
destruye es que ese nivel **es en sí mismo informativo**: una secuencia en la que el coseno se
mantiene alto es una secuencia en la que el seguidor va bien, y la banda global estaba explotando
esa diferencia entre secuencias, no sólo la diferencia dentro de cada una.

Se ve en los umbrales. La banda de RCr sale **−1.572/+0.322**, con zona de abstención más ancha que
la de RC (1.894 contra 1.714), porque al centrar cada secuencia por su propio nivel las poblaciones
de presentes y ausentes **se solapan más**, no menos, al juntarlas. El percentil 10 de los presentes
baja y el 95 de los ausentes también, y entre medias queda más hueco muerto: `decidido` cae de 0.335
a 0.201 en RCr y de 0.253 a 0.103 en RDr.

## 5. Estimación contra realidad

| predicción del §4 del pre-registro | realidad |
| --- | --- |
| Y1 "intermedio" positivo, mediana **+0.02 a +0.06** | **−0.089** y sin poder: intermedio sí, positivo no |
| Y2 positivo **por encima de +0.05** | **−0.241**, el segundo efecto más grande del arco y en contra |
| secuencias con calibración contaminada: **2 a 6** de 27 | **0** |
| secuencias que caen por debajo de 5+5: **0 a 3** de 27 | **0** en TLP (3 de 33 en UAV123) |

Fallé tres de cuatro y el razonamiento explica por qué: predije que la geometría ganaría más que el
coseno porque su nivel base depende del objeto, tratando ese nivel como **estorbo**. Es señal. El
mismo error de fondo que en la nota 47 —suponer que el problema estaba en el canal cuando estaba en
la envoltura— pero al revés: aquí toqué la envoltura y me llevé por delante información que la
envoltura sí estaba usando.

## 6. Cómo no sobreleer esta tabla

1. **Y1 no dice que centrar el coseno empeore.** Dice que con n 21 no se puede afirmar nada, y que la
   n cayó a 21 porque la regla centrada deja de decidir una clase entera en 5 secuencias. La
   dirección es negativa pero la celda es descriptiva por regla 5.
2. **Esto mide K = 100 con mediana, y nada más.** Otro K, otro estadístico (rango intercuartílico,
   percentil), o centrar **y** escalar, no están medidos. La tanda no autoriza "los umbrales
   relativos no funcionan", sólo "este umbral relativo no funciona".
3. **Las 27 secuencias son las de siempre** y `asym_s` son las mismas otra vez (regla 3): van sin p.
4. **Las filas sin centrar cambian un poco respecto a la nota 46** (RC 0.753 contra 0.740, R0 0.672
   contra 0.668) porque aquí se puntúan sólo los fotogramas posteriores a los 100 primeros. No es una
   medida nueva del mismo número: es el mismo número sobre menos fotogramas.
5. **`acc_bal` 0.500 con `decidido` 0.103 casi no es una medida**, igual que en la nota 47.

## 7. Qué no se midió

- **Sin verificación visual de esta tanda.** No hay píxeles nuevos: es una resta aritmética sobre
  canales ya medidos sobre fotogramas ya inspeccionados en las notas 46 y 47.
- Centrado con escala (dividir por la dispersión de los 100 primeros), que es la variante obvia que
  esta tanda deja abierta y no toca.
- Recalibrar la banda **por secuencia** en vez de recentrar el canal con una banda global. Son cosas
  distintas y aquí sólo se probó la segunda.
- Nada sobre acierto de caja; todo sigue siendo presencia. Ningún coste en milisegundos.

## 8. Interpretación, marcada como interpretación

Lectura mía: el arco se cierra donde estaba. Cuatro tandas seguidas —46 sin signo, 47 con signo, 48
en AUC, 49 con umbral relativo— y la recomendación desplegable no se ha movido ni una vez: **puerta
sobre `z(conf_cos)` con la banda global**, con el caveado de la nota 47 (RC se queda sin `acc_bal` en
9 de 87 secuencias contra 1 de RN).

Lo que esta tanda añade es un porqué que no estaba escrito: la banda global no es sólo la envoltura
barata, es que **parte de la señal vive entre secuencias y no dentro de ellas**. La nota 48 leyó los
0.325 de `abs(auc−0.5)` como información que la envoltura desperdicia; esta nota dice que al menos
una parte de esa información es precisamente el nivel que un umbral relativo borra. Las dos lecturas
conviven: el AUC por secuencia mide lo de dentro, la banda global cobra también lo de fuera.

Si alguien retoma esto, el candidato que queda **no** es otro umbral relativo sino una banda de dos
umbrales por secuencia calibrada igual (mismos 100 fotogramas, pero fijando la banda entera en vez de
recentrar el canal). Yo no lo pondría por delante de otras cosas: el arco lleva cuatro negativos y la
regla desplegable es la misma que al empezar.

**Sin corrección a notas anteriores.** No invalida ninguna medida previa; matiza la interpretación
del §8 de la nota 48 (dónde vive la información que la envoltura no cobra) sin contradecir su tabla.
