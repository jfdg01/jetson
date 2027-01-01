# CLAUDE.md

Repo de una tesis de máster sobre LLM locales en una Jetson Orin Nano 8 GB. El entregable es una aplicación que corre entera en la placa, de extremo a extremo: una prueba de concepto, sin dron. La tesis presenta la aplicación, y su trabajo vive en el mapa `Mapa: escribir y entregar la tesis` (#10).

## Qué entra en la tesis

- La aplicación es el centro de la tesis. Un experimento entra para justificar una decisión de la aplicación, también con un resultado negativo.
- Una medida que depende de la RTX 3090 se queda en `experiments/`. Una decisión de la aplicación que se apoya en ella se mide otra vez en la placa, sin dar por bueno el resultado de la 3090.
- La tesis es un proyecto de ingeniería, con sus requisitos y sus historias de usuario.
- Un resultado entra cuando representa al dron en vuelo: medido en la Jetson, con el vídeo a ritmo real, y con el VLM y el *tracker* cargados a la vez. Una medida sin esas condiciones entra solo como comparativa, y el texto lo dice. Lo demás se queda en `experiments/`.
- Los resultados van en el orden que le sirve al lector, y no en el orden en que se hicieron.
- Una corrección del autor sobre lo que quiere en la tesis entra en esta sección en el mismo turno.

## Los números de la tesis

- Comprueba un veredicto en `thesis/claims.json` y `thesis/stats-report.md` antes de citarlo, con sus caveats. Varios veredictos de la Parte V son etiquetas del run, sin inferencia a su n.
- Saca cada número del README de su campaña, `experiments/<campaign>/README.md`. Un resumen de otro doc puede estar viejo.
- Cada número lleva su máquina, su modo de potencia, sus flags y su contexto.
- Marca una estimación como estimación. Un resultado negativo entra con las mismas condiciones que uno positivo.
- Los ID de los experimentos se citan tal cual, sin renumerar.
- Un negativo de un diseño que nunca podía llegar a alpha no es un hallazgo. `thesis/stats-report.md` marca si cada afirmación era alcanzable, y un negativo inalcanzable lleva ese caveat.
- Comprueba el párrafo, y no solo el número. Dos cifras ciertas juntas pueden decir algo falso, como 0,14 ms/frame de ByteTrack al lado de unos 160 ms/frame del carry de SAM2.
- Imprime el esquema de un JSON antes de leer un campo. Un nombre de campo adivinado da un número preciso y falso.
- Cita un texto por una frase entre comillas, y no por su número de línea.

## El entorno

- El venv es `.venv-ft`, con `requirements-ft.txt` y `make lock`.
- La placa es `ssh jetson`. `sudo nvpmodel` y `sudo jetson_clocks` van sin contraseña, y el resto de `sudo` lo corre el autor.

## El trabajo

- Las herramientas con las que se hace y se juzga la aplicación importan tanto como la aplicación. El cuello de botella es el autor: cada comparación le llega en una forma que juzga de un vistazo, como dos vídeos sincronizados de la misma secuencia, y se rehace con un solo comando.
- Un hallazgo entra en el repo antes del fin de la sesión.
- Una fuente nueva entra en `thesis/refs.bib`.
- La prosa de la tesis sigue `thesis/guia-de-estilo.md`.

## Las issues

- El trabajo sale de las issues de GitHub, con las skills `issues` y `next-issue`. Una issue con `needs-info` pasa por su grilling, y una con `ready-for-agent` espera el `/implement` del autor.
- Una skill que pide la etiqueta `needs-triage` usa `needs-info`.
- El mapa #10 y sus tickets siguen `docs/agents/issue-tracker.md`.
