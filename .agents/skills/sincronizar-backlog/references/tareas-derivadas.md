# Plantilla de las Tareas derivadas

Parte de la skill `sincronizar-backlog`: se lee cuando el GATE de NIVEL confirmó dev/planning y se redactan las Tareas de una Historia. Es la continuación del bullet de NIVEL de «Barreras».

**Cómo se parte la Historia en Tareas.** Con dev/planning confirmado, la IA deriva las Tareas por la estructura
técnica de la Historia: por endpoint/caso de uso y **capa afectada** (`api`/`application`/`domain`/`infra`) + front,
más una Tarea de test de integración si toca una dependencia externa. El desglose es **juicio técnico de la reunión
de devs, NO sale 1:1 de la ficha** como los niveles de arriba.

**Cada Tarea usa la plantilla detallada** ([[plantillas/tarea]]) con **Contrato técnico (entrada/salida)** —que para capa `api` va como fragmento OpenAPI (YAML)—, validaciones, casos de error, **Especificación cerrada (SDD)** con la tabla que mapea los **Escenarios del Gherkin de la Historia** a los tests, la **lista de "Tests a escribir PRIMERO" (test-first)** numerada y el bloque **Modos de falla evaluados** (una línea por familia: cubierta por un test, o descartada con su motivo) (obligatorio si capa `api`/`application`/`domain`; DoR en [[redactar-tarea]] §3.1) — no Tareas de una línea.
