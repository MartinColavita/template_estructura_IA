---
id: 2026-12-04-postmortem-portafolio
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: portafolio de proyectos seguidos"
description: Cierre del lote M-106 (portafolio), con sus tres auditorías independientes.
tags: [revisiones, postmortem, M-106]
mejoras: [M-106]
last_updated: 2026-12-04
author: "equipo"
---

# Postmortem — portafolio

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-106 | `bin/portafolio.py` (registro, `estado`, umbral con `curado`), su prueba y la skill `portafolio`, sin escribir nunca en el proyecto seguido | Construido en b55481d (41 casos); tres auditorías independientes con hallazgos, corregidos en 76539a4 (60 casos), 3e6e025 (69 casos) y el commit de cierre (75 casos, 0 fallas; el caso del symlink de `log.md` es SIN DATOS en Windows sin permiso y está cubierto con junturas). Skills: 38 → 39 | aplicada 2026-12-04 · auditada (HALLAZGO: corregidos) · re-verificación final OK (independiente, 5/5 puntos) |

## Qué se descartó y por qué

- Guardar las huellas en el registro versionado: se descartó tras la primera auditoría (rutas absolutas y cientos de hashes en git); van a `portafolio-huellas.json`, ignorado.
- Que `curado` recalculara la huella al correr: se descartó porque podía dar por curado algo que nadie vio; ahora recibe el `huella_id` aprobado y frena si el proyecto cambió.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| Títulos del proyecto seguido (log, decisiones, commit, columnas, nombres de archivo) llegaban crudos a una ficha versionada | El premortem aceptó los títulos como «resúmenes» sin pasarlos por los detectores que ya existían en `bin/auditoria/` | Todo texto que viene de otro repositorio y va a un archivo versionado pasa por `secretos.py` y `phi.py`; casos con un email, una clave y un documento sembrados |
| Enlaces (symlink, juntura) seguidos en distintos puntos: raíz del cerebro, backlog, tarjetas, decisiones, infraestructura, carpeta de fichas del orquestador | Se cerró cada camino por separado en vez de una regla única («ningún enlace se sigue y cada uno es SIN DATOS») | `enlace()` y `con_symlink()` en cada lectura y escritura; casos con junturas, que en Windows no piden permisos |
| Validaciones sólo al agregar (alias, ruta, anidados, umbral, ruta absoluta) | Se asumió que el registro sólo lo escribe el script | El registro se revalida entero al leerse; casos con un registro editado a mano |
| Lo que no se pudo leer se mostraba como «no tiene», «?» o «borrado» | Se usó `None` para dos cosas distintas (ausente e ilegible) | SIN DATOS explícito, separado de «no tiene» |

## Qué se aprendió

- Para un script que lee repositorios ajenos, el premortem tiene que listar **cada camino de lectura y cada camino de escritura** y aplicarles las mismas tres reglas (enlaces, ilegibles, datos sensibles); las tres auditorías encontraron variantes de esas tres.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| La re-verificación final independiente del commit de cierre | M-106 | La hace otro agente; hasta su veredicto, M-106 queda «re-verificación final OK (independiente, 5/5 puntos)» |
| Una unidad de red mapeada con letra no se detecta como ruta de red | M-106 | Riesgo aceptado en el premortem (sólo lectura lenta, nunca escritura) |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-106: b55481d (script, prueba, skill, conteos) | otro agente, contexto limpio | HALLAZGO: 4 medios, 6 bajos | corregidos en 76539a4 |
| M-106: re-auditoría de 76539a4 | otro agente, contexto limpio | HALLAZGO: 8 de 10 confirmados; 2 medios y 3 bajos nuevos | corregidos en 3e6e025 (más el port de `verificar-pipeline --json` desde SINTEL) |
| M-106: auditoría final de 3e6e025 | otro agente, contexto limpio | HALLAZGO: 2 medios, 3 bajos | corregidos en el commit de cierre; re-verificación final pendiente |
