---
title: Seguimiento de un objetivo descrito en lenguaje natural con un modelo de visión y lenguaje a bordo de una Jetson Orin Nano
locale: es
bibliography: ../refs.bib
page_break: true
caption_position: top
text_size: 12
h6_size: 14
page_size: a4
margins: 2.5cm
---

<style>main p, main li { text-align: justify; hyphens: auto; } main .ref-entry { text-align: left; hyphens: manual; } main h6#summary + p { hyphens: manual; }</style>

###### Resumen

Un modelo de visión y lenguaje permite indicar a un dron qué objetivo seguir con una frase. En una placa pequeña, su respuesta tarda, y el objetivo se mueve. Esta tesis mide ese efecto con una Jetson Orin Nano de 8 GB y propone reducirlo. Qwen2-VL-2B, ajustado con imágenes de dron, acierta el 62,6 % de 439 expresiones de un solo objeto en la placa, y tarda entre 4 y 5 s. En 25 secuencias, su caja solo es válida al llegar en 4. La propuesta localiza antes de la orden el objetivo, conocido de antemano, y un modelo de seguimiento, SAM2, mantiene su caja. Supera 21 de 25 secuencias, frente a 5 al localizarlo después. En simulación, con la caja inicial verdadera, supera 23 de 25 vuelos, frente a 2. Las piezas se midieron por separado, algunas en una RTX 3090. El sistema completo no se probó en la placa.

###### Summary

A vision-language model lets an operator tell a drone which target to follow with a sentence. On a small board its answer is slow, and the target moves. This thesis measures that effect on an 8 GB Jetson Orin Nano and proposes a way to reduce it. Qwen2-VL-2B, fine-tuned on drone images, locates 62.6% of 439 single-object expressions on the board, in 4 to 5 s. In 25 sequences, its box is still valid on arrival in only 4. The proposal locates the target, known in advance, before the command, and a tracking model, SAM2, maintains its box. It passes 21 of 25 sequences, against 5 when the target is located afterwards. In simulated flight, starting from the true box, it passes 23 of 25 flights, against 2. The components were measured separately, some of them on an RTX 3090. The complete system has not been tested on the board.

###### Declaración de uso de herramientas de IA

Se ha utilizado Claude Code como agente principal durante el desarrollo del código, el análisis estadístico y la memoria. El autor ha revisado y editado todo el texto.
