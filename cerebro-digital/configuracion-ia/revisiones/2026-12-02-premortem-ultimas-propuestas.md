---
id: 2026-12-02-premortem-ultimas-propuestas
tipo: revision
estado: F-Draft
modulo: general
title: "Premortem: exportar GitLab, prueba de invocación real y enlaces de Obsidian"
description: Escrito antes de construir en paralelo M-073, M-056 y M-060, las últimas propuestas abiertas, aprobadas por el dueño el 2026-12-02.
tags: [revisiones, premortem, M-056, M-060, M-073, M-076]
mejoras: [M-056, M-060, M-073, M-076]
last_updated: 2026-12-02
author: "equipo"
---

# Premortem — ultimas-propuestas

## Qué se va a hacer

- **Lote:** M-056, M-060, M-073 y M-076 (sumada el 2026-12-02: salió de la medición de M-056).
- **Objetivo, en una frase:** que la configuración de GitLab se exporte sin valores para medirla como código, que se
  pruebe qué skill invoca de verdad el modelo ante un pedido por función, y que los enlaces del Cerebro resuelvan en
  Obsidian.
- **Cómo se va a construir:** tres constructores en paralelo (esfuerzo bajo), en `develop` sin worktree, con archivos
  separados; nadie toca `bin/README.md`, `mejoras.md` ni los espejos de skills: cada uno deja su integración en
  `borrador/integracion-<mejora>.md` y la aplica el coordinador. Cada resultado lo audita otro agente con contexto
  limpio (esfuerzo medio). Aprobado por el dueño («seguí con M-073 y con las que queden pendientes», 2026-12-02).

## Imaginemos que fracasó: por qué

| # | Causa del fracaso | Probabilidad (alta · media · baja) | Impacto (alto · medio · bajo) | Señal temprana que la delata |
|---|---|---|---|---|
| 1 | `auditar-gitlab.py exportar` guarda el **valor de una variable** o un token en disco | Baja | Alto | Una clave fuera de la lista blanca en el JSON guardado |
| 2 | El exporte **sale del destino autorizado** o escribe en GitLab | Baja | Alto | Un pedido que no es GET, o un proyecto que no está en la ficha |
| 3 | El exporte produce un formato que `gitlab-como-codigo.py --desde` no lee (OK sin datos) | Media | Medio | La prueba de ida y vuelta no existe |
| 4 | La prueba de invocación real **gasta cuota** sin límite o se contamina leyendo el corpus | Media | Medio | Más de una decena de corridas, o el modelo leyendo la carpeta de la prueba |
| 5 | La prueba de invocación da **OK sin datos** cuando el evento de la herramienta Skill no aparece (formato no documentado) | Alta | Alto | Cero eventos de Skill en la salida y veredicto OK |
| 6 | Los enlaces de Obsidian se «arreglan» **sin probar** en Obsidian, o se cambian muchos archivos por algo que ya resolvía | Media | Medio | Un cambio masivo sin la salida del comando de Obsidian |
| 7 | Tres agentes en el mismo árbol se **pisan** un archivo | Baja | Medio | `git diff` con cambios que nadie reporta |
| 8 | M-076: reforzar la descripción de `desarrollo` **le roba pedidos** a otra puerta (seguridad, despliegue) o pasa el tope de la descripción | Media | Medio | El control de la Puerta (`--probar-modelo`) baja en otra sección |

## Qué se cambia en el diseño por cada causa

| # | Cambio en el diseño (antes de construir) | Si no se cambia nada, por qué se acepta el riesgo |
|---|---|---|
| 1 | Lista blanca por clave, nunca lista negra; prueba con un `value` y un token falsos que no deben aparecer en disco | — |
| 2 | Sólo GET y sólo los destinos que ya valida `auditar-gitlab.py`; prueba sin red, con respuestas grabadas | — |
| 3 | Prueba de ida y vuelta: lo que exporta, lo lee `gitlab-como-codigo.py` | — |
| 4 | Una corrida por puerta (unas diez), con el corpus denegado como en `puerta-skills.py --probar-modelo`; se corre una vez y se registra | — |
| 5 | Sin evento de Skill en la salida, el veredicto es SIN DATOS, nunca OK | — |
| 6 | Primero se mide con Obsidian (o se declara SIN DATOS); se cambia sólo lo que no resuelve | — |
| 7 | Archivos repartidos por misión; el coordinador mira `git diff --stat` antes de integrar | — |
| 8 | Se vuelve a medir `desarrollo` con `medir-invocacion.py` y además la sección vecina más expuesta; frase de bug concreta, no genérica | — |

## Cómo se va a medir

- **Qué número dice que salió bien:** M-073 con su prueba en rojo y después en verde, incluida la ida y vuelta;
  M-056 con un porcentaje de pedidos que llegan a su puerta, medido sobre invocaciones reales; M-060 con la cantidad
  de enlaces que no resuelven antes y después.
- **Con qué se mide:** las pruebas de `bin/`, la salida de `claude -p` y la del comando de Obsidian.
- **Qué número dice que hay que frenar:** un valor de variable en disco; un veredicto OK sin eventos.
- **Auditoría independiente:** un auditor por mejora, que recibe el qué y el porqué, nunca la conclusión.
