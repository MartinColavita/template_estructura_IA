---
id: fuentes-desarrollo
tipo: fuentes
estado: F-Draft
modulo: general
title: Fuentes del método de desarrollo
description: De dónde salió cada idea del método de desarrollo — fuente, URL, licencia, fecha de consulta, qué se tomó y a dónde fue; dónde nos quedamos con lo nuestro y lo que no se tomó.
tags: [desarrollo, metodo, fuentes, bibliografia, okf]
last_updated: 2026-11-27
author: "equipo"
---

# Fuentes del método de desarrollo — qué se tomó y de dónde

La portada de la sección es [[cerebro-digital/desarrollo/index|Desarrollo]]; el método vive en la skill `desarrollo`.

## Para qué existe este archivo

Dos motivos, y ninguno es burocrático:

1. **La licencia MIT lo pide.** Permite usar y modificar el material, **con atribución**. Si
   tomamos ideas de ahí y no lo decimos, incumplimos la única condición que pone.
2. **Para poder revisar la fuente después.** Cuando alguien pregunte *"¿de dónde salió esta
   regla?"*, o cuando la fuente se actualice y queramos ver si aprendió algo nuevo, la
   respuesta tiene que estar escrita y no en la memoria de quien la escribió.

**Lo que NO es: una dependencia.** Esto es **bibliografía**, no un import. Nada de lo que se
cita acá se instala, se invoca ni se descarga en ninguna máquina; no hay servidor que
consultar ni token que configurar. Las skills están **escritas en este repositorio**, en
español, con nuestro vocabulario y nuestras reglas; lo que vino de afuera son ideas y
estructura, y acá queda dicho cuáles y de dónde.

---

## `wshobson/commands`

| | |
|---|---|
| Origen | https://github.com/wshobson/commands |
| Licencia | **MIT** — uso, modificación y redistribución **con atribución** |
| Consultado el | 2026-09-18 |
| Qué es | 57 comandos para Claude Code: 15 workflows y 42 herramientas |

### Qué se tomó, archivo por archivo

**Ideas y estructura, no texto.** El original está en inglés, escrito como *comandos*
(invocados por el usuario, no elegidos por el modelo) y referencia subagentes de su
repositorio hermano —`architect-review`, `test-automator`, `code-reviewer`— que acá no
existen. Copiarlo tal cual habría dejado referencias rotas.

