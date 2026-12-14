---
name: probar-punta-a-punta
description: >-
  Correr las pruebas de punta a punta DE DESARROLLO (Playwright, la suite qa/e2e/) por Tarea del tablero; NO las de un
  equipo de QA con su propia herramienta o repositorio. Lee la evidencia de cada una y, con confirmación, adjunta el
  informe (si el tablero de DEC-006 admite adjuntar) y comenta el resultado en su tarjeta: en el ambiente desplegado,
  salvo una corrida pedida con datos de prueba, y con una corrida externa, sólo un comentario con las cifras. Si
  todas las pruebas de una Tarea pasan EN EL AMBIENTE DESPLEGADO, PROPONE el cierre de esa Tarea y de las de
  desarrollo de las que depende; no cambia el Estado de ninguna. Usar cuando se pida «corré las pruebas de punta a
  punta», «probá la #NNNN de punta a punta», «dejá la evidencia en la tarjeta», «/probar-punta-a-punta», y cuando el
  pedido trae un worktree o la rama de un Merge Request sin mergear (sólo entra como ruta en el comando). Español
  (Argentina), sin PHI.
metadata:
  seccion: desarrollo
---

# Probar de punta a punta

Corre las pruebas de la suite de una o varias Tareas, lee la evidencia que deja cada corrida y lleva el resultado
a cada tarjeta: el informe HTML adjunto (si el tablero lo admite) y un comentario que lo resume. Qué se publica
depende del ambiente (paso 7): en local, el informe y el comentario completo; en el ambiente desplegado (que usa
los datos de la base del ambiente) y con una corrida externa, sólo un comentario reducido, sin adjunto, salvo una
corrida en el desplegado que la persona pidió con datos de prueba. El cierre se propone **sólo con la prueba en el
desplegado** (sin uno autorizado, la evidencia local queda en la tarjeta y el cierre lo decide una persona). Las pruebas nuevas entran a la rama principal por una rama y su Merge Request
([[escribir-pruebas-punta-a-punta]]); esta skill no abre ninguno. Se corren a mano, en local o contra el
ambiente desplegado, sin pipeline: cuando se pide correr las pruebas, se corre lo ya escrito (`DEC-011`).

**Son las pruebas de DESARROLLO, no las de un equipo de QA con pruebas propias** (`DEC-011`). Esta
skill corre y publica **sólo** las de la suite del proyecto, y sólo cuando un dev las pide como tales. **Si el
pedido menciona un equipo de QA, otra herramienta o «las automatizadas de QA», no corre nada** y lo aclara: *«Esas
son las pruebas automatizadas de QA: yo no las corro ni las publico. Corro sólo las de punta a punta de
desarrollo (la suite del proyecto).»* Ante un pedido ambiguo («corré las pruebas», «las end to end»), se pregunta
cuáles antes de hacer nada.

## La suite, en lo mínimo

La carpeta la da `python bin/repo-e2e.py` (`qa/e2e/`, `qa/<app>-e2e/`, o `E2E_PROYECTO`); **todos los comandos de
la suite se corren con ella como directorio de trabajo**, en la misma llamada (`cd "<suite>" && …`; en PowerShell
`Set-Location "<suite>"; …`): desde la raíz del repositorio `node scripts/…` no existe y el `.env` sería otro. Se
usa `node scripts/…` y no `npm run`: la salida queda limpia y anda en PowerShell 5.1.

