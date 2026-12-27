---
title: Índice de la tesis (borrador)
locale: es
cover: false
toc: false
numbering: false
figure_index: false
table_index: false
code_index: false
acronym_index: false
---

El índice sigue los apartados que los criterios de la EPSJ piden a un trabajo experimental: Introducción, Antecedentes, Objetivos, Material y Métodos, Resultados y Discusión, Conclusiones, Anexos y Bibliografía. Las páginas preliminares salen de la carátula obligatoria, de la documentación para CREA y de `declaracion-ia.md`.

El índice entero es provisional. Una sección puede cambiar, salir o entrar en cualquier momento, con una decisión del autor o del tutor. Los cambios serán menos frecuentes a medida que la tesis madure.

Cada sección lleva su fuente en el repo y uno de estos estados. Una fuente que empieza por una fecha es una carpeta de `experiments/`, y las demás rutas parten de `thesis/` o de la raíz del repo.

- **vacía**: la sección no tiene texto.
- **semilla**: un texto del repo sirve de base a la sección, y todavía no está escrito para la tesis.
- **borrador del agente**: el agente escribió el texto y pasó sus dos revisiones, y el autor no lo ha leído. Lo pone `ENCARGO.md`.
- **preliminar**: el texto de la sección está escrito y editado por el autor, y espera la confirmación del tutor.
- **aprobada**: el tutor confirmó el texto. Es el estado final.

## Páginas preliminares

- Carátula de máster de la EPSJ. **vacía**
- Primera página: los datos de la carátula, la firma del autor y el visto bueno del tutor. **vacía**
- Resumen y *summary*, de 150 palabras como máximo cada uno. **borrador del agente**
- Declaración de uso de herramientas de IA. Fuente: `declaracion-ia.md`. **preliminar**
- Índice general, índice de figuras, índice de tablas e índice de bloques de código. Se generan.

## 1. Introducción

- 1.1 La motivación: un dron que sigue un objetivo descrito en lenguaje natural, con todo el cómputo a bordo. Fuente: `README.md`, `SCOPE-2026-07-27-supervisor-steer.md`. **borrador del agente**
- 1.2 El problema: un VLM en una placa *edge* tarda segundos, y el objetivo se mueve mientras tanto. Fuente: `experiments/HANDOFF-acquire-arc.md` y las secciones 5.4 y 5.5. **borrador del agente**
- 1.3 Las contribuciones. Fuente: el capítulo 5 y `decisiones-y-puntos-flojos.md`. **borrador del agente**
- 1.4 La estructura del documento. Se escribe al final. **borrador del agente**

## 2. Antecedentes

- 2.1 Los LLM y los VLM locales, y la cuantización. Fuente: `refs.bib`, `notas/deep-research/`. **borrador del agente**
- 2.2 El *grounding* visual de una expresión, y los conjuntos de datos aéreos: RefDrone y UAV123. Fuente: `refs.bib`, `notas/dataset-survey-refdrone.md`, `notas/deep-research/`. **borrador del agente**
- 2.3 El seguimiento de objetos: ByteTrack y SAM2. Fuente: `refs.bib`, `notas/deep-research/`, `2026-07-28-tracker-capacity-sweep` (solo su revisión de literatura). **borrador del agente**
- 2.4 La simulación de vuelo: ArduCopter SITL, MAVLink, Gazebo y CARLA. Fuente: `refs.bib`, `experiments/PART6-PROPOSAL-closed-loop-flight.md`. **borrador del agente**

## 3. Objetivos

- 3.1 El objetivo general. Fuente: `README.md`, `SCOPE-2026-07-27-supervisor-steer.md`. **borrador del agente**
- 3.2 Los objetivos específicos, uno por pregunta de investigación. Fuente: `docs/questions/`. **borrador del agente**

## 4. Material y métodos