| De dónde | Qué se adaptó | A dónde fue |
|---|---|---|
| `workflows/tdd-cycle.md` | Las fases como **compuertas**: no se avanza sin cumplir la anterior | [metodo/tdd-ciclo-y-evidencia.md](../configuracion-ia/skills/desarrollo/references/metodo/tdd-ciclo-y-evidencia.md) |
| `workflows/full-review.md` | Revisión **por dimensiones separadas** y clasificación por severidad | [metodo/code-review.md](../configuracion-ia/skills/desarrollo/references/metodo/code-review.md) |
| `workflows/feature-development.md` · `full-stack-feature.md` | La orquestación back + front **en paralelo** a partir de un contrato | [metodo/arrancar-funcionalidad.md](../configuracion-ia/skills/desarrollo/references/metodo/arrancar-funcionalidad.md) |
| `workflows/smart-fix.md` | El ciclo de arreglo y la distinción entre tipos de bug | [metodo/arreglar-un-bug.md](../configuracion-ia/skills/desarrollo/references/metodo/arreglar-un-bug.md) |
| `workflows/security-hardening.md` · `tools/security-scan.md` · `compliance-check.md` | Los controles de dato sensible: mínimo necesario, propósito, registro de acceso | [metodo/seguridad-y-datos-sensibles.md](../configuracion-ia/skills/desarrollo/references/metodo/seguridad-y-datos-sensibles.md) |
| `workflows/performance-optimization.md` · `tools/multi-agent-optimize.md` | Medir antes de optimizar, y los sospechosos habituales | [metodo/rendimiento.md](../configuracion-ia/skills/desarrollo/references/metodo/rendimiento.md) |
| `workflows/incident-response.md` | Contener → avisar → entender → arreglar → aprender | [metodo/incidentes.md](../configuracion-ia/skills/desarrollo/references/metodo/incidentes.md) |
| `workflows/git-workflow.md` | Convención de ramas y de mensajes de commit | [metodo/ramas-y-commits.md](../configuracion-ia/skills/desarrollo/references/metodo/ramas-y-commits.md) |
| `workflows/workflow-automate.md` · `tools/deploy-checklist.md` | Qué tiene que **frenar** el pipeline, y la vuelta atrás definida antes | [metodo/entregar-a-produccion.md](../configuracion-ia/skills/desarrollo/references/metodo/entregar-a-produccion.md) |
| `tools/test-harness.md` | Las **7 categorías**, el **testing por mutación**, el basado en propiedades, las fábricas y las causas de tests inestables | [metodo/armar-la-suite.md](../configuracion-ia/skills/desarrollo/references/metodo/armar-la-suite.md) |
| `tools/api-mock.md` | Generar las simulaciones **desde el contrato**, escenarios de error, latencia, deriva | [metodo/simular-api-desde-el-contrato.md](../configuracion-ia/skills/desarrollo/references/metodo/simular-api-desde-el-contrato.md) |
| `tools/api-scaffold.md` | La **taxonomía de familias de error** y la checklist de cierre. **Con el orden invertido** — ver abajo | [metodo/crear-endpoint.md](../configuracion-ia/skills/desarrollo/references/metodo/crear-endpoint.md) |
| `tools/pr-enhance.md` | Los **límites de tamaño** (20 archivos / 1000 líneas) y los bloques de la descripción | [metodo/merge-request.md](../configuracion-ia/skills/desarrollo/references/metodo/merge-request.md) |
| `tools/smart-debug.md` · `debug-trace.md` · `error-trace.md` · `error-analysis.md` | Reproducir antes de arreglar, correlación por `trace_id`, agrupar errores por causa | [metodo/depurar.md](../configuracion-ia/skills/desarrollo/references/metodo/depurar.md) |
| `tools/refactor-clean.md` · `tech-debt.md` | Qué se busca al refactorizar, y cómo se prioriza la deuda | [metodo/refactor.md](../configuracion-ia/skills/desarrollo/references/metodo/refactor.md) |
| `tools/monitor-setup.md` · `slo-implement.md` | Las **4 señales**, campos del log estructurado, alertas sin fatiga, presupuesto de error | [metodo/observabilidad.md](../configuracion-ia/skills/desarrollo/references/metodo/observabilidad.md) |
| `tools/db-migrate.md` | **Expandir / migrar / contraer**, tandas, vuelta atrás, validación antes y después | [metodo/migracion-de-base.md](../configuracion-ia/skills/desarrollo/references/metodo/migracion-de-base.md) |
| `tools/deps-audit.md` · `deps-upgrade.md` · `config-validate.md` | Revisión de vulnerabilidades y licencias, actualizar de a una, manejo de secretos | [metodo/dependencias-y-config.md](../configuracion-ia/skills/desarrollo/references/metodo/dependencias-y-config.md) |
| `tools/accessibility-audit.md` | Los chequeos de teclado, foco, nombre accesible y contraste | [metodo/accesibilidad.md](../configuracion-ia/skills/desarrollo/references/metodo/accesibilidad.md) |
| `tools/code-explain.md` · `onboard.md` | Leer de afuera hacia adentro, y el arranque de alguien nuevo | [metodo/entender-codigo-ajeno.md](../configuracion-ia/skills/desarrollo/references/metodo/entender-codigo-ajeno.md) |

Las plantillas por stack —[metodo/tdd-stack-back.md](../configuracion-ia/skills/desarrollo/references/metodo/tdd-stack-back.md) y
[metodo/tdd-stack-front.md](../configuracion-ia/skills/desarrollo/references/metodo/tdd-stack-front.md)— no toman nada de esta fuente: son
material propio que cada proyecto completa al elegir su stack.

**33 de los 57 comandos**, agrupados en las 20 filas de arriba — varias filas citan más de una
fuente. **Los otros 24 se descartaron por no aplicar.**

**De esos 24 se nombran 20 acá abajo; la lista NO es exhaustiva.** Agrupados por el motivo del
descarte: ML y datos (`data-pipeline`, `data-driven-feature`, `data-validation`), móvil
(`multi-platform`), migración de sistemas viejos (`legacy-modernize`, `code-migrate`),
infraestructura que todavía no manejamos (`docker-optimize` y el de manifiestos de
orquestación de contenedores), nube y costos (`cost-optimize`), meta-herramientas
(`improve-agent`, `prompt-optimize`, `ai-assistant`, `ai-review`, `langchain-agent`,
`multi-agent-review`, `context-save`, `context-restore`), y los que ya cubren nuestras propias
skills del Cerebro (`issue`, `standup-notes`, `doc-generate`).

### Lo más valioso que salió de ahí

**El testing por mutación.** Es la respuesta mecánica a nuestra propia regla *"un test que no
puede fallar no sirve"*: cambia el código a propósito y mira si algún test se da cuenta. Mide
lo que la cobertura no puede.

### Dónde le dimos vuelta el orden

