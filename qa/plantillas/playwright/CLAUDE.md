@AGENTS.md

## Modelos por tipo de trabajo (Claude Code)

La tabla de modelos y esfuerzos es la del `CLAUDE.md` de la raíz del repositorio (default del equipo): escribir o correr
pruebas es trabajo de un worker en su rama; revisarlas, de un sub-agente con contexto limpio. Si esta carpeta vive en su
propio repositorio, se copia esa tabla acá y se actualiza cuando cambie allá.

- Antes de lanzar un sub-agente, worker o workflow, decir en una línea el tipo de trabajo y el modelo y esfuerzo.
- Para cambiarlo en tu sesión: `/model`, `/effort` o tu `.claude/settings.local.json` (no se versiona). La IA respeta lo
  que elegiste: no te cambia el modelo ni insiste.
