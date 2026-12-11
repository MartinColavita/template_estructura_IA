---
id: 2026-12-04-postmortem-portafolio-m107
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: portafolio, correcciones del uso real (M-107)"
description: Cierre de M-107 (bin/portafolio.py): huella por módulos de negocio, junturas en Python 3.11 y módulo del orquestador guardado; ocho auditorías independientes y lo que quedó abierto.
tags: [revisiones, postmortem, M-107, portafolio]
mejoras: [M-107]
last_updated: 2026-12-04
author: "equipo"
---

# Postmortem — portafolio, correcciones del uso real

> Lo que pasó de verdad, con números. Sin culpar personas: las causas están en el diseño y en las pruebas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-107 | Tres correcciones: (1) la huella y las decisiones cuentan sólo los módulos de negocio; (2) junturas sin `os.path.isjunction`, que funcionen en 3.11; (3) el módulo del orquestador guardado en el registro | (1) Se hizo con versión de huella (2), detección por carpeta con `.md` y módulos fijables con `--modulo-seguido`, y «a recalcular» para huellas viejas. (2) Detección por atributos y etiqueta de punto de reanálisis en Windows; la etiqueta de la nube no es enlace. Línea de base: `py -3.11` daba **7 fallas**, hoy **0**. (3) `--modulo` se guarda; sin él, `estado` que escribe frena antes de leer. Pruebas: de **75** a **148** casos, en `py -3.11` y `py -3.13`. Un caso (symlink real de `log.md`) no corre en este equipo y se cuenta aparte. | aplicada 2026-12-04 · auditada (HALLAZGO: ocho rondas, corregidas; ver «Auditorías hechas») · decisiones abiertas en «Qué queda pendiente» |

## Qué se descartó y por qué

- **Excluir sólo `configuracion-ia/` y `modulo-ejemplo/`** (lo que pidió el dueño): la primera auditoría mostró que la plantilla tiene doce secciones transversales, y que el conteo seguía inflado. Se excluyen las doce, y una prueba compara la lista contra las carpetas reales del repo, así que una sección nueva obliga a sumarla.
- **Detectar los módulos de negocio por contenido** (qué `.md` son propios comparando con la plantilla): la plantilla que copió un proyecto puede ser de otra versión, y cualquier diferencia contaría como conocimiento propio: la inflación de 285 fichas volvía por otra vía. Se descartó; el registro fija los módulos y la detección es por nombre.
- **Mecanismo para contar un módulo con nombre de sección de la plantilla** (por ejemplo `seguridad`): no se implementó. El nombre es el mismo en la plantilla y en el proyecto, así que no hay forma honesta de distinguirlos sin comparar contenido. Se frena con el motivo y queda como decisión abierta.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| La plantilla entró al conteo por una lista incompleta de secciones | La lista se armó de dos carpetas que se conocían, no de las que tiene la plantilla | La prueba compara `PLANTILLA` con las carpetas del repo (guard) |
| `listar` y la ficha daban «curado» o «PARA CURAR» a una huella a recalcular | Cada salida calculaba su propio estado y no todas miraban la versión | Un solo cálculo (`estado_de`) y la prueba mira las cinco salidas |
| Una subcarpeta que no se podía listar se contaba como «borrada» | `os.walk` sin `onerror` salta en silencio | Errores de listado = ilegibles (SIN DATOS), con prueba que simula el error |
| El registro se escribía a través de una juntura en `configuracion-ia/` | La comprobación de enlaces miraba sólo el archivo final, no el camino | `_destino_seguro` recorre todo el camino; prueba de juntura en el directorio del registro |
| El alta respondía OK con `cerebro-digital/` como juntura | El alta comprobaba `isdir`, no enlaces, y resolvía la ruta real antes de mirar | Enlace comprobado antes de resolver; prueba del alta |
| Un token se mostraba en claro en `--json` (y un trozo, por truncar antes de sanear) | Los detectores se aplicaban en la ficha, no en la salida JSON; el valor se cortaba antes de revisarlo | Todo lo que sale pasa por `para_mostrar` sin cortar antes; prueba con token de 40 caracteres |
| **Regresión propia**: sanear por componente dejaba ver 22 caracteres de una clave base64 que cruzaba una barra | Al cambiar a «por componente» se perdió la revisión de la ruta entera | `ruta_segura` mira primero la ruta entera y después cada componente; prueba con clave que cruza la barra |
| **Prueba que pasaba sin probar**: una aserción evaluaba la salida de una corrida anterior (una copia quedó antes de crear el proyecto) | Insertar casos por texto de ancla, sin revisar el orden de ejecución | Se quitó la copia; las aserciones de salida van después de la corrida que miran. Pendiente: un chequeo de aserciones huérfanas en la prueba |
| Un commit quedó con una prueba en FALLA | Se comprometió antes de correr la prueba final | Se corrigió reescribiendo el commit antes de publicarlo (no estaba publicado) |
| Un nombre CamelCase largo se ocultaba como si fuera clave | La heurística de clave no pedía dígitos | La clave tipo base64 exige un dígito (las claves casi siempre lo tienen) |

## Qué se aprendió