- 4.1 La arquitectura y los casos de uso: el VLM que adquiere, el *tracker* que mantiene, el PID y MAVLink, y el operador que nombra un objetivo. Fuente: el diagrama de `README.md`, `runners/run_phase_c.py`, `runners/run_p62_flight.py`, `grounding/contract.py`, y la premisa de `experiments/PART5-PROPOSAL-anticipatory-grounding.md`. **borrador del agente**
- 4.2 La plataforma: la Jetson, JetPack, el modo de 15 W y `jetson_clocks`. Semilla: `notas/parte1-01-puesta-en-marcha.md`, sección «Configuración de la Jetson». Fuente: `2026-07-21-machine-disclosure`, que dice qué máquina produjo cada número. **borrador del agente**
- 4.3 La pila de *software*: llama.cpp, los modelos y sus cuantizaciones, SAM2. Fuente: `2026-06-13-llamacpp-upper-bound`, `2026-06-17-phase0-backend-fidelity`, `2026-07-02-carry-trt-export`, `requirements-ft.lock.txt`. **borrador del agente**
- 4.4 Los datos: RefDrone, UAV123 y las escenas de CARLA. Fuente: `2026-06-17-phase1-dataset-audit`, `2026-07-03-real-video-replay`, `2026-07-20-p61-carla-renderer`, `2026-07-21-carla-gt-bank`, `notas/dataset-survey-refdrone.md`. **borrador del agente**
- 4.5 Las métricas: IoU@0,25, la latencia de la adquisición y la entrega. Fuente: `grounding/eval/`, `2026-07-23-p62-delivery`, y la auditoría de la métrica vacua (R-10, R-21) de `docs/results/part6-flight.md`. **borrador del agente**
- 4.6 El banco de vuelo en lazo cerrado: `runners/run_phase_c.py`. Fuente: `2026-06-14-stage1-baseline`, `2026-07-20-p60-flight-rig`, `runners/run_p62_flight.py`. **borrador del agente**
- 4.7 El método estadístico: la unidad de independencia, las familias de Holm y el registro de *claims*. Semilla: `01-metodo-estadistico.md`. **borrador del agente**
- 4.8 Los criterios previos de los experimentos. Fuente: `docs/questions/` y el README de `2026-07-23-p62-delivery`, como ejemplo. **borrador del agente**

## 5. Resultados y discusión

Una sección por Parte, en orden cronológico. Cada sección abre con su pregunta, su método propio y su veredicto, y cada número sale de `claims.json` y de `stats-report.md`. Las tres carpetas `docs/questions/`, `docs/results/` y `docs/decisions/` tienen un archivo por Parte. Las afirmaciones de una Parte salen de `jq '.claims[] | select(.part=="IV")' thesis/claims.json`.

La Parte III, la IV, la V y la VI se escriben por bloques, y cada bloque es una subsección con su propio estado.

- 5.1 La exploración de la placa y el primer ajuste fino (Parte I). Semilla: `notas/parte1-01-puesta-en-marcha.md`, sección «Primera toma de contacto». Fuente: `2026-06-13-llamacpp-upper-bound`, `2026-06-13-model-capability-sweep`, `2026-06-14-gemma-family-sweep`, `2026-06-14-vlm-feasibility`, `2026-06-14-stage1-baseline`, `2026-06-15-toy-demo`, `2026-06-15-stage2-finetune`, `2026-06-16-stage3-refcoco-finetune`, `2026-06-17-stage4-refdrone-curriculum`. **borrador del agente**
- 5.2 El *grounding* de un solo *frame* (Parte II). Fuente: `2026-06-17-phase0-backend-fidelity`, `2026-06-17-phase1-dataset-audit`, `2026-06-17-phase2-resolution`, `2026-06-17-phase3-train`, `2026-06-18-phase4-export-deploy`. **borrador del agente**
- 5.3 La permanencia del objeto (Parte III).
  - El contrato temporal, la cadencia y la permanencia. `P3-T2` y `P3-T3` no tienen datos, y no se defienden. Fuente: `2026-06-18-part3-charter`, `2026-06-18-t0-cadence`, `2026-06-18-t1-temporal-contract`, `2026-06-24-t2-permanence`, `2026-06-24-t3-closed-loop`, `2026-06-24-t4-deployment`, `2026-06-25-system-demo`, `2026-06-25-terse-output-retrain`, `2026-06-26-appearance-snr`. **borrador del agente**
  - La resolución, el recorte y la comparación con un detector. Fuente: `2026-06-25-roi-crop-anchor`, `2026-06-26-roi-demo-tab`, `2026-06-27-roi-shrink-spiral`, `2026-06-30-roi-sr-upscale`, `2026-06-30-whole-frame-resolution`, `2026-07-21-detector-baseline`, `2026-07-21-roi-ondevice`. **borrador del agente**
- 5.4 El flujo completo y el arco de la latencia de la adquisición (Parte IV).
  - El modelo elegido y el *carry* de SAM2 en la placa. `claims.json` pone `P3-carry-OP768-accuracy` y `P3-E1-*` en la Parte III, y sus campañas son de este bloque. Fuente: `2026-06-30-vlm-backbone-bakeoff`, `2026-07-01-temporal-acquire-carry`, `2026-07-02-carry-trt-export`, `2026-07-22-sam2-coresidency`. **borrador del agente**
  - El seguimiento y su límite de velocidad. Fuente: `2026-07-02-follow-speed-ceiling`, `2026-07-02-follow-hardening`, `2026-07-02-pursuit-chase`, `2026-07-03-fast-follow-ceiling`. **borrador del agente**
  - La identidad y la readquisición. Fuente: `2026-07-02-twin-distractor`, `2026-07-03-reground-gate`, `2026-07-03-reground-selfcorrect`, `2026-07-03-retarget-switch`, `2026-07-03-identity-gate`, `2026-07-03-mask-identity`, `2026-07-03-mask-hardening`, `2026-07-03-relock-rate`, `2026-07-03-reground-chase`. **borrador del agente**
  - La latencia de la adquisición. Fuente: `2026-07-03-first-acquire`, `2026-07-03-chase-acquire`, `2026-07-03-late-command`, `2026-07-03-real-video-replay`, `2026-07-04-motion-comp-acquire`, `2026-07-04-prompt-scoped-acquire`, `2026-07-04-coarse-to-fine-acquire`, `2026-07-04-cv-proposal-acquire`, `2026-07-04-tolerant-cells`, `2026-07-23-e18-n25-replication`, `experiments/HANDOFF-acquire-arc.md`. **borrador del agente**