`api-scaffold` genera el schema y los tests **al final**, después de la implementación. Acá es
al revés: **contrato primero, tests después, código último**. Un contrato que sale de la
implementación no puede contradecirla nunca, y entonces no sirve para que el front programe
contra él.

### Dónde somos más exigentes que la fuente

Vale dejarlo escrito, porque justifica haber escrito material propio en vez de traducir:

1. **Evidencia del rojo guardada**, y que haya fallado **en su aserción** — no sólo la
   instrucción de verificar que falle.
2. **Verificador distinto del productor.** Quien escribe nunca aprueba.
3. **Veredicto de tres estados** (OK / HALLAZGO / SIN DATOS). "No pude mirar" no es "está
   bien".
4. **Regla del cero.** Un conteo en cero sobre entrada externa no es aprobado: es no
   auditable.
5. **PHI prohibido** con lista de marcadores, en todo: código, tests, fixtures, logs,
   contrato y descripción del Merge Request.

### Qué NO se tomó

El formato de comando, las referencias a subagentes inexistentes, el inglés, su stack de
ejemplo, y su definición más floja de "test en rojo".

---

## `DietrichGebert/ponytail`

| | |
|---|---|
| Origen | https://github.com/DietrichGebert/ponytail |
| Licencia | **MIT** — uso, modificación y redistribución **con atribución** |
| Consultado el | 2026-11-11 (versión 5.3.3, commit `96608e0`) |
| Qué es | Un prompt de «desarrollador senior perezoso» (el cambio más chico que resuelve todo el pedido), más comandos de revisión, auditoría y registro de atajos, y adaptadores para unas 20 herramientas |

### Qué se tomó

**Ideas, no texto**, comparadas regla por regla contra el método antes de entrar:

| De dónde | Qué se adaptó | A dónde fue |
|---|---|---|
| `skills/ponytail/SKILL.md` | La **escalera** antes de escribir (¿hace falta? → ¿ya existe? → biblioteca estándar → dependencia instalada → una línea → el mínimo), lo que nunca se recorta, y «completo en el cambio» | [metodo/tdd-ciclo-y-evidencia.md](../configuracion-ia/skills/desarrollo/references/metodo/tdd-ciclo-y-evidencia.md) §«VERDE» (`guiar-tdd` apunta ahí) |
| `skills/ponytail/SKILL.md` | Buscar **todos los llamadores** antes de arreglar una función compartida | [metodo/arreglar-un-bug.md](../configuracion-ia/skills/desarrollo/references/metodo/arreglar-un-bug.md) |
| `skills/ponytail-review/SKILL.md` | Revisar **el código que el cambio toca**, no sólo el diff; la carga esperada; «sin caso concreto no hay hallazgo»; la dimensión **lo que sobra**; el hallazgo **en cuatro partes** para una persona | [metodo/code-review.md](../configuracion-ia/skills/desarrollo/references/metodo/code-review.md); el formato para personas, en [metodo/merge-request.md](../configuracion-ia/skills/desarrollo/references/metodo/merge-request.md) |
| `skills/ponytail-debt/SKILL.md` | La **marca de atajo** con su límite y su disparador, y juntarlas para que lo «para después» no se pudra | [metodo/refactor.md](../configuracion-ia/skills/desarrollo/references/metodo/refactor.md) §«Deuda técnica» y `bin/atajos.py` |

### Dónde nos quedamos con lo nuestro

1. **Tests:** la fuente pide «un test chico si hay lógica no trivial». Acá sigue el rojo por ítem,
   con evidencia y verificado por otro agente.
2. **Abstracciones:** la fuente marca como sobrante una interfaz con una sola implementación. Acá las
   interfaces que manda `C1` ([[decisiones#DEC-002 — Arquitectura del código por módulos de dominio con capas|DEC-002]]) son estructura, no sobrante.
3. **Comentarios:** la fuente pide comentar sólo el porqué. Acá sigue el resumen de cada clase con la
   regla `[RN-…]` que implementa (`C4`), que es trazabilidad.
4. **Niveles** (`lite`, `full`, `ultra`): no se tomaron. El alcance lo fija la Tarea (G1); discutir el
   pedido es de la planificación, no del código.

### Qué NO se tomó

El plugin y sus hooks (se inyectaría en cada sesión y en cada subagente, también en el verificador,
que tiene que arrancar limpio), la barra de costos, los adaptadores, la auditoría del repo entero, el
inglés, y los números de su benchmark como prueba: son del propio autor, no independientes.

_Últ. modif.: 2026-11-27 — @equipo — mudada desde la skill `desarrollo` a su sección_
