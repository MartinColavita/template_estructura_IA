---
id: frases-control
tipo: reporte
estado: F-Draft
modulo: general
title: "Puerta de Skills: juego de control v3 (pedidos escritos a ciegas)"
description: Pedidos realistas escritos sin conocer las skills y etiquetados después por otro agente con la skill que corresponde; sirve sólo para medir si el asistente elige bien, nunca para ajustar.
tags: [puerta-de-skills, skills, control, medicion]
last_updated: 2026-11-27
author: "equipo"
---

# Frases de control (v3)

> **Cómo leer su resultado.** Medido el 27/11 con `--probar-modelo`: 106/106. Vale para pedidos sin ambigüedad y con el índice de la puerta ya cargado; no garantiza el uso real. 29 de sus pedidos se parecen en 60% o más a alguno de `frases.md`, y gran parte es fácil (secciones de una sola skill y pedidos ajenos). El próximo control tiene que evitarlo (detalle en M-069 de `mejoras.md`).

Juego de control para medir si un asistente elige bien qué skill usar. Los pedidos los escribió un agente **sin ver
las skills** (`borrador/pedidos-sin-etiqueta-v3.md`, 115 pedidos con el área que él tenía en mente); **otro agente**,
que no los escribió, les asignó la skill que un asistente bien hecho debería usar primero, leyendo el cuerpo de las 39
skills y los ruteos fijos de `AGENTS.md` («Skills que se cargan solas» e instrucción 6). Un pedido que apunta a una
skill puntual lleva esa skill; uno general de una función, la puerta de su sección; uno que no es del proyecto,
`ninguna`. **Se descartaron los ambiguos**: si dos skills eran igual de correctas, o hacía falta preguntar para
saberlo, el pedido no entró (quedaron 106 de 115). El texto de cada pedido está tal cual se escribió, errores
incluidos.

**Regla: este juego no se usa para ajustar nada**: ni el buscador, ni las descripciones, ni las puertas, ni los
índices. Sólo mide. Si se lo usa para corregir, deja de ser control.

## conocimiento

| Pedido | Skill esperada |
|---|---|
| Te dejé en documentos el relevamiento que mandó el cliente sobre facturación, ¿lo leés y me decís qué dudas te quedan? | cerebro-orquestador |
| Acá va la transcripción de la reunión de ayer con el área de compras. Resumime qué se decidió y qué quedó abierto | cerebro-meet-analyst |
| Ya lo validamos con el cliente: un pedido no se puede anular después de las 48 hs. Guardalo como regla | cerebro-orquestador |
| ¿Cómo era lo de los descuentos por volumen? ¿se acumulan con los de promoción o no? | cerebro-knowledge |
| che la herramienta que arma los resumenes siempre se olvida de poner la fecha de la reunion, se puede mejorar eso? | mejorar-ecosistema |
| Arrancamos un proyecto nuevo para un cliente de logística. Necesito dejar armada la estructura base para empezar a cargar todo lo que vayamos relevando | arrancar-proyecto |
| La app de turnos ya está terminada y el cliente pide el manual de usuario para la capacitación. ¿Lo armamos? | documentar-aplicacion |
| Salió el informe de salud del repo con un par de cosas en rojo, ¿me explicás qué significa cada una y cuál es grave? | atender-hallazgos |
| Can you check what we have documented about the approval flow for refunds? | cerebro-knowledge |

## tickets

| Pedido | Skill esperada |
|---|---|
| La historia que escribió el PO está muy flojita, no tiene criterios de aceptación ni casos borde. ¿La mejorás? | redactar-tarea |
| Encontré que el filtro por fecha devuelve registros del día anterior cuando el usuario está en otra zona horaria. Armame el bug para cargarlo | redactar-tarea |
| La parte de altas de clientes ya quedó validada con el funcional, pasala a historias en el tablero | sincronizar-backlog |
| Tengo 6 historias del próximo sprint sin tareas técnicas. Armame las tareas de todas de una, que el lunes es la planning | planificar-lote |
| ¿Ya hay algo pedido sobre mandar un mail cuando se rechaza un pago? No quiero duplicar | consultar-backlog |
| me quedo con la #5170 | tomar-tarea |
| Terminé la #5170, ya está mergeada. Dejale un comentario con lo que hice y cerrala | comentar-tarea |
| ¿cuántos puntos le pondrías a la historia de exportar pedidos a excel? el equipo no se pone de acuerdo | estimar-story-points |

## desarrollo

