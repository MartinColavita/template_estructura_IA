# Índice de la sección desarrollo

Lo genera `python -I bin/puerta-skills.py --generar` con la primera oración de cada descripción: no se edita a mano.

- `automatizar-e2e`: El rol de QA automatización: escribir y mantener las pruebas de punta a punta de una Historia con el motor que DEC-003 fija según el tipo de aplicación: Playwright para web y Electron (y para el front de una app de escritorio con webview, probado en navegador), WebDriver para Tauri o escritorio...
- `desarrollar-asignadas`: Revisar el tablero de DEC-006 (Azure, GitLab o Jira por MCP, o el local de archivos), tomar las Tareas asignadas sin dependencias pendientes y desarrollarlas en paralelo: un worktree y un worker por tarjeta, con la misión única de armar-mision.py.
- `disenar-pruebas`: El rol de tester: a partir de una Historia con su Gherkin, armar el plan de pruebas de aceptación: qué Escenarios se automatizan de punta a punta y cuáles quedan exploratorios, los bordes y los datos de prueba (sin datos de personas), el ambiente y el estado inicial, y una lista para recorrer a mano...
- `escribir-pruebas-punta-a-punta`: Escribir en la suite de punta a punta del proyecto (qa/e2e/, Playwright) las pruebas DE DESARROLLO de UNA Tarea del tablero, a partir de su tarjeta, sólo cuando un dev lo pide.
- `probar-punta-a-punta`: Correr las pruebas de punta a punta DE DESARROLLO (Playwright, la suite qa/e2e/) por Tarea del tablero; NO las de un equipo de QA con su propia herramienta o repositorio.
- `pruebas-punta-a-punta`: Puerta a las pruebas de punta a punta DE DESARROLLO (Playwright, la suite qa/e2e/): redactar su Tarea, escribirlas, correrlas o dejar su evidencia en la tarjeta.
- `redactar-prueba-punta-a-punta`: Redactar UNA Tarea de prueba de punta a punta DE DESARROLLO (etiqueta punta-a-punta, título «Prueba de punta a punta: <flujo>») a partir de su Historia y de las Tareas de desarrollo que prueba, con su plantilla propia: Ambiente fijo (local y desplegado), Datos de prueba citados de la ficha con sus...
