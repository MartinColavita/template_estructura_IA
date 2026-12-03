---
id: 2026-12-02-postmortem-ultimas-propuestas
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: exportar GitLab, prueba de invocación real, enlaces de Obsidian y ruteo de bugs"
description: Qué pasó de verdad con M-073, M-056, M-060 y M-076, construidas en paralelo, contrastado con su premortem.
tags: [revisiones, postmortem, M-056, M-060, M-073, M-076]
mejoras: [M-056, M-060, M-073, M-076]
last_updated: 2026-12-02
author: "equipo"
---

# Postmortem — ultimas-propuestas

> Contrasta lo que pasó con el [[2026-12-02-premortem-ultimas-propuestas]]. Sin culpar personas: se buscan causas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-073 | `auditar-gitlab.py exportar`, sin valores, que alimente `gitlab-como-codigo.py` | Construida con prueba primero (14 en rojo); 127 de 127 y la ida y vuelta en verde. Sin fuga de secretos ni pedidos fuera del destino. La auditoría vio que la skill prometía un OK que la identidad Developer no alcanza (variables y ambientes protegidos: Maintainer) | aplicada 2026-12-02 · auditada (HALLAZGO: 2 medios y 2 bajos, corregidos) |
| M-056 | Probar qué skill invoca de verdad el modelo | `bin/medir-invocacion.py` (26 casos sin red). La auditoría vio que «conocimiento» daba OK siempre (el orquestador se invoca primero): ahora es «OK no discriminante» y no suma. Corrida completa final: 8 de 9 | aplicada 2026-12-02 · auditada (HALLAZGO: 1 medio y 4 bajos, corregidos) |
| M-060 | Que los enlaces del Cerebro resuelvan en Obsidian | Medido con las reglas publicadas (Obsidian nunca se abrió: SIN DATOS). Anclas rotas 30 → 0, ambiguos 14 → 0; 530 enlaces a skills quedan como convención escrita | aplicada 2026-12-02 · auditada (HALLAZGO: 3 bajos, corregidos) |
| M-076 | Que un pedido de bug entre por `desarrollo` (salió de medir M-056) | Antes: 0 de 2 corridas. Después: 3 de 3, y la corrida completa no muestra robo de pedidos a operación, seguridad, despliegue ni modernización | aplicada 2026-12-02 · auditada (HALLAZGO: 1 alto, 3 medios y 2 bajos, corregidos) |

## Qué se descartó y por qué

- **Los casos de invocación dentro de `probar-reglas.py`** (lo que decía M-056): la suite los correría en cada
  verificación y gastaría cuota. Quedó como script aparte, que se corre a mano.
- **Acortar los encabezados de las decisiones a `DEC-00N`**: `generar-documentacion.py` y `generar-informe.py` leen el
  «— título». Se enlaza al encabezado completo con alias.
- **Cambiar los 530 enlaces a skills**: tocaba 134 archivos (con `AGENTS.md`) para algo que los agentes ya resuelven.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El script de M-056 se llamaba `probar-invocacion.py`: el CI corre todo `bin/probar-*.py` y lo habría lanzado sin CLI en cada push | Ni la misión ni la auditoría conocían esa convención del CI; la vio el coordinador al integrar | Un script que gasta cuota o necesita un CLI no se llama `probar-*`; va en la misión del constructor y en la lista del auditor |
| `medir-invocacion.py` arrancaba una medición completa con `--help`, una opción desconocida o `--caso` sin valor; un constructor y un auditor gastaron cuota así | El script leía las opciones a mano, sin rechazar lo desconocido | Freno de opciones con prueba; todo script que gasta cuota rechaza lo que no conoce |
| La primera descripción de `desarrollo` decía «invocarla antes de leer el código» sin límite y podía robar pedidos de modernización y despliegue | Se corrigió el síntoma medido (bugs) sin mirar las puertas vecinas | Causa 8 del premortem: el auditor comparó con `frases.md` y `frases-control.md`; se acotó |
| La primera medición de M-076 fue de una corrida y 3 casos | El constructor cerró con el primer verde | La auditoría pidió repeticiones y la corrida completa; se hicieron (12 llamadas) |
| M-060 dejó a `generar-documentacion.py` mostrando el texto crudo de un enlace con alias | Los enlaces nuevos usan una forma que ese script no leía | La auditoría buscó quién lee wikilinks en `bin/`; corregido, con su caso |

## Qué se aprendió

- **Ninguna de las cuatro pasó su primera auditoría sin cambios**, igual que en el lote M-057.
- Medir la invocación real encontró un hueco (los bugs no entraban por `desarrollo`) que la medición de M-069 (preguntarle
  al modelo qué usaría, 106 de 106) no podía ver.
- El premortem acertó la causa 5 (OK sin datos en conocimiento) y la 8 (robo de pedidos); no previó la del nombre
  `probar-*` ni la de las opciones que gastan cuota.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Arquitectura dio SIN DATOS en la corrida completa final (el modelo exploró después del orquestador), después de dos OK | M-056 | Una sola corrida: hay que ver si se repite antes de tocar su descripción |
| Probar en un Obsidian real | M-060 | Obsidian nunca se abrió en esta máquina |
| `[[pendientes#P-nnn]]` no resuelve en Obsidian (las preguntas son filas, no encabezados); con dos módulos, `[[decisiones#…]]` vuelve a ser ambiguo | M-060 | Hoy no hay enlaces rotos por esto; se verá con el primer proyecto de varios módulos |
| `desarrollo/SKILL.md` en 12.261 caracteres, sobre el aviso de 12.000 | M-076 | Debajo del tope de 12.500 |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-073: `auditar-gitlab.py exportar` y la skill | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y 2 bajos | Corregidos |
| M-056: `medir-invocacion.py` y sus casos | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y 4 bajos | Corregidos y vueltos a medir |
| M-060: enlaces y convención | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 3 bajos | Corregidos |
| M-076: descripción de `desarrollo` y el freno de opciones | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 alto, 3 medios y 2 bajos | Corregidos y vueltos a medir |
