---
id: 2026-12-01-postmortem-lote-m057
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: lote M-057 (fase 2 de cada función) y núcleo de revisiones"
description: Qué pasó de verdad en el lote que construyó diez scripts de medición con seis agentes en paralelo y dejó la auditoría, el premortem y el postmortem como núcleo; contrastado con su premortem.
tags: [revisiones, postmortem, M-057, M-075]
mejoras: [M-057, M-075]
last_updated: 2026-12-01
author: "equipo"
---

# Postmortem — lote-m057

> Contrasta lo que pasó con el [[2026-12-01-premortem-lote-m057]]. Sin culpar personas: se buscan causas. M-058 y
> M-059, aplicadas el mismo día sin premortem, tienen su propio postmortem: [[2026-12-01-postmortem-ci-e-infra]].

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-057 | Diez scripts de medición (arquitectura, DORA, operación, seguridad, GitLab, cluster y nube), de a uno, cada uno con su prueba y auditado | Los diez en `develop` (8638d07, 7a2cdd9, bca5cab). Seis agentes en paralelo, cada uno en su worktree. **Ninguno pasó su auditoría sin cambios**: todos volvieron al constructor al menos una vez. Unos 1.000 casos de prueba entre todos; los mutantes que se corrieron murieron todos después de las correcciones | aplicada 2026-12-01 · auditada (HALLAZGO, corregidos) |
| M-075 | Que «auditar cada cosa, y un premortem y un postmortem por lote» quede como núcleo | Regla 8.1 en `AGENTS.md`, método en `mejorar-ecosistema`, moldes en esta carpeta y `bin/verificar-revisiones.py` (56 casos, 41 mutantes muertos). Su auditoría encontró 1 alto y 9 medios; corregidos | aplicada 2026-12-01 · auditada (HALLAZGO, corregidos) |

## Qué se descartó y por qué

- **Dar por hechos los scripts con sus propias pruebas en verde.** Todas las pruebas del constructor pasaban, y aun
  así cada auditoría encontró algo real. La prueba del que construye confirma lo que pensó; la auditoría busca lo
  que no pensó.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| Cinco scripts daban **OK sin datos** (archivo vacío o que no cubre la ventana en DORA; todo «no aplica» en OpenSCAP; una sola fila en la matriz ASVS; buckets sin listar; alertas «cubiertas» por el nombre; una captura con fecha ilegible) | Era la causa 1 del premortem: un caso vacío o parcial no estaba entre los casos del constructor | Buscar «OK sin datos» es la primera tarea del auditor (`references/auditoria-y-revisiones.md`) |
| `gitlab-tablero.py` dejaba saltear el **GATE de TABLERO** y copiaba **datos de personas** al backlog versionado | La causa 5 del premortem: una bandera (`--escribir`, `--mapeo`) que el script aceptaba sin atarla a la barrera | Barreras y datos de personas, viñetas fijas del método de auditoría; propuesta M-071 para la barrera en `AGENTS.md` |
| `cobertura-seguridad.py` podía abrir una **ruta de red** en Windows al validar una evidencia | Una normalización de ruta hecha antes del control | Rechazar rutas de red y absolutas antes de tocar el disco |
| Tres de seis worktrees salieron de **`main`** en vez de `develop`; dos agentes trabajaron un rato sobre la versión inicial | El premortem previó ramas atrasadas (causa 4), no ramas de la base equivocada | Verificar la base de cada worktree apenas se crea, antes de que el agente avance |
| Un commit se **cortó a los 30 minutos** mientras seis agentes cargaban la máquina | El hook corre la suite completa y el límite de una tarea en segundo plano era de 30 minutos | Commits con límite largo y, con muchos agentes, integrar en un solo commit por tanda |
| Un agente **informó en inglés** | La regla 7 no se repitió en esa misión | Toda misión lleva «respondé en español (Argentina)» |
| Formatos que la plataforma no exporta así (DORA en GitHub, GitLab y Azure; `parent_iid` en REST; `apt` sin fecha de emisión) | La causa 2 del premortem: el constructor escribió el formato de memoria, sin red | El auditor verifica el comando que produce cada formato; lo que no se pudo probar queda con `⚠` |

## Qué se aprendió

- **Ninguno de siete trabajos pasó la primera auditoría.** Es la evidencia de por qué la auditoría independiente es
  núcleo y no un paso opcional.
- El premortem acertó en lo grave: la causa 1 («OK sin datos») apareció en cinco de los siete trabajos, y la 5 (una
  barrera salteable), en uno.
- El trabajo en paralelo rinde si nadie toca archivos compartidos: cada constructor dejó sus cambios para la
  integración en un archivo aparte, y se integraron sin conflictos.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Sumar GitLab Issues al GATE de TABLERO de `AGENTS.md` | M-071 | Es una barrera: la decide el dueño |
| Dependabot y Renovate en el propio template | M-072 | Propuesta nueva |
| Exportar la configuración desde `auditar-gitlab.py` | M-073 | Propuesta nueva |
| Que el tablero local rechace saltos de línea | M-074 | Propuesta nueva |
| Probar contra cada plataforma las recetas de exporte (DORA, GitLab, AWS) | M-057 | Se escribieron sin red: llevan `⚠` |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-057: `vista-arquitectura.py` | Otro agente, contexto limpio | HALLAZGO: 4 medios (un OK falso por una barra escapada en el lector de tablas compartido) | Corregidos |
| M-057: `metricas-dora.py` | Otro agente, contexto limpio | HALLAZGO: 2 altos (OK sin datos) | Corregidos y verificados |
| M-057: `cobertura-seguridad.py` y `leer-openscap.py` | Otro agente, contexto limpio | HALLAZGO: 2 altos y un acceso a la red en Windows | Corregidos y verificados |
| M-057: `auditar-cluster.py` y `auditar-cuenta-nube.py` | Otro agente, contexto limpio | HALLAZGO: 4 altos (OK sin datos y falsos negativos de cluster-admin) | Corregidos |
| M-057: `gitlab-tablero.py` y `gitlab-como-codigo.py` | Otro agente, contexto limpio | HALLAZGO: 2 altos (GATE de TABLERO salteable, datos de personas al backlog) | Corregidos y verificados |
| M-057: `parches-pendientes.py`, `frescura-respaldos.py` y `reglas-alerta.py` | Otro agente, contexto limpio | HALLAZGO: 2 altos (alertas cubiertas por el nombre, captura con fecha ilegible) | Corregidos |
| M-075: el núcleo de revisiones | Otro agente, contexto limpio | HALLAZGO: 1 alto (no servía sin subagentes) y 9 medios | Corregidos |