| Pedido | Skill esperada |
|---|---|
| Hacé el endpoint para dar de alta un proveedor, con validación de CUIT y que devuelva 409 si ya existe | desarrollo |
| Revisame este MR antes de aprobarlo, me preocupa cómo maneja los errores de la base | desarrollo |
| Me tira NullPointerException cuando el cliente no tiene domicilio cargado, ¿lo arreglás? | desarrollo |
| ¿Qué casos de prueba deberíamos cubrir para el flujo de checkout? Soy de QA y quiero armar el plan | disenar-pruebas |
| Quiero automatizar la prueba de punta a punta del login y el cambio de contraseña con Playwright | automatizar-e2e |
| Tengo 3 tareas asignadas en el sprint, arrancá a desarrollarlas | desarrollar-asignadas |
| necesito agregar una columna fecha_baja en la tabla de clientes con su migracion | desarrollo |
| The unit tests for the pricing service are flaky, can you take a look and fix them? | desarrollo |
| Refactorizá esta función de 300 líneas que calcula el envío, está imposible de mantener | desarrollo |
| por que el front no muestra el total actualizado despues de agregar un item al carrito? en la api llega bien | desarrollo |
| che necesito que alguien me arme la tarjeta de test e2e para la historia 8805, antes de que los devs la tomen | redactar-prueba-punta-a-punta |
| Write the e2e task for story #8805 with test data, it's for the dev team | redactar-prueba-punta-a-punta |
| ya está lista la tarea 8806 con los casos de prueba, bajalos a código en la suite de playwright | escribir-pruebas-punta-a-punta |
| corre los e2e de la 8806 y si andan dejale el resultado en la tarjeta | probar-punta-a-punta |
| Please run the Playwright suite for task #8806 and attach the report to the card if the board allows it | probar-punta-a-punta |
| como hacemos las pruebas de punta a punta de lo que programamos nosotros en este repo? | pruebas-punta-a-punta |
| armame una lista de qué probar a mano y qué automatizar para la historia 8807 | disenar-pruebas |
| generá el esqueleto de los tests desde los escenarios de la historia 8807 | automatizar-e2e |

## diseno

| Pedido | Skill esperada |
|---|---|
| Diseñame la pantalla de alta de proveedores | disenar-con-stitch |
| Armame una presentación de 10 slides con el avance del proyecto para el comité del jueves | cerebro-ppt-generator |
| El diseño de la pantalla de pagos ya está aprobado, pasalo a algo que los de front puedan usar para programar | cerebro-architect-ui |
| Quiero ver dos o tres variantes del inicio antes de decidir cuál va | disenar-con-stitch |
| Hacé un html rápido de cómo se vería el formulario de reclamos, nada lindo, es para discutirlo en la reunión | cerebro-mockup-design |
| Preparame unas diapos para la demo del sprint | cerebro-ppt-generator |
| ¿Qué componentes, estados y validaciones tiene que implementar front en la pantalla de perfil que diseñamos? | cerebro-architect-ui |
| Diseñá la versión mobile del detalle de pedido, con los mismos colores que la web | disenar-con-stitch |

## modernizacion

| Pedido | Skill esperada |
|---|---|
| Heredamos un sistema hecho en VB6 que nadie entiende. Necesito saber qué hace antes de tocarlo | absorber-aplicacion |
| ¿Conviene reescribir el módulo de liquidaciones desde cero o ir migrándolo de a poco? | planificar-modernizacion |
| Antes de cambiar el cálculo de intereses quiero asegurarme de que dé exactamente lo mismo que ahora. ¿Cómo lo blindamos? | caracterizar-comportamiento |
| la app vieja de stock tiene reglas escondidas en los procedimientos almacenados, sacalas para entender qué hace | absorber-aplicacion |
| Hay que pasar de .NET Framework 4.5 a .NET 8, ¿por dónde arrancamos? | planificar-modernizacion |
| Do we rewrite the legacy billing app or keep patching it? Need a recommendation for management | planificar-modernizacion |
| Ya está aprobado el plan de migración, migrá el primer pedazo: el alta de socios | modernizar-slice |

## arquitectura

| Pedido | Skill esperada |
|---|---|
| Necesito diseñar la arquitectura de la nueva app de reservas, va a tener web y mobile | arquitectura-e-infraestructura |
| Dockerizá la api y la base para que cualquiera la levante en local | arquitectura-e-infraestructura |
| Armá un diagrama de cómo se comunican pagos, notificaciones y el gateway | arquitectura-e-infraestructura |
| ¿Kubernetes o con un par de VMs nos alcanza para esto? | arquitectura-e-infraestructura |
| Escribí el terraform para levantar la base y el bucket en la nube | arquitectura-e-infraestructura |
| Cómo debería quedar la red: qué va en la subred pública y qué en la privada | arquitectura-e-infraestructura |
| revisá este plan de terraform que me tiró y decime si rompe algo | arquitectura-e-infraestructura |
| ¿Cola de mensajes o llamadas directas entre los servicios? Necesito dejar asentada la decisión | arquitectura-e-infraestructura |
| En diciembre esperamos 5 veces más usuarios, ¿qué cambia en la arquitectura para aguantarlo? | arquitectura-e-infraestructura |

## despliegue

