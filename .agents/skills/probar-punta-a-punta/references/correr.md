# Correr

Paso 4 de [probar-punta-a-punta](../SKILL.md). Todos los comandos, con la suite como directorio de trabajo.

- **Primero, la marca de la guardia**, con las respuestas del paso 1 y el «sí» de la lista del paso 2, **con el
  ambiente elegido** (desde la raíz del repositorio):
  - local: `bash bin/guardia-punta-a-punta.sh marcar --ambiente local`;
  - el ambiente desplegado: `bash bin/guardia-punta-a-punta.sh marcar --ambiente desa`. Lee la URL de `E2E_URL_DESA` del `.env`
    de la suite y exige el OK de `bin/activo-autorizado.py` (inventario autorizado, pruebas activas, no producción). **Si sale con
    1, 2 o 3, no se escribió la marca y no se corre contra ese ambiente**: se le dice al dev el motivo que imprime y se le ofrece
    local, y decide él (paso 1);
  - una corrida externa: `bash bin/guardia-punta-a-punta.sh marcar --ambiente externo --url <la URL exacta>`, con la misma regla.

  Habilita las corridas de **ese ambiente** (y las locales) por 120 minutos; sin ella, o con una de otro ambiente o de otra URL,
  el hook de `.claude/settings.json` frena `evidencia.mjs`, `correr.mjs`, `npm run auth:login` y el motor: una corrida con
  `AMBIENTE=desa` (en el comando o en el `.env` de la suite) no pasa con una marca de local. **Nunca se escribe sin las respuestas
  de la persona**: escribirla para destrabar un comando frenado es saltear la skill. `npm run auth:login` (abre el navegador
  contra la app) también pasa por esta marca y por esta pregunta de ambiente.
- **La rama y el commit con que se corre**, anotados antes de cada Tarea (cambian si una Tarea se corre desde su
  rama, paso 2): `git branch --show-current` y `git rev-parse HEAD`. Van al cierre y deciden la propuesta de
  cierre (paso 6).
- **El inicio de la corrida se anota en UTC**, con un comando, antes de la primera Tarea:
  - bash: `date -u +%Y-%m-%dT%H:%M:%SZ`
  - PowerShell: `(Get-Date).ToUniversalTime().ToString('o')`

  El valor que devuelve se copia **literal** en el `--desde` del paso 5 (por ejemplo, `--desde
  2026-01-15T13:00:00Z`), **nunca por una variable de la terminal**: cada llamada a la terminal es un proceso
  nuevo y la variable llegaría vacía.
- **Back y front, en local:**
  - **Con una sola corrida** (una Tarea, sin pruebas generales) y sin `E2E_BASE_URL`, no se levanta nada: el motor
    los levanta y los baja solo. Salvo que se reutilice algo que el script tenía anotado (paso 3): ahí va
    `levantar` y, al final, `bajar`.
  - **Con más de una corrida** (varias Tareas, o una más las generales), o si se pasa `E2E_BASE_URL`:
    `node scripts/entorno-local.mjs levantar`, **una vez**, antes de la primera. Si el `.env` trae `E2E_BASE_URL`
    o `E2E_API_URL`, va con las URLs locales en la misma llamada (lo que levanta las hereda):
    - bash: `E2E_BASE_URL=http://localhost:5173 E2E_API_URL=http://localhost:8080 node scripts/entorno-local.mjs levantar`
    - PowerShell: `$env:E2E_BASE_URL='http://localhost:5173'; $env:E2E_API_URL='http://localhost:8080'; node scripts/entorno-local.mjs levantar`

    (Los puertos son los de ejemplo; valen `E2E_PUERTO_FRONT` y `E2E_PUERTO_BACK` del `.env` de la suite. `levantar` sólo lanza las piezas que tienen `E2E_COMANDO_BACK` o `E2E_COMANDO_FRONT` en ese `.env`: sin ninguno da SIN DATOS.)
    Espera hasta 5 minutos (`E2E_ESPERA_BACK_S`) a que respondan y devuelve `ok`: la llamada necesita ese margen. **Si la terminal la
    corta antes, se vuelve a correr `levantar`**: el proceso ya quedó anotado y se reutiliza. Con `ok: false`, se
    lee el registro que indica, se baja con `bajar` y se avisa: no se corre ninguna Tarea.
- `node scripts/evidencia.mjs <número>` por cada Tarea, con las variables y los atajos del paso 1, **en serie y
  nunca en paralelo**, porque usan la misma base. Cómo se pasan las variables depende de la terminal:
  - bash: `AMBIENTE=local E2E_IA=claude E2E_IA_RESUMEN=1 E2E_IA_FUERA_DE_LOCAL=0 E2E_ABRIR_INFORME=1 E2E_SIN_PANTALLA=0 node scripts/evidencia.mjs <número> --lento`
  - PowerShell: `$env:AMBIENTE='local'; $env:E2E_IA='claude'; $env:E2E_IA_RESUMEN='1'; $env:E2E_IA_FUERA_DE_LOCAL='0'; $env:E2E_ABRIR_INFORME='1'; $env:E2E_SIN_PANTALLA='0'; node scripts/evidencia.mjs <número> --lento`

  En PowerShell las variables quedan en esa terminal: cada corrida va en una llamada nueva.
- **Si se eligió «todas»:** además, una corrida de las generales (`node scripts/correr.mjs <atajos> --grep-invert
  "#[0-9]"`, con los mismos atajos y variables), que se reporta aparte y no va a ninguna tarjeta. Su resultado
  sale del código de salida de `correr.mjs` (0 o 1) y del informe general que deja en `resultados/informes/`.
- Se avisa cuándo arranca y cuándo termina cada Tarea, con su resultado.
- **Al terminar**, si se usó `levantar`: `node scripts/entorno-local.mjs bajar`. Baja sólo lo que lanzó este
  script, después de verificar que el proceso anotado sigue siendo el mismo, y confirma que los puertos se
  liberaron. Después, `estado`. Si `bajar` dice `el puerto sigue ocupado`, se avisa cuál: **no se mata ningún
  proceso a mano**.
- **Al final, siempre** (también si la corrida se cortó o algo falló): `bash bin/guardia-punta-a-punta.sh
  limpiar`. La próxima corrida vuelve a pasar por las preguntas.