| Qué | Cómo |
|---|---|
| Correr una Tarea | `node scripts/evidencia.mjs <número>` con el atajo `--rapido`, `--lento` o `--sin-pantalla`: corre las pruebas con `#<número>` en el título y deja su evidencia. Sale con 0 si todo pasó y con 1 si algo falló: **un 1 es un resultado, no un error de la skill** |
| Leer la evidencia | `node scripts/evidencia-resumen.mjs <número> --desde <inicio ISO UTC> [--datos-de-prueba] [--sin-adjunto] [--sin-detalle]`, o `--archivo <nombre.json>`: devuelve un JSON con la evidencia, su `titulo`, la `propuestaDeCierre`, `adjuntarRecomendado`, el `comentarioHtml` y el `comentarioMarkdown` (el mismo comentario, ya escapado, en los dos formatos) y los `candidatos` |
| Levantar back y front | `node scripts/entorno-local.mjs levantar`, `estado` o `bajar`: mira los puertos conectándose y baja **sólo lo que levantó él** |
| Cobertura | `node scripts/cobertura.mjs --json --tareas <lista>`: pruebas y pendientes por Tarea, Tareas sin pruebas, selectores rotos y dudosos, y `estados`. Sin IA; sale siempre con 0 |
| Pruebas sueltas | `node scripts/correr.mjs <atajos> --grep "<selector>"`: deja el informe general, **no la evidencia por Tarea** |
| Ambientes | `AMBIENTE=local` o `desa` (el desplegado). La evidencia dice `ambienteClave`: `local`, `desa` o `externo` (una URL que no es la del ambiente elegido). Las URLs: la de `desa` en `E2E_URL_DESA` del `.env`; la de local sale de los puertos (`E2E_PUERTO_FRONT`, `E2E_PUERTO_BACK`); la lógica, en el `ambientes.ts` de `src/config/` de la suite (en el molde, `qa/plantillas/playwright/src/config/ambientes.ts`) |
| Evidencias | Una carpeta por Tarea con un `.html` (el informe autocontenido) y un `.json` por corrida: `evidencias/<número>/` dentro de la suite (`qa/e2e/evidencias/<número>/`; `E2E_CARPETA_EVIDENCIAS` la cambia), la que declara el `README.md` de la suite. **Se leen sólo por la terminal, con `evidencia-resumen.mjs`**; **nunca se versionan** |

Antes de empezar se leen el `README.md`, el `.env.example` y el de evidencias de la suite. Si contradicen a esta
skill **en lo técnico** (un comando, un campo, una ruta), **ganan ellos** y se avisa. Las barreras de esta skill
y las de [[AGENTS]] **no se pisan nunca**. Si un script de la tabla no está en la suite, es **SIN DATOS**: se
dice y no se lo reemplaza a mano.

## Barreras

- **Leer es libre; escribir, con confirmación.** El tablero y GitLab se leen en sólo lectura. Escribir (el
  adjunto y el comentario) pasa por el GATE de TARJETA CONGELADA, el de TABLERO y el de confirmación de
  [[AGENTS]]: la tarjeta congelada se lee **antes del cierre** (paso 7) y se vuelve a chequear **antes de
  escribir** (paso 8).
- **No cambia el Estado de ninguna tarjeta**, ni la de prueba ni las de desarrollo, y no toca ningún otro campo.
  El cierre lo hace una persona.
- **No inventa.** Las Tareas, asignaciones, estados, dependencias y resultados salen del tablero, de GitLab y de
  `evidencia-resumen.mjs`. Lo que no se pudo leer es **SIN DATOS**, nunca OK.
- **No modifica nada fuera de la corrida:** ni el back ni el front, ni el código ni el `.env` de la suite. Lo que
  la persona elige va sólo en el comando de esa corrida. **El `.env` no se muestra nunca entero.**
- **Una corrida por vez.** Dos corridas a la vez comparten la base y los puertos: nunca en paralelo, ni dentro de
  esta skill ni con otra sesión.
- **Sin ambiente desplegado autorizado, se prueba en local, y lo decide el dev en el momento** (`DEC-011`). Elegido el
  desplegado, la skill verifica con `bin/activo-autorizado.py --url "<E2E_URL_DESA>" --prueba activo` que su URL esté
  en el inventario; si no está configurada, no figura o da SIN DATOS, **no corre contra ese ambiente**: se lo dice al dev, le
  ofrece local y espera su respuesta. Lo respalda la guardia, una red que frena las formas conocidas y no una cerradura (`marcar --ambiente desa` exige ese OK y `revisar` frena una
  corrida con `AMBIENTE=desa`, o `npm run auth:login`, sin esa marca).