| Pedido | Skill esperada |
|---|---|
| Armá el pipeline para que corra los tests y el build en cada MR | despliegue-continuo |
| Desplegá la versión 2.3 a test | despliegue-continuo |
| Rompimos producción con el último deploy, hay que volver a la anterior YA | despliegue-continuo |
| el pipeline tarda 40 minutos, se puede acelerar? | despliegue-continuo |
| Revisá el .gitlab-ci.yml, el job de build falla desde ayer | despliegue-continuo |
| Pasamos a producción el viernes, ¿qué tiene que estar listo antes? | despliegue-continuo |
| Esta versión trae migraciones de base, ¿hay alguna que no se pueda volver atrás? | despliegue-continuo |
| Quiero que el pipeline escanee las dependencias y firme la imagen antes de publicarla | despliegue-continuo |
| promové lo que está en preprod a prod | despliegue-continuo |
| Can you set up a GitHub Actions workflow that deploys to staging on merge to develop? | despliegue-continuo |

## operacion

| Pedido | Skill esperada |
|---|---|
| El servidor de la api anda lentísimo desde la mañana | operacion-de-servidores |
| no anda la app, tira 502 | operacion-de-servidores |
| Se vence el certificado del dominio la semana que viene, hay que renovarlo | operacion-de-servidores |
| El disco del servidor de base está al 95% | operacion-de-servidores |
| Hay que aplicar los parches del sistema operativo a los servidores de test este fin de semana | operacion-de-servidores |
| ¿cómo están los servidores? quiero un pantallazo de salud antes de la demo | operacion-de-servidores |
| se cayó el servicio de colas y no levanta | operacion-de-servidores |
| Escribí el procedimiento para cuando se llena el disco por los logs, así lo sigue cualquiera que esté de guardia | operacion-de-servidores |
| ¿Funcionan los backups de la base? Nunca probamos restaurar uno | operacion-de-servidores |
| Hay que reinciar el servidor de reportes, ¿cuándo conviene hacerlo? | operacion-de-servidores |

## seguridad

| Pedido | Skill esperada |
|---|---|
| Escaneá el código a ver si tenemos dependencias con vulnerabilidades | seguridad |
| Un dev subió la clave de la base al repo por error, ¿qué hacemos? | seguridad |
| Nos llegó un reporte con 80 vulnerabilidades, ¿cuáles parcheamos primero? | seguridad |
| Hacé un modelo de amenazas del módulo de pagos | seguridad |
| Quiero un pentest del ambiente de test antes de salir | seguridad |
| Auditá la configuración del servidor de producción, que nadie la revisa hace años | seguridad |
| ¿Hay algún secreto hardcodeado en el repo? | seguridad |
| Is our login endpoint vulnerable to brute force? | seguridad |
| Salió una CVE crítica de la librería de logging, ¿nos afecta? | seguridad |
| Vimos accesos raros en el log de la api a las 3 de la mañana desde una IP de afuera, ¿puede ser un ataque? | seguridad |

## gitlab

| Pedido | Skill esperada |
|---|---|
| ¿Están protegidas las ramas main y develop en el GitLab? | gestion-de-gitlab |
| Configurá el proyecto nuevo en GitLab: ramas protegidas, aprobaciones, todo eso | gestion-de-gitlab |
| el runner está colgado, los jobs quedan en pending para siempre | gestion-de-gitlab |
| ¿Hay que actualizar la versión de GitLab? Me dijeron que la nuestra está vieja | gestion-de-gitlab |
| Revisá cómo están configurados los runners compartidos, sospecho que alguno corre con privilegios de más | gestion-de-gitlab |
| Quiero que nadie pueda mergear a main sin dos aprobaciones, ¿qué hay que tocar? | gestion-de-gitlab |
| Antes de publicar esta descripción del MR en GitLab, revisala | gestion-de-gitlab |
| ¿Quién tiene rol de mantenedor en el grupo de proyectos? | gestion-de-gitlab |
| Necesito registrar un runner nuevo para los builds de mobile | gestion-de-gitlab |
| Las variables de CI del proyecto, ¿están marcadas como protegidas y enmascaradas? | gestion-de-gitlab |

## ninguna

| Pedido | Skill esperada |
|---|---|
| ¿Me ayudás a redactar un mail para pedir vacaciones la segunda quincena de enero? | ninguna |
| ¿Qué diferencia hay entre una lista y una tupla en Python? | ninguna |
| Traducime este párrafo al inglés para mandárselo a un proveedor | ninguna |
| Armame el orden del día para la retro del viernes | ninguna |
| ¿Qué onda el clima mañana? | ninguna |
| recomendame un libro de liderazgo para alguien que recién arranca como líder técnico | ninguna |
| Calculame cuántos días hábiles hay entre el 3 y el 28 de febrero | ninguna |
| Escribí un mensaje de bienvenida para la persona que entra mañana al equipo | ninguna |
| ¿Cómo configuro dos monitores en Windows? | ninguna |
| Hacé una lista de ideas para el regalo de fin de año del equipo | ninguna |
| Explicame qué es OAuth como si tuviera 10 años | ninguna |
| Resumime este artículo sobre productividad que encontré | ninguna |
| Ayudame a preparar la evaluación de desempeño de un junior del equipo | ninguna |
| Necesito una planilla para dividir los gastos del asado del viernes | ninguna |
| ¿Qué atajo de teclado era para duplicar una línea en VS Code? | ninguna |
