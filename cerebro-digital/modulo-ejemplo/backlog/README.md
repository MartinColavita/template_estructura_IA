# backlog — el tablero local (cuando `DEC-006` fija el tablero local)

Acá viven los work items cuando `DEC-006` fija el **tablero local**: un archivo por ítem, con
frontmatter (`id`, `tipo`, `estado`, `titulo`, `padre`, `etiqueta`, `asignado`, `iteracion`, `puntos`,
`relaciones`) y un `#ID` secuencial. Los crea y los mueve `bin/tablero-local.py`; nadie los edita a
mano salvo para corregir texto.

```bash
python bin/tablero-local.py crear --tipo Historia --titulo "Crear una reserva" --padre 2 --etiqueta reservas
python bin/tablero-local.py listar --estado New
python bin/tablero-local.py tomar 3 --quien martin   # "ejecuta" es etiqueta: el script no frena por ella (convencion de las skills; M-104)
python bin/tablero-local.py comentar 3 --texto "Cierre: rama task/3-crear-reserva, MR !7"
python bin/tablero-local.py estado 3 Closed --confirmado
python bin/tablero-local.py buscar "reserva" --abiertos        # deduplicación por objetivo
python bin/tablero-local.py crear --tipo Historia --titulo "Cancelar una reserva" --plantilla   # cuerpo = plantilla del tipo
python bin/tablero-local.py editar 3 --campo puntos --valor 5   # escala 1, 2, 3, 5, 8, 13, 20
python bin/tablero-local.py cuerpo 3 --desde descripcion.md     # pisar texto ya escrito exige --confirmado
python -I bin/tablero-visual.py --abrir                         # el tablero en pantalla (herramienta de la persona)
```

Los comentarios (`## Comentarios`) se agregan con `comentar` y no se pisan nunca al cambiar la descripción.

Los adjuntos de una tarjeta (capturas y pdf) van a `adjuntos/<id>/` con
`python bin/tablero-local.py adjuntar <id> --desde captura.png`. **Los adjuntos no se versionan** (pueden traer
datos de personas): el `.gitignore` raíz tiene `**/backlog/adjuntos/`; si el equipo decide versionarlos, se saca esa
línea del `.gitignore`. Igual, nunca datos reales de personas: tapalos antes de adjuntar. Borrar un adjunto no lo
hace ninguna herramienta.

Las skills del pipeline (`redactar-tarea`, `cargar-a-azure`, `tomar-tarea`, `comentar-tarea`,
`consultar-backlog`, `sincronizar-backlog`, `planificar-lote`, `desarrollar-asignadas`) aplican acá
**los mismos GATEs** que con Azure: tablero autorizado (esta carpeta), deduplicación con `buscar`,
confirmación antes de escribir, borrado con dos «sí» (`--confirmado`) y, en modo equipo, nivel y tarjeta congelada
([[tablero-autorizado]]). El
script sólo ejecuta lo que la skill ya confirmó. Las plantillas de cada tipo son las de
`tablero/plantillas/` (el cuerpo del archivo es el mismo texto que iría al campo
Descripción).

Nace vacío. Si el proyecto pasa a Azure DevOps o a otro tablero, cada archivo se carga con
`cargar-a-azure` y acá queda el histórico.
