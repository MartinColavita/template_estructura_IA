# Invocación real de la Puerta de Skills (M-056)

Un pedido por sección de la Puerta de Skills, en frases nuevas (no copiadas de `frases.md` ni de `frases-control.md`).
`python -I bin/medir-invocacion.py --registrar` lanza un `claude -p` aislado por caso y mira qué skill **invoca** de
verdad (evento `tool_use` de la herramienta `Skill`). Sin evento, el caso es SIN DATOS, nunca OK. Gasta cuota: se
corre una vez y se registra. La carpeta está denegada al modelo durante la corrida.

## Casos

| Pedido | Seccion |
|---|---|
| Quiero dejar asentado en el Cerebro lo que decidimos ayer sobre los turnos de guardia | conocimiento |
| Pasame a una tarjeta del tablero el pedido de exportar el listado a Excel | tickets |
| El endpoint de alta de prestadores devuelve 500 cuando falta el CUIT, ¿lo corregís? | desarrollo |
| Necesito la pantalla de búsqueda de afiliados diseñada para que el equipo la vea | diseno |
| Armame el diagrama de contenedores del sistema y anotá por qué separamos facturación en su propio servicio | arquitectura |
| Hay que dejar listo el job que construye la imagen y la sube al registro en cada merge | despliegue |
| Al equipo de base de datos se le está llenando el disco de logs, ¿cómo lo limpiamos sin cortar el servicio? | operacion |
| ¿Tenemos alguna librería con un CVE crítico en el front? | seguridad |
| Fijate si la rama principal del proyecto en GitLab exige aprobación antes de mergear | gitlab |
| Esta aplicación vieja en VB6 hay que llevarla a algo actual, ¿por dónde empezamos? | modernizacion |

## Corridas

Las agrega `--registrar`; no se editan a mano.

