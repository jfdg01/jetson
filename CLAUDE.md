# CLAUDE.md

Repo de una tesis de máster sobre LLM locales en una Jetson Orin Nano 8 GB. La tesis es el único entregable, y su trabajo vive en el mapa `Mapa: escribir y entregar la tesis` (#10). Corre `make test` al empezar: una suite en verde es la condición para trabajar.

## Qué entra en la tesis

- Un resultado entra cuando representa al dron en vuelo: medido en la Jetson, con el vídeo a ritmo real, y con el VLM y el *tracker* cargados a la vez. Una medida sin esas condiciones entra solo como comparativa, y el texto lo dice. Lo demás se queda en `experiments/`.
- Los resultados van en el orden que le sirve al lector, y no en el orden en que se hicieron.
- Una corrección del autor sobre lo que quiere en la tesis entra en esta sección en el mismo turno.

## Los números de la tesis

- Comprueba un veredicto en `thesis/claims.json` y `thesis/stats-report.md` antes de citarlo, con sus caveats. Varios veredictos de la Parte V son etiquetas del run, sin inferencia a su n.
- Saca cada número del README de su campaña, `experiments/<campaign>/README.md`. Un resumen de otro doc puede estar viejo.
- Cada número lleva su máquina, su modo de potencia, sus flags y su contexto.
- Marca una estimación como estimación. Un resultado negativo entra con las mismas condiciones que uno positivo.
- La tesis defiende *maintain-and-deliver*, y no *select* (R-28, decisión del autor). Elegir entre candidatos entra como una propuesta medida, y no como un resultado.
- Los ID de los experimentos se citan tal cual, sin renumerar.
- Un negativo de un diseño que nunca podía llegar a alpha no es un hallazgo. `thesis/stats-report.md` marca si cada afirmación era alcanzable, y un negativo inalcanzable lleva ese caveat.
- Comprueba el párrafo, y no solo el número. Dos cifras ciertas juntas pueden decir algo falso, como 0,14 ms/frame de ByteTrack al lado de unos 160 ms/frame del carry de SAM2.
- Imprime el esquema de un JSON antes de leer un campo. Un nombre de campo adivinado da un número preciso y falso.
- Cita un texto por una frase entre comillas, y no por su número de línea.

## Mira la imagen

Una afirmación sobre lo que muestra un frame, una figura o un overlay lleva una imagen que abriste con Read. Aquí un render roto sale con exit 0: frames negros, cajas viejas, 300 frames idénticos. Sin imagen, di "no puedo verificarlo".

## Las fechas

Una fecha de un doc va en `YYYY-MM-DDThh:mmZ`, con la hora local de Madrid sin convertir a UTC, y con 15 minutos de margen como máximo. El nombre de una carpeta lleva solo la fecha.

## El entorno

- El venv es `.venv-ft`. Edita `requirements-ft.txt`, y corre `make lock` para fijar `requirements-ft.lock.txt`. Un paquete nuevo va en el venv, nunca global.
- Un script va en Python. El shell va solo dentro de un `Makefile` o de un bloque de comando de un README.
- La placa es `ssh jetson`, con el usuario `jfdg`. `sudo nvpmodel` y `sudo jetson_clocks` van sin contraseña. `apt install` y el flasheo piden la contraseña al autor.
- Escribe sin emojis.

## El trabajo

- «Continúa con la tesis» es la orden de seguir `thesis/ENCARGO.md`. Léelo entero antes de nada.
- Un hallazgo entra en el repo antes del fin de la sesión.
- Una fuente nueva entra en `thesis/refs.bib`.
- La prosa de la tesis sigue `thesis/guia-de-estilo.md`, que dice también cuándo la revisa el agente.

## Las skills de agente

- **El tracker de issues:** las issues de GitHub de `jfdg01/jetson`, con el CLI `gh`. Ver `docs/agents/issue-tracker.md`.
- **Las labels de triage:** cada rol usa una label con su mismo nombre: `needs-info`, `ready-for-agent`, `ready-for-human` y `wontfix`. El rol `needs-triage` usa la label `needs-info`. Ver `docs/agents/triage-labels.md`.