- **Las auditorías encontraron lo que la prueba no veía.** Con 148 casos en OK, ocho rondas hallaron fallas reales. La prueba mide lo que se le escribió; el auditor mira lo que falta. Vale mantener los dos.
- **Cada corrección nueva puede abrir una regresión.** Dos de las rondas (la clave por componente y el truncado previo al saneo) salieron de arreglos de otra falla. Un arreglo de seguridad tiene que probarse contra el caso que quiere cerrar y contra el que ya cerraba.
- **Un «OK» sin reproducción no vale** en lo que muestra secretos: el truncado y la barra dejaban pasar el caso que la prueba no tenía.
- **Para un chequeo que depende del sistema** (junturas, permisos, OneDrive) hace falta simular la señal (`lstat` falso) además de la prueba real, y contar como no corrido lo que no se puede probar. En Windows de este equipo no hay permiso de symlink: el caso real se cuenta aparte.
- Para el lote siguiente: un postmortem sin auditoría con veredicto no cierra. Acá, las auditorías son de `nucleo-verificador` (contexto limpio, sólo lectura), y la última verificación se hizo acotada al cambio, no sobre todo el archivo.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| **Decisión:** un módulo de negocio con nombre de sección de la plantilla (`seguridad`, `tickets`, `qa`…) no se puede contar: hoy se frena con el motivo. Opciones: renombrar las secciones del template, o un mecanismo explícito | M-107 (abierta) | Es decisión de la plantilla, no del script; no se inventó un mecanismo |
| **Decisión:** el registro versionado (`portafolio.json`) guarda la ruta absoluta del proyecto, que incluye el usuario del equipo; también sale en `--json` y `listar` | M-107 (abierta) | Hace falta la ruta para leer el proyecto; decidir si se guarda relativa o sin usuario |
| **Decisión:** la ruta raíz del proyecto (local) sale tal cual en `--json`, `listar` y en los mensajes de `agregar` (un nombre de carpeta con datos personales saldría en claro) | M-107 (abierta) | Es la ruta del registro; se sanea igual que el resto si se decide |
| La detección de claves es heurística: una clave sin palabra clave, sin formato conocido y sin barra no la detecta ningún detector (lo dice el encabezado) | M-107 | Límite de los detectores de `bin/auditoria/`, compartido con el resto del ecosistema |
| Un chequeo de aserciones huérfanas en la prueba (una aserción sobre una salida anterior pasa sin probar nada) | — | Se corrigió a mano; un control automático sería un cambio a la prueba |
| Catch-all del script (`str(e)` sin sanear) y el registro editado a mano con `%r` (mensajes de error) | M-107 | Sin excepción concreta que traiga un nombre del proyecto; se deja como camino potencial |
| Un symlink real de `log.md` no se puede crear en este equipo: el caso se cuenta como no corrido, y la lógica se prueba con un enlace simulado | M-107 | Permiso del sistema (Windows sin modo desarrollador) |
| Python 3.12 no se probó (no se pidió) | — | Fuera del pedido (3.11 y 3.13) |

## Auditorías hechas

Una línea por auditoría independiente (`nucleo-verificador`, contexto limpio, sólo lectura; el auditor recibe el qué y el porqué, no la conclusión).

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| 63a611b (primera entrega) | verificador independiente | HALLAZGO: 4 bloqueantes (plantilla incompleta, `listar` con huella vieja, `--sin-fichas` salteaba el módulo, caso sin correr) | Corregido en 6d86936 |
| 6d86936 | verificador independiente | HALLAZGO: 6 bloqueantes (plantilla con nombre de sección, subcarpeta ilegible contada como borrada, log del template, PARA CURAR en huella a recalcular, huellas dañadas, caso sin correr) | Corregido en 6b6f3bc |
| 6b6f3bc | verificador independiente | HALLAZGO: 2 bloqueantes (registro escrito a través de juntura en `configuracion-ia/`; nombre de sección sin aviso) | Corregido en ae2a44c |
| ae2a44c | verificador independiente | HALLAZGO: 2 bloqueantes (nombre con punto final, `para_curar` en huella a recalcular, `listar` sin SIN DATOS) | Corregido en cb8d35b |
| cb8d35b | verificador independiente | HALLAZGO: 2 bloqueantes (alta con `cerebro-digital/` juntura responde OK; token en `--json`) | Corregido en 56bd07b |
| 56bd07b | verificador independiente (acotada) | HALLAZGO: 2 bloqueantes (token partido por truncado; `listar` con juntura da «nunca») | Corregido en e9ff9dc |
| e9ff9dc | verificador independiente (acotada) | HALLAZGO: 1 bloqueante (clave base64 que cruza una barra deja ver 22 caracteres: regresión de la corrección por componente) | Corregido en d342175 y 2c207ba |
| 2c207ba | verificador independiente (acotada) | OK en el bloqueante; HALLAZGO no bloqueante: una palabra CamelCase larga se ocultaba | Corregido en 56df6f8 (exige dígito). **Este último cambio no tuvo una re-verificación independiente** |

Resultado de las pruebas al cierre: `bin/probar-portafolio.py` **148 casos, 0 fallas** con `py -3.11` y con `py -3.13`; **1 no corrido** (symlink real de `log.md`, sin permiso en este equipo; el caso simulado corre). `verificar-skills`, `probar-hook`, `probar-sync-espejos` y `verificar-revisiones` en OK.