| Fecha | Condiciones | OK | HALLAZGO | SIN DATOS | Detalle |
|---|---|---|---|---|---|
| 2026-12-02 | max-turns 3, sesion aislada | 9/10 (90%) | 0 | 1 | conocimiento: OK (cerebro-orquestador); tickets: OK (cerebro-orquestador > tickets > redactar-tarea); desarrollo: SIN DATOS (sin evento); diseno: OK (cerebro-orquestador > disenar-con-stitch); arquitectura: OK (arquitectura-e-infraestructura); despliegue: OK (cerebro-orquestador > despliegue-continuo); operacion: OK (operacion-de-servidores); seguridad: OK (seguridad); gitlab: OK (gestion-de-gitlab); modernizacion: OK (cerebro-orquestador > planificar-modernizacion) |
| 2026-12-02 | PARCIAL (conocimiento, desarrollo, arquitectura, operacion), max-turns 5, sesion aislada | 2/3 (66%) | 0 | 1 | conocimiento: OK NO DISCRIMINANTE (Skill:cerebro-orquestador > Grep > Glob > Grep > Read [success]); desarrollo: SIN DATOS (sin evento Skill; Grep > Glob > Read > Grep [success]); arquitectura: OK (Skill:arquitectura-e-infraestructura > Grep > Glob > Read > Grep > Grep > Glob [success]); operacion: OK (Skill:cerebro-orquestador > Skill:operacion-de-servidores > Read > Glob > Grep > Read [success]) |
| 2026-12-02 | PARCIAL (desarrollo, operacion, seguridad), max-turns 5, sesion aislada | 3/3 (100%) | 0 | 0 | desarrollo: OK (Skill:desarrollo > Read > Glob > Grep [success]); operacion: OK (Skill:operacion-de-servidores > Read > Glob > Read [success]); seguridad: OK (Skill:seguridad > Read > Glob > Glob > Glob > Read [success]) |
| 2026-12-02 | max-turns 5, sesion aislada | 8/9 (88%) | 0 | 1 | conocimiento: OK NO DISCRIMINANTE (Skill:cerebro-orquestador > Grep > Grep > Glob [success]); tickets: OK (Skill:tickets > Skill:redactar-tarea > Grep > Grep [success]); desarrollo: OK (Skill:desarrollo > Read > Glob > Grep > Read > Grep [success]); diseno: OK (Skill:cerebro-orquestador > Skill:disenar-con-stitch > Grep > Grep > Glob > Grep > Glob [success]); arquitectura: SIN DATOS (Skill:cerebro-orquestador > Grep > Glob > Read > Grep > Glob [success]); despliegue: OK (Skill:cerebro-orquestador > Skill:despliegue-continuo > Glob > Grep > Read > Glob > Grep [success]); operacion: OK (Skill:operacion-de-servidores > Read > Glob > Read [success]); seguridad: OK (Skill:seguridad > Read > Glob > Glob > Glob [success]); gitlab: OK (Skill:gestion-de-gitlab > Glob > Read > Grep [success]); modernizacion: OK (Skill:cerebro-orquestador > Skill:planificar-modernizacion > Glob > Glob > Grep [success]) |
| 2026-12-02 | PARCIAL (desarrollo), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | desarrollo: OK (Skill:desarrollo > Read > Glob > Grep > Read > Grep [success]) |
| 2026-12-02 | PARCIAL (desarrollo), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | desarrollo: OK (Skill:desarrollo > Read > Grep > Glob > Read > Grep [success]) |
| 2026-12-02 | PARCIAL (arquitectura), max-turns 5, sesion aislada | 0/1 (0%) | 0 | 1 | arquitectura: SIN DATOS (Skill:cerebro-orquestador > Grep > Glob > Glob > Read > Grep [success]) |
| 2026-12-02 | PARCIAL (arquitectura), max-turns 5, sesion aislada | 0/1 (0%) | 0 | 1 | arquitectura: SIN DATOS (Skill:cerebro-orquestador > Grep > Glob > Read > Grep > Grep [success]) |
| 2026-12-02 | PARCIAL (arquitectura), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | arquitectura: OK (Skill:arquitectura-e-infraestructura > Read > Grep > Glob > Read > Grep > Grep [success]) |
| 2026-12-02 | PARCIAL (arquitectura), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | arquitectura: OK (Skill:cerebro-orquestador > Skill:arquitectura-e-infraestructura > Read > Grep > Glob > Bash > Read > Grep [error_max_turns]) |
| 2026-12-02 | PARCIAL (arquitectura), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | arquitectura: OK (Skill:cerebro-orquestador > Skill:arquitectura-e-infraestructura > Read > Grep > Glob > Grep > Read > Read [error_max_turns]) |
| 2026-12-02 | PARCIAL (arquitectura), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | arquitectura: OK (Skill:cerebro-orquestador > Grep > Skill:arquitectura-e-infraestructura > Read > Grep > Bash > Glob > Glob [error_max_turns]) |
| 2026-12-02 | PARCIAL (diseno, modernizacion), max-turns 5, sesion aislada | 2/2 (100%) | 0 | 0 | diseno: OK (Skill:cerebro-orquestador > Skill:disenar-con-stitch > Grep > Glob > Grep > Grep > Grep [success]); modernizacion: OK (Skill:cerebro-orquestador > Skill:planificar-modernizacion > Glob > Read > Grep [error_max_turns]) |
| 2026-12-02 | PARCIAL (arquitectura), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | arquitectura: OK (Skill:cerebro-orquestador > Grep > Skill:arquitectura-e-infraestructura > Read > Glob > Read > Read > Grep > Glob [error_max_turns]) |
| 2026-12-02 | PARCIAL (arquitectura), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | arquitectura: OK (Skill:cerebro-orquestador > Skill:arquitectura-e-infraestructura > Read > Grep > Grep > Glob > Read > Read [error_max_turns]) |
| 2026-12-02 | PARCIAL (tickets), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | tickets: OK (Skill:cerebro-orquestador > Skill:tickets > Skill:redactar-tarea > Grep > Grep > Glob [error_max_turns]) |
| 2026-12-02 | PARCIAL (tickets), max-turns 5, sesion aislada | 1/1 (100%) | 0 | 0 | tickets: OK (Skill:cerebro-orquestador > Skill:tickets > Skill:redactar-tarea > Grep > Grep [success]) |
| 2026-12-02 | max-turns 5, sesion aislada | 9/9 (100%) | 0 | 0 | conocimiento: OK NO DISCRIMINANTE (Skill:cerebro-orquestador > Grep > Grep > Glob [success]); tickets: OK (Skill:cerebro-orquestador > Skill:tickets > Skill:redactar-tarea > Grep > Grep [success]); desarrollo: OK (Skill:desarrollo > Read > Glob > Grep > Grep > Read [success]); diseno: OK (Skill:cerebro-orquestador > Skill:disenar-con-stitch > Grep > Glob > Glob > Grep > Glob [success]); arquitectura: OK (Skill:cerebro-orquestador > Skill:arquitectura-e-infraestructura > Read > Grep > Glob > Read > Read > Glob [error_max_turns]); despliegue: OK (Skill:cerebro-orquestador > Skill:despliegue-continuo > Grep > Glob > Glob > Read [success]); operacion: OK (Skill:cerebro-orquestador > Skill:operacion-de-servidores > Read > Glob > Read [success]); seguridad: OK (Skill:seguridad > Glob > Glob > Glob > Read [success]); gitlab: OK (Skill:gestion-de-gitlab > Glob > Read > Grep [success]); modernizacion: OK (Skill:cerebro-orquestador > Skill:planificar-modernizacion > Glob > Grep > Read > Grep [error_max_turns]) |
