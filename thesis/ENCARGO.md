# El encargo: la tesis entera

El agente escribe la tesis de máster entera, de la introducción a los anexos, tan bien como para defenderla. El autor la lee después, la cambia y la hace suya. Una sesión empieza cuando el autor dice «continúa con la tesis», y sigue sección tras sección sin preguntar.

En esta rama, `feat/tesis-borrador`, este encargo gana a tres reglas del repo: la de una sección acotada cada vez de `guia-de-estilo.md`, la del approved para cada texto, y la que manda el trabajo a las issues.

## Antes de escribir

1. Comprueba que la rama es `feat/tesis-borrador`, y corre `make test`.
2. Mira `git status` y `git log -5`: una sesión cortada deja su sección a medias sin commit. Acábala.
3. Lee `decisiones-y-puntos-flojos.md`, `guia-de-estilo.md` y `indice.md`.
4. Toma la primera sección pendiente en este orden: capítulo 5, 4, 2, 3, 1, 6, anexos, y al final el resumen y el *summary*.

## Cada sección

1. Lee solo las fuentes que `indice.md` da para la sección. En el capítulo 5, el README de cada campaña manda sobre los resúmenes de `docs/`.
2. Escribe la sección en su archivo de `capitulos/`, bajo su título. Un bloque del capítulo 5 es un `####`.
3. Corre `make tesis`, y abre con Read las páginas nuevas del PDF y cada figura que el texto describe.
4. Lanza dos agentes nuevos en paralelo, que solo leen:
   - **Los datos:** compara cada número con el README de su campaña y con `claims.json`, y cada cita con su fuente. Devuelve cada fallo con la frase y el dato correcto.
   - **El tribunal:** lee la sección como un miembro del tribunal que no conoce el proyecto. Devuelve lo que no se entiende, lo que se afirma sin prueba, lo que falta y la pregunta que haría en la defensa.
5. Corrige los fallos, y repite la revisión que falló. Un fallo que sigue tras la segunda vez va a los puntos flojos, y la sección avanza.
6. Pon la sección en **borrador del agente** en `indice.md`, y haz un commit. El commit lleva la sección, el índice, las decisiones y `refs.bib`; el script y la imagen de una figura van en su propio commit.

Con todas las secciones escritas, las mismas dos revisiones leen la tesis entera: buscan contradicciones entre capítulos, términos con dos nombres, siglas sin definir y repeticiones.

## Las reglas

- **Todo se queda en este ordenador.** `jfdg01/jetson` es público: esta rama no lleva push, y su texto no va a una issue, a un comentario ni a un servicio externo.
- **Las decisiones de contenido las toma el agente.** Cada una entra en `decisiones-y-puntos-flojos.md` con su razón.
- **Los experimentos están congelados.** El trabajo usa los datos que hay, sin correr nada en la placa. Un dato que falta se dice en el texto, y va a los puntos flojos.
- **Los datos son enlaces a `~/jetson`.** Escribir en un archivo enlazado cambia el original. Lo nuevo va en `capitulos/`, en `figuras/` o en `/tmp`.
- **La calidad va antes que la extensión.** La tesis no tiene un mínimo de páginas.
- **Una referencia nueva se comprueba en su fuente original**, abierta en la web, antes de entrar en `refs.bib`.
- **Una figura nueva sale de datos del repo**, con su script y su PNG en `figuras/`, y con el texto en español.
- **`main`, `sudo`, los datos y el dinero quedan fuera:** sin commits en `main`, sin borrar datos y sin gastos.

## El formato

Los capítulos son Markdown para `md-to-pdf` (`~/md-to-pdf/README.md`). `make tesis` los une en `capitulos/tesis.pdf`.

- El número de un capítulo o de una sección lo pone la herramienta. Un título sin número, como el resumen, es un `######`.
- Cada figura, tabla y bloque de código lleva `<!-- caption: … -->` encima, y el texto lo cita con `[[fig-5-1]]`, `[[tab-5-1]]` o `[[code-5-1]]`. El primer número es el del capítulo.
- Una referencia es `[@clave]`, con la clave de `refs.bib`.
- La ruta de una imagen parte de `capitulos/`.

## El fin de una sesión

El último mensaje da el PDF, las secciones acabadas, las que quedan, y lo nuevo de `decisiones-y-puntos-flojos.md`.