- **Tarjetas ajenas:** en una Tarea asignada a otra persona no se escribe nada sin un «sí» puntual para esa persona.
- **Sin PHI.** Fuera de local (cualquier ambiente que no sea `local`, también uno desconocido), la IA del
  diagnóstico y del resumen no se prende sin un «sí» explícito, aunque el `.env` diga otra cosa. Y fuera de
  local las capturas, los videos y lo que la evidencia cite de la pantalla pueden ser datos reales: **en el
  desplegado** va por defecto el comentario reducido, **sin adjunto**; el completo, con el informe, **sólo si la
  persona pidió la corrida con datos de prueba (mockeados), dicho explícitamente al pedirla**. Con una **corrida
  externa o un ambiente desconocido**, siempre el reducido, sin adjunto, **ni con un «sí»**.
- **Las preguntas, en criollo**, entendibles para alguien que no sabe de git ni de Playwright.

## Flujo

1. **Las preguntas, todas juntas** (qué corro, ambiente, pantalla y velocidad, IA, abrir el informe), con la
   recomendación en cada una, y **se termina el turno sin correr nada**. Sin excepciones: también cuando el
   pedido trae un worktree o «quiero verlo». Antes, sin preguntar: las variables permitidas del `.env`, las
   Tareas de la persona y la rama. [references/preguntas-y-lista.md](references/preguntas-y-lista.md)
2. **La lista de Tareas** (según la respuesta 1), con su cobertura: una Tarea sin pruebas va como «Falta
   escribir las pruebas», con su pregunta, y **nunca se escriben sin ese «sí»**. Se muestra la lista antes de
   correr. [references/preguntas-y-lista.md](references/preguntas-y-lista.md)
3. **Chequeo previo:** `node_modules`, el motor de IA, las dependencias del front y, en local,
   `entorno-local.mjs estado`: un puerto ocupado que no levantó el script se pregunta; nunca dos corridas en
   paralelo. [references/preguntas-y-lista.md](references/preguntas-y-lista.md)
4. **Correr:** la marca de la guardia con el ambiente elegido (`bash bin/guardia-punta-a-punta.sh marcar --ambiente local|desa`; el
   desplegado exige el OK del inventario autorizado), la rama y el commit, el
   inicio en UTC, `levantar` si hace falta, `evidencia.mjs` por Tarea **en serie**, `bajar`, y al final siempre
   `guardia-punta-a-punta.sh limpiar`. [references/correr.md](references/correr.md)
5. **Leer las evidencias** con `evidencia-resumen.mjs`: el script decide el comentario por el ambiente y lo que
   devuelve se usa tal cual. [references/evidencia-y-cierre.md](references/evidencia-y-cierre.md)
6. **La propuesta de cierre (no cierra nada):** sólo con una corrida en el desplegado y en verde, de la Tarea de
   punta a punta (si sus pruebas están en la rama principal) y de las de desarrollo con su Merge Request
   mergeado. [references/evidencia-y-cierre.md](references/evidencia-y-cierre.md)
7. **El mensaje de cierre (uno solo)**, y se termina el turno: la tabla de resultados, las advertencias, qué se
   publica según el ambiente, cada comentario como se va a ver, la propuesta de cierre y las Tareas de otra
   persona, aparte. [references/evidencia-y-cierre.md](references/evidencia-y-cierre.md)
8. **Con el «sí», escribir** en el tablero de `DEC-006`: GATE de TARJETA CONGELADA y de TABLERO, adjuntar (sólo
   si el tablero lo admite y el comentario es el completo) y comentar con [[comentar-tarea]]; si el adjunto falla,
   no se comenta. Si el tablero no admite adjuntar, o la tarjeta está congelada, va sólo el comentario con las
   cifras y el informe queda en la máquina. [references/evidencia-y-cierre.md](references/evidencia-y-cierre.md)

También: **publicar una evidencia ya generada**, los **casos que no son el feliz** y la diferencia entre Claude
Code y Gemini CLI: [references/evidencia-y-cierre.md](references/evidencia-y-cierre.md) y
[references/casos-y-herramientas.md](references/casos-y-herramientas.md).

## Contexto adicional

- Escribir las pruebas de una Tarea que no las tiene: [[escribir-pruebas-punta-a-punta]]. Redactar la tarjeta:
  [[redactar-prueba-punta-a-punta]]. La puerta: [[pruebas-punta-a-punta]].
- El tablero autorizado: [[tablero-autorizado]]. La tarjeta congelada: [[cambios-en-el-backlog]] §4.
