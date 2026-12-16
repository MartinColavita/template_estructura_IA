---
id: log
tipo: log
estado: F-Verified
modulo: general
title: Historial del bundle OKF
tags: [historial]
last_updated: 2026-10-22
author: "equipo"
---

# Historial

> Una entrada por cambio, la más nueva **abajo** (el script de consolidación semanal agrega al
> final). Cada entrada: fecha y título, qué cambió y por qué, qué archivos, y "Validado por:".

## 2026-10-22 (Creación del Cerebro a partir del TEMPLATE ESTRUCTURA IA)
- Se instancia la estructura del Cerebro Digital, la configuración de IA (agentes, skills,
  orquestador de desarrollo, integraciones) y el toolkit de Azure DevOps a partir del template.
- Quedan por completar, en este orden: `contexto.md`, `tablero/conocimiento/contexto-proyecto.md`
  (tablero autorizado, slices, etiquetas), `modulo-ejemplo/arquitectura/decisiones.md` (DEC-003, el stack)
  y `modulo-ejemplo/arquitectura/esqueleto-proyectos.md`.
- Validado por: <quien instanció el template>

## 2026-12-14 (DEC-011 sin pendientes: tres decisiones del dueño sobre las pruebas de punta a punta)
- `DEC-011` (`modulo-ejemplo/arquitectura/decisiones.md`) deja de tener filas en ⚠: (1) **adjuntar la evidencia en una tarjeta congelada: no, sólo
  comentario** (se respeta el GATE de TARJETA CONGELADA); (2) **una Tarea de prueba de punta a punta por Historia, nunca dos**, vinculada a la
  Historia (no a la Feature), que no cubre varias Historias; (3) **si no hay ambiente desplegado autorizado, se prueba en local y lo decide el
  dev en el momento**: lo respalda la guardia (`bin/guardia-punta-a-punta.py`, con el inventario autorizado de `bin/activo-autorizado.py`): una red que frena las formas conocidas, no una cerradura.
- Se alinean con eso: `tablero/plantillas/tarea-punta-a-punta.md`, `tablero/checklists/checklist-tarea-punta-a-punta.md`, `cerebro-digital/qa/index.md`, las
  skills `pruebas-punta-a-punta`, `redactar-prueba-punta-a-punta` y `probar-punta-a-punta`, y el `MANUAL.html` del molde. M-108.
- Validado por: el dueño (decisión del 2026-12-14, en la conversación con la IA; firma de quien coordina).

## 2026-12-14 (DEC-011: navegador por defecto de la suite de punta a punta)
- `DEC-011` (`modulo-ejemplo/arquitectura/decisiones.md`) suma la fila **«Navegador por defecto de la suite»**: queda `chromium` (el de Playwright); Edge y Chrome por
  `E2E_CANAL=msedge` o `E2E_CANAL=chrome`. Decisión del dueño del 2026-12-14; el origen de la suite usaba `msedge`. M-108.
- Validado por: el dueño (decisión del 2026-12-14, relayada por quien coordina; firma de la IA que la escribió).
