# Casos que no son el feliz, y Claude Code o Gemini CLI

De [probar-punta-a-punta](../SKILL.md).

## Casos que no son el feliz

| Si… | Se hace |
|---|---|
| No se encuentra la suite (`python bin/repo-e2e.py` da SIN DATOS) | SIN DATOS: se dice y se frena |
| La guardia frena un comando (`FRENADO por la guardia…`) | Faltan las preguntas: se hacen (paso 1) y se termina el turno. No se escribe la marca para destrabarlo. Única excepción: si la marca venció en medio de una tanda que la persona ya aprobó en este turno (más de 120 minutos), se vuelve a marcar con las mismas respuestas y se sigue, avisándolo |
| El pedido trae un worktree o la rama de un Merge Request sin mergear, del front o del back | Se hacen igual las preguntas del paso 1, con una más: qué front o qué back se usa. Su ruta va por `E2E_RUTA_FRONT` o `E2E_RUTA_BACK` en el comando, sin tocar el `.env`. Sacar un `test.fixme` es escribir pruebas ([[escribir-pruebas-punta-a-punta]]), con su «sí». La corrida no se publica en ninguna tarjeta: no prueba lo mergeado |
| El ambiente desplegado no responde por https | Se dice así, «no responde por https», con el código del error. Se propone local y se espera el «sí» |
| El `.env` trae una URL que no es la del ambiente | Se avisa en la pregunta 2 y se pasan las URLs del ambiente elegido |
| `entorno-local estado` muestra un puerto ocupado que no levantó el script, o `levantadoPorEsteScript` trae algo | Se pregunta si lo prendió la persona a mano o es otra corrida. A mano: se reutiliza. Otra corrida: se espera. Nunca en paralelo |
| `entorno-local levantar` da `ok: false` / `bajar` dice que un puerto sigue ocupado | Se lee el registro, se baja con `bajar` y se avisa: no se corre nada / se avisa cuál; no se mata nada a mano |
| Una sección de la cobertura dice `SIN DATOS` | Se dice qué no se pudo revisar; no es OK |
| Una Tarea no tiene pruebas escritas | «Falta escribir las pruebas», con el aviso y la pregunta del paso 2. Sí: [[escribir-pruebas-punta-a-punta]] y después se corre. No: no se corre ni se comenta. Nunca se escriben sin ese «sí» |
| `evidencia-resumen` da `SIN DATOS` / `ERROR` | La corrida no dejó evidencia: no se publica ni se comenta / se frena y se avisa |
| La corrida no arrancó (`titulo` «No arrancó») | Se comenta sin adjunto (en local, `--sin-adjunto`; fuera de local, el reducido), y no se propone cierre |
| La corrida fue en local | Se deja la evidencia; el cierre no se propone nunca (lo dicen los `motivos`) |
| La corrida fue en el desplegado | Comentario reducido, sin adjunto; completo con adjunto sólo con `--datos-de-prueba`, si la persona pidió esa corrida con datos de prueba. El cierre, si `permitida`, se propone igual |
| `ambienteClave` es `externo`, `sin-ambiente` o `SIN DATOS` | Reducido, sin adjunto, ni con un «sí» ni con `--datos-de-prueba`, y sin propuesta de cierre |
| Una dependencia es un despliegue, aunque tenga Merge Request | Se lista sin proponer nada |
| La búsqueda de la opción d sale con código 1 y `No tests found` / con otro error | No hay pruebas para esa búsqueda: se dice así / la búsqueda dio error (no es «no hay pruebas»); una regla va sin corchetes |
| Se pide publicar una evidencia del desplegado ya generada | Va siempre reducida, sin `--datos-de-prueba` |
| La Definición de terminado de la Tarea de punta a punta no se pudo leer | SIN DATOS: no se propone su cierre |
| El Merge Request de una Tarea de desarrollo no está mergeado | No se propone el cierre de esa Tarea |
| Se corrió desde una rama con el Merge Request de las pruebas sin mergear | La evidencia se deja igual; no se propone el cierre de la Tarea de punta a punta hasta que las pruebas entren |
| `node scripts/evidencia.mjs` sale con 1 | Es un resultado: se lee con `evidencia-resumen` |
| No se puede leer el tablero o GitLab | SIN DATOS: no se escribe nada, y el Merge Request queda SIN DATOS |
| El tablero no permite adjuntar, o la tarjeta está congelada | Sólo el comentario con las cifras; el informe queda en la máquina |
| El adjunto falla / el adjunto salió y el comentario falla | No se postea el comentario / se reintenta sólo el comentario |
| La Tarea es de otra persona | Va aparte en el cierre, con su propia pregunta |
| El pedido menciona un equipo de QA propio, otra herramienta o «las automatizadas de QA» | No corre nada y lo aclara (ver «Barreras» de la skill) |

## En Claude Code y en Gemini CLI

Funciona igual en los dos: todo pasa por la terminal y por los scripts de la suite, y no hay que bajar procesos a
mano. Lo que cambia es la terminal:

| Para | Claude Code | Gemini CLI |
|---|---|---|
| Que no se salteen las preguntas | El hook `PreToolUse` de `.claude/settings.json` (`bin/guardia-punta-a-punta.sh`): sin la marca del paso 4, frena la corrida | ⚠ Sin guardia todavía: depende de seguir la skill |
| Leer el `.env` | `grep` (bash) o `(Select-String …).Line` (PowerShell) | `(Select-String …).Line`: en Windows su terminal es PowerShell |
| Leer la carpeta de evidencias | `evidencia-resumen.mjs` por la terminal | Lo mismo: su herramienta de archivos no lee lo que está en `.gitignore` |
| Pasar variables a una corrida | La sintaxis de bash o la de PowerShell del paso 4, según la terminal | La de PowerShell en Windows |
| Esperar a `entorno-local levantar` (hasta 5 minutos) | Darle a la llamada un tiempo máximo de 6 minutos | Si la terminal corta antes, volver a correr `levantar`: reutiliza lo que ya lanzó |

## Contexto adicional

- Escribir las pruebas de una Tarea que no las tiene: [[escribir-pruebas-punta-a-punta]].
- El comentario, los pendientes y la revisión antes de cerrar: [[comentar-tarea]].
- La tarjeta congelada: [[cambios-en-el-backlog]] §4. El tablero autorizado: [[tablero-autorizado]].
- Las pruebas de desarrollo y las de un equipo de QA propio, los ambientes, qué se publica y el cierre: `DEC-011`. El adjunto en una
  tarjeta congelada: decidido, no (sólo el comentario); sin un ambiente desplegado autorizado se prueba en local y lo decide el dev.
