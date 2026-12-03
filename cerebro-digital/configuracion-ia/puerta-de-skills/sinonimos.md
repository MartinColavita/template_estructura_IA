---
id: puerta-sinonimos
tipo: referencia
estado: F-Draft
modulo: general
title: "Sinónimos del buscador de la Puerta de Skills"
description: Términos que el buscador de skills (python -I bin/puerta-skills.py --buscar) trata como el mismo, para que un pedido con otra palabra encuentre la skill.
tags: [puerta-de-skills, buscador, sinonimos]
last_updated: 2026-11-27
author: "equipo"
---

# Sinónimos del buscador de la Puerta de Skills

Los lee `python -I bin/puerta-skills.py --buscar` (y `--probar`). Cada fila es un grupo: el término y todo lo que
figura en «Equivale a» (separado por comas o barras) se tratan como la misma palabra, en el pedido y en las skills.
Dos filas que comparten un término quedan unidas. Se normaliza igual que la búsqueda: sin mayúsculas, sin acentos,
sin palabras vacías y con la raíz simple, así que no hace falta poner plurales ni el voseo. Vale una expresión de
varias palabras («work item», «pull request»).

Es vocabulario de un equipo de software, no de un proyecto: lo propio del dominio se suma acá. Una fila de más
también daña (junta lo que no es lo mismo): ante la duda, no se agrega. En este archivo va una sola tabla.

| Término | Equivale a |
|---|---|
| servidor | host, máquina, server, vm, nodo |
| pipeline | ci, ci/cd, integración continua, workflow |
| desplegar | despliegue, deploy, deployment |
| ticket | tarjeta, work item, card, issue |
| tablero | board, kanban |
| pantalla | maqueta, mockup, prototipo, wireframe, ui |
| prueba | test, testing, testear, probar |
| error | bug, falla, fallo, defecto |
| base de datos | bd, db, database |
| diagrama | diagram, gráfico |
| presentación | ppt, powerpoint, deck, slides, diapositivas |
| seguridad | security, ciberseguridad |
| vulnerabilidad | vulnerability, cve |
| documentación | docs, documentation |
| reunión | meet, meeting, minuta |
| repositorio | repo, repository |
| merge request | mr, pull request, pr |
| certificado | cert, certificate, tls, ssl |
| estimar | estimación, estimate, story points |
| requerimiento | requisito, requirement |
| contenedor | container, docker |
| infraestructura | infra, infrastructure, iac |
| dependencia | librería, paquete, package, library |
| tarea | task |
| historia | historia de usuario, user story, story, hu |
| secreto | contraseña, password, credencial, token |
| incidente | caída, caído, cayó, outage |
| lento | lentitud, performance, rendimiento |
| código | code |
| arquitectura | architecture |
| parche | patch, parchear |
| respaldo | backup |
| cerebro | okf, base de conocimiento, knowledge base |
| conocimiento | knowledge |
| auditar | audit |
| diseñar | diseño, design |
| pantalla | screen |
| migrar | migración, migrate, migration |
| comentar | comentario, comment |
| revisar | revisión, review |
| escribir | write |
| redactar | draft |
| corregir | arreglar, fix |
| planificar | planear, plan |
| buscar | search, find |
| verificar | chequear, comprobar, check |
| subir | upload |
| crear | create |
| actualizar | update, upgrade |
| borrar | eliminar, delete, remove |
| cerrar | close |
| asignar | assign |
| equipo | team |
| proyecto | project |
| aplicación | app, application |
| usuario | user |
| cliente | customer, client |
| transcripción | transcript |
| ambiente | entorno, environment |
| producción | prod, production |
| rama | branch |
| escanear | escaneo, scan |
| disco | disk |
| memoria | memory |
| sesión | session |
| hallazgo | finding |
| regla | rule |
| negocio | business |
| flujo | flow |
| paso | step |
| escenario | scenario |
| criterio de aceptación | acceptance criteria |
| contrato | contract |
| plantilla | template |
| legado | legacy |
| refactorizar | refactor |
| reescribir | rewrite |
| servicio | service |
| explicar | explain |
| dibujar | draw |
| tabla | table |
| e2e | end to end, punta a punta |
| proponer | propuesta, propose, suggest |
| mejorar | mejora, improve |
| analizar | análisis, analyze, analysis |
| validar | validate |
| prioridad | priority |
| decisión | decision |
