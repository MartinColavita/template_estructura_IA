---
name: portafolio
description: >-
  Seguir desde un proyecto orquestador a otros proyectos independientes LEYÉNDOLOS, nunca
  escribiendo en ellos: registrar o sacar un proyecto, ver el estado de todos (tablero,
  bloqueadas, últimas entradas del log, decisiones nuevas, infraestructura, rama y último
  commit) con fichas generadas en el orquestador, y avisar cuando el conocimiento nuevo de un
  proyecto pasa el umbral para curarlo (con el «sí» de la persona, por cerebro-curator). Usar
  cuando se pida "estado de los proyectos", "actualizá el portafolio", "sumá el proyecto X a
  <orquestador>", "sacá el proyecto X", "¿cómo viene el reproductor?", "/portafolio". Corre
  bin/portafolio.py; no cura sola. Español (Argentina).
metadata:
  seccion: conocimiento
---

# Portafolio

Un proyecto **orquestador** sigue a otros proyectos **independientes**: los lee, nunca escribe en ellos, y los
seguidos no saben que existe. Todo lo hace `bin/portafolio.py`, determinista y sin modelo; la skill lo corre, muestra
el resultado en criollo y, cuando hay conocimiento para curar, pide el «sí» y delega.

> **Por qué existe.** Abrir proyecto por proyecto para saber cómo vienen gasta tiempo y tienta a «arreglar algo de
> paso» en un repo ajeno. Acá la lectura es de un script, siempre igual, y lo único que se escribe queda en el
> orquestador: el registro y unas fichas generadas.

## Barreras (no se negocian)

- **Nunca se escribe en un proyecto seguido**: ni una ficha, ni un comentario en su tablero, ni un commit. Si algo de
  allá hay que cambiarlo, se dice qué y se trabaja **en ese proyecto**, con sus propias reglas.
- **Nada de secretos ni datos de personas**: el script trae conteos, títulos del log y de las decisiones, nombres de
  archivo y fechas; nunca el contenido de una ficha ni de la de infraestructura. No se abre a mano lo que el script
  no trajo para «completar» la respuesta.
- **SIN DATOS no es OK**: una ruta rota o un proyecto ilegible se informa como SIN DATOS, nunca como «sin novedades».
- **Las fichas generadas no se editan**: se pisan en cada `estado`. Lo que valga como conocimiento del orquestador
  pasa por el curador.

## Qué pide la persona → qué se corre

| Pedido | Comando | Qué se muestra |
|---|---|---|
| «Sumá el proyecto X a <orquestador>» | `python -I bin/portafolio.py agregar --alias <x> --ruta <carpeta> [--umbral N]` | Alta o el motivo del freno (ruta sin `cerebro-digital/`, de red, el propio orquestador, alias repetido) |
| «Sacá el proyecto X» | `python -I bin/portafolio.py quitar --alias <x>` | Que se sacó del registro; su ficha generada queda hasta que la borre una persona |
| «¿Qué proyectos sigo?» | `python -I bin/portafolio.py listar` | Alias, ruta, última curación y umbral |
| «Estado de los proyectos» / «actualizá el portafolio» | `python -I bin/portafolio.py estado [--alias <x>]` | Por proyecto: tarjetas y bloqueadas, decisiones nuevas, conocimiento pendiente contra el umbral; las fichas en `cerebro-digital/<modulo>/proyectos/` |

Salidas: `0` OK, `1` FRENA (se dice cuál barrera), `2` SIN DATOS (se nombra el proyecto). Agregar o quitar escribe
el registro del orquestador (`cerebro-digital/configuracion-ia/portafolio.json`): se muestra el comando y se corre
con el «sí» de la persona.

## Curar el conocimiento (umbral)

1. `estado` compara la huella del cerebro de cada proyecto (un hash por ficha, sin el backlog) con la de la última
   curación. Si las fichas nuevas, cambiadas y borradas llegan al umbral (10 por defecto), el proyecto queda
   **PARA CURAR**.
2. Se muestra el aviso, en criollo: *«El reproductor tiene 12 fichas nuevas o cambiadas desde la última vez (el
   umbral es 10) y una decisión nueva, DEC-014. ¿Querés que el curador arme el resumen para traerlo al
   orquestador?»* Sin el «sí» no se sigue (en un proyecto que lo pide así —SINTEL—, la palabra es **CONFIRMO**).
3. Con el «sí», se delega en `cerebro-curator` con la lista de archivos que dio `estado --json`: el curador lee esas
   fichas del proyecto seguido (sólo lectura), arma el resumen sin secretos ni datos de personas y lo persiste **en
   el orquestador** con frontmatter, wikilinks y firma en `log.md`, sólo lo que la persona validó.
4. Recién después de que la persona aprueba el resumen: `python -I bin/portafolio.py curado --alias <x>` (actualiza
   la huella y las decisiones vistas). Si el resumen no se aprobó, **no** se corre: el aviso vuelve en el próximo
   `estado`.

## Qué no hace

No cura sola, no decide qué conocimiento vale, no compara proyectos entre sí ni recomienda prioridades: muestra los
números y pregunta. El tablero de un proyecto que no es local (Azure, GitLab, Jira) no se lee: la ficha lo dice.