- 5.5 El *grounding* anticipatorio y el arranque en caliente (Parte V).
  - El arranque en caliente. Fuente: `2026-07-04-warm-start-acquire`, `2026-07-04-warm-start-generalization`, `experiments/PART5-PROPOSAL-anticipatory-grounding.md`. **borrador del agente**
  - El banco de escenas simuladas. Fuente: `2026-07-17-sim-scenegen`, `2026-07-17-scenegen-transport`, `2026-07-17-kerbsafe-scenebank`, `2026-07-17-bankv2-crossing`, `2026-07-17-bankv21-recal`. **borrador del agente**
  - La selección entre candidatos, como propuesta medida. Fuente: `2026-07-14-multi-candidate-select`, `2026-07-14-crop-select`, `2026-07-14-select-generalization`, `2026-07-17-simbank-select`, `2026-07-19-v2disc-select`, `2026-07-19-realvid-dd-select`, `2026-07-19-autodisc-select`, `2026-07-20-bankv3-select`, `2026-07-20-n25-select`, `2026-07-20-late-entry-rescue`. **borrador del agente**
  - Mantener el objetivo. Fuente: `2026-07-19-carry-horizon`, `2026-07-20-carry-capacity`, `2026-07-23-p521-roi-carry`, `2026-07-23-r36-maintain-vs-select`, `2026-07-23-reg-grounding-isolation`. **borrador del agente**
- 5.6 El vuelo en lazo cerrado (Parte VI).
  - El banco de vuelo y el *renderer*. Fuente: `2026-07-20-p60-flight-rig`, `2026-07-20-p61-carla-renderer`, `2026-07-21-carla-gt-bank`, `experiments/PART6-PROPOSAL-closed-loop-flight.md`, `experiments/PART6-SLATE-carla-gt.md`. **borrador del agente**
  - La entrega en caliente y en frío. Fuente: `2026-07-23-p62-delivery`, `2026-07-23-p62-coupling`, `2026-07-24-p62-showcase`, `2026-07-25-handoff-latency`, `experiments/PART6-PROGRAM-warm-start-significance.md`. **borrador del agente**
  - El coste de mantener y la resolución. Fuente: `2026-07-24-resolution-decoupled-carry`, `2026-07-24-point-crop-select`, `2026-07-25-maintain-cost`, `2026-07-26-crop-mode`, `2026-07-26-carry-memory-horizon`, `2026-07-26-encoder-runtime-capacity`, `experiments/SYSTEM-AXES-la-palanca-mas-ortogonal.md`. **borrador del agente**
- 5.7 La discusión de conjunto: mantener y entregar, no seleccionar. Fuente: las secciones 5.1 a 5.6, `2026-07-23-r36-maintain-vs-select`, `2026-07-23-p62-delivery`. **borrador del agente**
- 5.8 Las amenazas a la validez. Fuente: los `caveats` de `claims.json`, `stats-report.md`, `rerun-backlog.md`, `2026-07-21-machine-disclosure`. **borrador del agente**

## 6. Conclusiones

- 6.1 La respuesta a cada objetivo específico. Fuente: las secciones 3.2 y 5.7. **borrador del agente**
- 6.2 Las limitaciones. Fuente: la sección 5.8, y `speed_envelope.py`, que es una estimación. **borrador del agente**
- 6.3 El trabajo futuro: la selección como propuesta medida y la prueba en un dron real. Fuente: `SCOPE-2026-07-27-supervisor-steer.md`, `speed_envelope.py`, `rerun-backlog.md`. **borrador del agente**

## Anexos

- A. La reproducibilidad: los comandos, las versiones y el entorno. Fuente: `Makefile`, `requirements-ft.lock.txt`, `CLAUDE.md`. **borrador del agente**
- B. El registro estadístico completo. Fuente: `claims.json` y `stats-report.md`. **borrador del agente**

## Bibliografía

Fuente: `refs.bib`.
