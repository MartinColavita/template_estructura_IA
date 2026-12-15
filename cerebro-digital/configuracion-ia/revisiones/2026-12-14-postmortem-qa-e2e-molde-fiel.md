---
id: 2026-12-14-postmortem-qa-e2e-molde-fiel
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: molde de pruebas de punta a punta, copia fiel del origen y sin negocio (M-108, fases 2 a 4)"
description: Cierre del lote M-108 (fases 2 a 4): el molde simplificado de la fase 1 se reemplaza por una copia fiel de la suite de Playwright de un proyecto real, sin su negocio (instalado y corrido de verdad), más las 4 skills de punta a punta y sus piezas de bin/ que hizo otro worker, integradas y con las costuras cerradas; dos rondas de auditoría independiente, y al cierre lo mejor del molde de la fase 1 portado a la copia fiel.
tags: [revisiones, postmortem, M-108, qa, playwright]
mejoras: [M-108]
last_updated: 2026-12-14
author: "equipo"
---

# Postmortem — molde de pruebas de punta a punta, copia fiel (fases 2 a 4)

> Escrito al cerrar el lote, con lo que pasó. Premortem del mismo tema: `2026-12-14-premortem-qa-e2e-molde-fiel.md`.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-108 | Reemplazar el molde de la fase 1 por una copia fiel de la suite de origen, sin negocio: misma estructura, mismos comandos, mismo informe, con IA, entorno local, cobertura, MANUAL y reglas de escribir pruebas; adaptar `armar-suite-e2e.py`, `armar-e2e.py` y sus pruebas | Molde de 42 archivos (la fase 1 tenía 23), con los 14 `npm run` del origen. Grep de los términos del negocio y del cliente sobre `qa/`: 0 coincidencias. Instalado de verdad en `borrador/prueba-molde/`: `npm install`, `npm run tipos` sin errores, `npm run listar` (2 pruebas del molde), `humo` en verde con el navegador visible y sin pantalla, informe en `resultados/informes/<fecha>/index.html` y `ultimo.html`, `npm run evidencia -- 12` (HTML + JSON), `npm run cobertura` (con un front de mentira: selectores, pantallas e identificadores), `entorno-local` (levantar, estado y bajar, sólo lo que levantó), webServer con el back y el front del `.env`, y una corrida con el diagnóstico y el resumen de Claude haiku (8 s). El CSS y el visor de capturas del informe son idénticos byte a byte a los de un informe del origen. `probar-armar-suite-e2e`: 29 casos (eran 25). `probar-armar-e2e`: 23 (eran 17). `probar-cobertura-e2e`: 8 (eran 6). `verificar-skills` en OK | aplicada 2026-12-14 (fases 2 a 4) · auditada (HALLAZGO, corregidos; ver «Auditorías hechas») |
| M-108 (parte de las skills, otro worker) | Cuatro skills (`pruebas-punta-a-punta`, `redactar-`, `escribir-` y `probar-punta-a-punta`) sin el negocio ni el tablero de un proveedor, con su guardia, `repo-e2e.py`, el modo de punta a punta de `auditar-tarea.py`, `verificar-datos-de-prueba.py`, el renglón de `lote.py`, la plantilla, el checklist, la ficha de datos de prueba y `DEC-011` en ⚠ | 43 skills en total; `verificar-skills` OK (151 `SKILL.md`, 0 hallazgos), `puerta-skills --verificar` OK; `probar-guardia` 56 casos, `probar-auditar-punta-a-punta` 38, `probar-repo-e2e`, `probar-verificar-datos-de-prueba`, `probar-lote` 131 y las demás de `bin/` en OK; grep de negocio sobre lo agregado: 0 coincidencias. Sin ninguna corrida real de la suite (el molde todavía no existía en su rama) | misma fila (una sola) |

## Qué se descartó y por qué

- **Poner el `#<id>` de la Historia en el `describe`, como hacía el esqueleto de la fase 1.** Se descartó: la cobertura, la evidencia y el reporter del origen cuentan como Tarea cada `#<número>` de un título, así que la Historia 7 se habría contado como la Tarea 7. La Historia va en un comentario sobre cada test (lo que ya leía `bin/cobertura-e2e.py`) y la Tarea en el `describe`.
- **Copiar `skills/`, `scripts/sincronizar-skills.mjs`, `scripts/pre-commit.mjs` y `.githooks/`.** Existían porque la suite del origen es un repositorio aparte: en el template la suite vive en `qa/e2e/`, las skills están en `cerebro-digital/configuracion-ia/skills/` y los hooks son los del repositorio.
- **Mantener `levantar-back.mjs` con Maven y Quarkus.** Es de un stack y arma un `pom` aparte para esquivar un problema de ese back: quedó genérico (corre el comando del `.env`) y la receta de Maven va como ejemplo en el README.
- **Copiar `.npmrc` con el registro interno, `renovate.json` y `package-lock.json`.** Son del cliente o los genera la instalación. Queda `.npmrc` con `save-exact=true`.
- **Que un script del molde publique en el tablero.** `evidencia-resumen.mjs` arma el comentario en HTML y en Markdown (para el formato que muestre el tablero de `DEC-006`) y no escribe: publicar es de las skills, con su «sí».
- **Mantener Edge como navegador por defecto, como en el origen.** Se descartó: no está en todas las máquinas ni en todos los sistemas. El default pasó a `chromium`, el que baja `npx playwright install chromium`; Edge y Chrome quedan por `E2E_CANAL`.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| El renombre de dos identificadores internos del informe (el grep de términos del negocio los encontraba por su raíz) dejó una referencia sin cambiar y `npm run tipos` dio un error | Se cambió con una búsqueda de texto en cada archivo, sin compilar después | Se compiló en la instalación real y el error apareció antes del commit: `npm run tipos` es parte de la salida del lote |
| Un `\f` de una ruta de Windows (`..\..\front`) dentro de un texto de Python quedó como un salto de página dentro del `MANUAL.html` | El texto del script no era crudo | Se buscó el carácter en el archivo generado y se corrigió; el control de caracteres de control del hook lo habría frenado igual |
| Una variable del origen coincidía con el grep porque contiene, en medio de un nombre común, una subcadena corta del nombre del cliente | El término del cliente es una subcadena de palabras comunes | Se renombró a `conDatosPrueba`: el grep da 0 y no se tapó con una excepción |
| `npm run cobertura` marcó un selector roto («…») que no existía | La expresión que busca `locator('#…')` leyó un comentario del Page Object de ejemplo | Se reescribió el comentario sin esa forma; los comentarios del ejemplo no llevan literales de selector |
| La lista de exclusión de `armar-suite-e2e.py` incluía `evidencias`, y con la copia fiel esa carpeta trae un `README.md` que sí es del molde | La lista de la fase 1 asumía que `evidencias/` sólo tenía lo que deja una corrida | `de_corrida()`: de `evidencias/` sólo se copia su README, con casos propios; `.back-local` y los `.html` también entran en la lista y en la revisión |
| El README y el MANUAL nombraban el valor alternativo del atributo de `DEC-003` con su nombre propio, que se leía como un atributo fijo del cliente | Se describió el valor alternativo con su nombre en vez de decir que lo fija `DEC-003` | En el molde se habla de «el atributo de identificación (`data-testid` por defecto)»; el nombre alternativo queda sólo en `bin/` y en `DEC-003` |

## Lo que dejó la integración de las dos partes

Se juntaron en una rama dos trabajos hechos en paralelo desde `eedb59e`, sin conflictos de texto; las costuras estaban en los supuestos de cada lado:

| Costura | Qué pasaba | Cómo se cerró |
|---|---|---|
| Carpeta de la evidencia | Las skills decían `borrador/e2e/<Tarea>/` (el diseño de la fase 1); el molde fiel la deja en `evidencias/<Tarea>/` de la suite, ignorada por git | Las skills y los documentos dicen `qa/e2e/evidencias/<Tarea>/` (`E2E_CARPETA_EVIDENCIAS`) |
| Estructura de la suite | `automatizar-e2e` seguía nombrando `objetos/` y `datos/` | Ahora `src/paginas/`, `src/datos/` y `src/soporte/` |
| Formato del comentario | Las skills sólo conocían `comentarioHtml` | Usan `comentarioHtml` o `comentarioMarkdown`, el que muestre el tablero de `DEC-006` |
| `E2E_PROYECTO` | Significaba la ruta de la suite para `repo-e2e.py` y la guardia, y también el nombre de la aplicación del informe en el molde | El del molde pasó a `E2E_NOMBRE_APP`; `E2E_PROYECTO` queda sólo como la ruta de un repositorio propio de QA |
| Datos de ejemplo | Los del molde (`EJ-0001`…) no estaban en la ficha, y `verificar-datos-de-prueba.py` daba HALLAZGO en un proyecto recién armado | Los datos de ejemplo son los de la ficha del molde (`CLI-001`, `CLI-002`, `CLI-099`, `PRO-001` —al cierre, `RES-001`—, `CB-001`); da OK, con un caso en `probar-armar-suite-e2e.py` |
| Traza y motivo del `test.fixme` | El informe toma como motivo todo el `//` pegado arriba del test: la traza de la Historia, pegada, se habría leído como parte del motivo | En un `test.fixme` la traza va antes y separada por una línea en blanco (ya estaba así en el ejemplo del molde; ahora lo dice `escribir-pruebas-punta-a-punta`) |

**La guardia frenó la verificación del molde.** Ya integrado el hook de `probar-punta-a-punta`, `npx playwright test` y `npm run evidencia` en la carpeta de prueba (`borrador/prueba-molde/`) salieron con «FRENADO por la guardia de las pruebas de punta a punta»: toda corrida de una suite exige la marca que escribe la skill con las cinco respuestas de la persona, y la guardia dice que no se escribe para destrabar. Quien verificaba no la escribió ni buscó otra forma de lanzar Playwright: preguntó a quien coordina, que contestó con la autorización del dueño de la verificación (ambiente local, sin pantalla, IA apagada, sin abrir el informe, la Tarea 12, servidor local trivial, sólo esa carpeta, sin publicar nada). Con esa respuesta se corrió `bash bin/guardia-punta-a-punta.sh marcar`, se corrió el humo y la evidencia (ambas en verde) y se borró la marca con `limpiar` (`estado`: «sin marca vigente»). Ese freno era el de la guardia de entonces, que frenaba cualquier Playwright. Desde `5ee78a0` sólo frena una corrida de la suite (el comando o la carpeta son `qa/e2e`, `qa/<app>-e2e` o `E2E_PROYECTO`): una copia del molde fuera de `qa/` ya no se frena, y una corrida dentro de la suite sigue necesitando la marca, con respuestas de una persona, que se borra al terminar. `--list`, `npm run tipos` y los scripts que no corren Playwright no se frenan.

Del lado de las skills, el proceso dejó tres cosas más: descripciones de tres skills pasaban de 1024 caracteres (se acortaron), la sonda de referencias marcó tres rutas (se reescribieron) y `probar-arrancar-proyecto` falla con archivos nuevos sin commitear (se corre después de commitear).

## Qué se aprendió

- Una copia fiel se hace copiando archivo por archivo y cambiando sólo lo que nombra al negocio; reescribir «con las mismas ideas» (la fase 1) dejó un informe de 134 líneas contra las 732 del origen. Comparar el HTML generado contra uno del origen (CSS y visor idénticos) es la prueba de que no se perdió función.
- Dos trazas sólo conviven si una vive en los títulos y la otra en los comentarios; la prueba que cruza `armar-e2e.py`, `cobertura.mjs` y `cobertura-e2e.py` es la que lo garantiza.
- Dos trabajos en paralelo sobre un mismo contrato (rutas, variables, formatos) se integran sin conflictos de texto y con costuras de significado: conviene listar el contrato que cada lado asume y confirmarlo contra el código del otro, no sólo juntar las ramas.
- Un grep de términos del negocio que usa subcadenas cortas encuentra nombres comunes: conviene correrlo seguido durante la copia, no sólo al final.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Que un script haga cumplir el inventario de ambientes antes de correr contra uno que no es de esta máquina. La fase 3 está hecha e integrada (`58a7ed5`, desde `m108-skills-e2e`): publicar la evidencia en el tablero con su «sí» (G4) es de `probar-punta-a-punta` (`evidencia-resumen.mjs` arma el comentario y no escribe; escribe la skill con los GATEs del tablero), y las skills de referencia existen. Pero el inventario (`bin/activo-autorizado.py`) es **sólo una regla de la skill** (pregunta 2 de `probar-punta-a-punta`, `references/preguntas-y-lista.md`): ningún script lo llama, ni la guardia ni el molde | M-108 | La guardia mira si se contestaron las preguntas, no contra qué ambiente se corre; sumarlo es una mejora aparte |
| Las recetas de Maven y de .NET del README, la prueba con Chrome (`E2E_CANAL=chrome`) y `npm run informe` en Linux o Mac | M-108 | Sólo se probó Node y en Windows. Edge (`E2E_CANAL=msedge`) se probó en la fase 1 y, al cierre, en la copia fiel (humo y login, ver «Lo que se sumó al cierre»); Chrome, nunca. Las recetas van como ejemplos «sin probar acá» |
| Medir el ruteo de la puerta con el modelo (`puerta-skills.py --probar-modelo`) y ampliar el corpus de frases de las 4 skills | M-108 | Gasta cuota; no se midió |
| Ninguna corrida de las skills de punta a punta contra la suite real: la guardia se probó con comandos simulados y el hook, con un JSON a mano (y frenó de verdad la verificación del molde, ver arriba); los scripts del molde sí se corrieron, con una marca autorizada | M-108 | Requieren una sesión de la IA con un tablero; fuera de este lote |
| Auditar una Tarea de punta a punta en un tablero que muestra Markdown: `auditar-tarea.py` lee HTML (`<h3>`) | M-108 | Fuera de alcance |
| Decidir las dos filas de `DEC-011` que siguen con ⚠: adjuntar la evidencia en una tarjeta congelada, y en la tarjeta de la prueba, si una Tarea cubre varias Historias de la misma Feature (a confirmar por el dueño) y si lleva además un vínculo directo con la Feature; el resto de `DEC-011` quedó decidido el 2026-12-14 (ver «Informe idéntico al origen y DEC-011») | M-108 | El adjunto choca con el GATE de TARJETA CONGELADA de `AGENTS.md`: es un cambio del ecosistema que aprueba el dueño; el vínculo directo, el origen no lo fija |
| Pruebas de escritorio y móvil | M-108 | Fuera del molde de Playwright |

## Lo que se sumó al cierre: lo mejor del molde de la fase 1

Antes de cerrar se comparó, función por función, el molde de la fase 1 (`29b22cb`) con la copia fiel. La base siguió
siendo la copia fiel; de la fase 1 se portó sólo lo genérico que agregaba algo:

| Función | Fase 1 | Copia fiel | Qué se hizo |
|---|---|---|---|
| `E2E_CANAL` | En minúsculas | Tal cual se escribía (`MSEdge` fallaba) | **Portado**: en minúsculas |
| Corrida EXTERNA en el informe | Franja roja: «los datos pueden ser reales» | Con el mismo amarillo que LOCAL | **Portado**: estilo propio en rojo, con el aviso de que los datos pueden ser reales y que el informe no se comparte ni se adjunta. **Revertido el mismo día** por el pedido del dueño de un informe tal cual el del origen (ver «Informe idéntico al origen y DEC-011») |
| `E2E_AUTH_MARCA` | Obligatoria | Opcional («alcanza con volver al origen de la app») | **Portado, comprobado antes**: con un servidor local en `127.0.0.1` que redirige al proveedor desde el navegador (como una aplicación de una sola página con una librería OIDC), sin la marca el setup dio verde en 0,6 s y guardó una sesión **sin ninguna cookie**, que se habría reutilizado 8 horas; con la marca esperó el regreso y guardó la cookie. Ahora el setup frena sin la marca |
| Nombres del login (`manual`/`automatico`) | Genéricos | `oidc-manual`/`oidc-usuario`, con el mismo código | **No se renombró** (las skills, el MANUAL y `qa/README.md` usan `oidc-*`); el README, el `.env.example`, el MANUAL y `automatizar-e2e` aclaran que sirven para cualquier login web |
| Servidores por variables (`E2E_SERVIDOR_*`) | Uno genérico | `E2E_COMANDO_*`, `E2E_RUTA_*`, salud, la URL del back para el front, variables por pieza y `entorno-local` | No se trajo: la copia fiel hace más, y dos formas de lo mismo confunden |
| Evidencia | `borrador/e2e/<id>/`, por Historia | `qa/e2e/evidencias/<Tarea>/` | No se trajo: las skills y la guardia usan la de la copia fiel |
| Velocidad, atajos, `opciones-corrida.mjs`, `armar-suite-e2e.py` | — | Iguales o más completos | Nada que traer |
| `npm run test:sin-pantalla` | Existía | No | No se trajo: es `node scripts/correr.mjs --sin-pantalla`, que es lo que usan las skills |

Además, el dato de ejemplo `PRO-001` y su carga base venían, palabra por palabra, de la plantilla de Tarea de punta a
punta del proyecto del cliente, y los dos sustantivos que usaban son términos de su negocio (la suite e2e de origen no
los nombra; su Cerebro, sí). Pasó a `RES-001` («responsable ficticio», una reserva libre el lunes a
las 10:00) en el molde (`RESPONSABLE_DE_PRUEBA`), la ficha de datos de prueba, la plantilla, `tabla-de-completitud.md`
y los textos de `bin/`.

**Cómo se verificó** (en una copia en `%TEMP%` con `npm install` del registro público, contra un servidor trivial en
`127.0.0.1`, sin pantalla, IA apagada, sin abrir el informe; el servidor se apagó al terminar): `tsc --noEmit` sin
errores, `playwright test --list` (2 pruebas), el login sin marca frena con su mensaje y no deja sesión, con marca
guarda la cookie, el humo con `E2E_CANAL=MSEdge` en verde (el informe dice «Microsoft Edge» y franja LOCAL), y con
`E2E_API_URL` a otra dirección (que no se contacta) el informe sale con la franja EXTERNO en rojo y la IA apagada.
La corrida contra esa copia no la frena la guardia (no es una suite: está fuera de `qa/`). Un comando largo con
varias comillas la hizo frenar una vez: fue un **falso positivo** (con comillas que no cerraba, la guardia miraba el
texto entero sin fijarse en la carpeta, `--list` ni las comillas) y se volvió a correr partido en comandos simples.
Lo marcó la auditoría del cierre y está corregido (ver «Auditorías hechas»).

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| M-108 fases 2 a 4: el molde fiel, las 4 skills y sus piezas de `bin/`, y la integración, sobre `dffeced` | Otro agente (Sonnet 5.5, esfuerzo alto), contexto limpio, sólo lectura. La parte de las skills la había hecho un solo agente, sin auditoría independiente | HALLAZGO: 5 medios y 5 bajos (sin fuga de negocio ni del tablero de un proveedor; los verificadores en OK) | Los diez se corrigieron en `5ee78a0` (tabla de abajo) |
| La corrección de esos diez hallazgos, sobre `HEAD` de las correcciones (`6f29cec`): segunda ronda | Otro agente nuevo (Sonnet 5.5, esfuerzo alto), contexto limpio, sólo lectura | HALLAZGO: ocho resueltos, el 4 y el 6 parciales, y en total 1 medio y 5 bajos pendientes; sin negocio agregado | Los seis se corrigieron en `8e6504b` (tabla de abajo) |
| La corrección de esa última ronda (`8e6504b`) | La cubrió la auditoría del cierre (fila de abajo), sobre `61343c6` | Incluida en el veredicto de esa auditoría | — |
| Lo que se sumó al cierre (lo mejor de la fase 1 y `RES-001`), sobre `61343c6` | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 1 medio y 4 bajos | Corregidos en `0b8cf37` (tabla de abajo) |
| La corrección de esos cinco (`0b8cf37`): re-verificación | Otro agente, contexto limpio, sólo lectura | HALLAZGO: los cinco en OK; el arreglo de la guardia abrió dos agujeros bajos que antes frenaba: `cd qa\e2e && echo "a \"b" && npx playwright test` pasaba (al releer como bash, la `\` de la ruta de Windows se comía y quedaba `qae2e`) y `cd qa/e2e && echo don't --list && npx playwright test` pasaba (en la reserva, `--list` se buscaba en todo el comando) | Corregidos en `af8717f`: antes de releer como bash, la barra que no escapa una comilla ni otra barra pasa a `/`; en la reserva, `--list` cuenta sólo en el tramo de la corrida. `probar-guardia-punta-a-punta` pasó de 217 a 226 casos; los nuevos fallan 6 contra `0b8cf37` |
| La segunda corrección (`af8717f`): segunda re-verificación | El mismo agente independiente, contexto limpio, sólo lectura | OK: los dos agujeros frenan de nuevo; sus 27 casos y 22 nuevos (rutas con `\` mezcladas con `\"`, `--list` detrás de una tubería, `;` y `&&`) sin fallas; `probar-guardia-punta-a-punta` 226, `verificar-revisiones` y `verificar-staged --todo` en OK | — |

### La auditoría del cierre: qué se hizo

| # | Hallazgo | Qué se hizo (archivo y prueba) |
|---|---|---|
| 1 (medio) | Con comillas que no cerraban (un `\"` de bash, un `don't`), la guardia miraba el texto entero con una expresión, sin carpeta, `--list` ni comillas: frenaba un `git commit -m` que nombraba una corrida, o un Playwright en una carpeta de `%TEMP%` | `bin/guardia-punta-a-punta.py`: reintenta la lectura con la barra invertida como en bash; si ni así cierran, mira el texto sólo si el comando o la carpeta son la suite y sin `--list` (límite nombrado en el encabezado y en `bin/README.md`). Fue el freno de esta verificación del cierre |
| 2 (bajo) | Un `qa/e2e` en cualquier parte del comando volvía suite a todos sus tramos (`cd front && npm test && git commit -m "toca qa/e2e"`) | La suite se busca tramo por tramo, en el tramo o en la carpeta que dejaron los `cd`; el comando de `--command` hereda esa carpeta. `probar-guardia-punta-a-punta` pasó de 202 a 217 casos (los 15 nuevos fallan 10 con la guardia anterior) |
| 3 (bajo) | Un comentario de `src/informe/resumen.ts` traía tal cual un ejemplo del origen con un término de su negocio | Ejemplo neutro («Buscar el registro»); se repasaron los comentarios del molde idénticos a los del origen y no quedó otro |
| 4 (bajo) | La sonda de referencias del Doctor no resolvía dos rutas: `src/config/ambientes.ts` (`probar-punta-a-punta`) y `.claude/settings.json` (`escribir-pruebas-punta-a-punta`, la lee sin el punto) | Las dos skills las citan de forma que resuelven o no son rutas; la sonda pasó de 4 rutas sin resolver a 2, las dos de antes de M-108 (`consultar-backlog`, `portafolio`) |
| 5 (bajo) | El postmortem decía que la guardia alcanzaba a las verificaciones del molde (viejo desde `5ee78a0`) y contaba el freno por comillas como normal; `oidc.setup.ts` nombraba `.auth/sesion.json` | El párrafo dice qué frena hoy; el freno, anotado como falso positivo corregido; el comentario dice `sesion-<ambiente>.json` |

### Los hallazgos de la auditoría y qué se hizo

| # | Hallazgo | Qué se hizo (archivo y prueba) |
|---|---|---|
| 1 (medio) | La guardia frenaba un `playwright test` o un `scripts/correr.mjs` de cualquier proyecto, y se esquivaba con `npm --prefix qa/e2e test` | `bin/guardia-punta-a-punta.py`: toda corrida exige que el comando o la carpeta de trabajo sean la suite, y `--prefix`, `--dir`, `-C` y `--cwd` mandan; también `pnpm`, `yarn` y `corepack`. `bin/probar-guardia-punta-a-punta.py` pasó de 56 a 157 casos (frena dentro de la suite y con prefijo; deja pasar Playwright de otro proyecto). `INSTALACION.md` y `bin/README.md` dicen lo mismo |
| 2 (medio) | El `MANUAL.html`, copiado del origen, decía que adjuntar «se permite aunque la tarjeta esté congelada» y que fuera de local «vos decidís si va a la tarjeta» | Reescrito con la regla del template (fuera de local, reducido y sin adjunto; externo, nunca; congelada, sólo comentario); la misma regla en `evidencias/README.md` |
| 3 (medio) | El filtro de variables que no llegan al CLI de IA no cubría `E2E_BACK_ENV_*` ni `E2E_FRONT_ENV_*`, que el `.env.example` sugiere usar para la URL de una base | `src/informe/diagnostico-ia.ts`: se suman esas dos y cualquier `E2E_…` con clave, contraseña, secreto o token (`E2E_AUTH` y sus ajustes pasan: no son secretos); el README dice exactamente qué se filtra |
| 4 (medio) | El criterio único de la Tarea de punta a punta y su plantilla estaban atados a campos de un tablero de un proveedor (Actividad, Esfuerzo original, `Predecessor`, `Related`) | Criterio neutro: título «Prueba de punta a punta: ‹flujo›» y etiqueta `punta-a-punta` (`Actividad = Testing` sólo en un tablero que la declara); `bin/auditoria/tarea.py`, `bin/auditar-tarea.py` (`--etiquetas`), `bin/lote.py` (`--etiquetas`), la plantilla, el checklist, las skills y `tablero-autorizado.md` (filas nuevas por tablero: señal, «depende de», «relacionada con»). `probar-auditar-punta-a-punta` pasó de 38 a 40 casos y `probar-lote` de 131 a 132 |
| 5 (medio) | `escribir-pruebas-punta-a-punta` manda actualizar «Tarjetas que cubre» y «Pendientes» del README de la suite, y el del molde no los tenía | El README del molde suma «Tarjetas que cubre» y «Pendientes» de la suite, y deja los del molde en «Sobre este molde» |
| 6 (bajo) | Dos referencias mandaban correr la suite sin decir cómo se pasa la guardia | `auditoria-y-cierre.md` y `playwright.md` dicen que toda corrida entra por la tanda de preguntas de `probar-punta-a-punta`, que escribe la marca |
| 7 (bajo) | Al `MANUAL.html` le faltaban «Pedidos frecuentes» y la viñeta de las pruebas de QA ajenas | Restauradas, sin ejemplos del negocio |
| 8 (bajo) | `qa/e2e/.env.local` no estaba ignorado | `.gitignore`: `qa/**/.env.*` y `!qa/**/.env.example`; verificado con `git check-ignore` (`.env`, `.env.local` y `.env.desa` ignorados; `.env.example` y `evidencias/README.md` no) |
| 9 (bajo) | El sondeo de salud por https aceptaba cualquier certificado | `scripts/entorno-local.mjs`: sólo en `localhost`, `127.0.0.1` y `::1` |
| 10 (bajo) | Los cambios frente al origen no estaban en un solo lugar | «Cambios respecto del origen» en el README del molde |
| Menores | Un comentario de `playwright.config.ts` fuera de lugar; `INFORME-ESQUELETO.html` cita un `.ps1` de la guardia que no existe | El comentario, movido. El informe lo arma `bin/generar-informe.py`, que lista por nombre toda pareja `.sh` y `.ps1` de `bin/` y la guardia sólo tiene `.sh`: viene de `develop`, no se tocó el generador |

### La segunda ronda: qué quedaba y qué se hizo

| # | Hallazgo | Qué se hizo (archivo y prueba) |
|---|---|---|
| 1 (medio) | El checklist de cierre de la carga seguía con el criterio viejo (`--actividad <Actividad>`) | `cargar-a-azure/references/checklist-de-cierre.md` y el docstring de `tarea.py` pasan a `--etiquetas punta-a-punta`; se buscó en todo el árbol (`git grep -- "--actividad"` y la Actividad `Testing`): sólo quedan los usos que aceptan la Actividad como alternativa y sus casos |
| 2 (parcial del 6) | La tabla «Correr» de `escribir-pruebas-punta-a-punta` y el README del molde no decían que la corrida pasa por la guardia | Las dos lo dicen, con cómo se destraba (contestando la tanda de preguntas de `probar-punta-a-punta`, no escribiendo la marca a mano) |
| 3 (bajo) | La guardia dejaba pasar `cd qa && cd e2e && npx playwright test`, `npm exec`, `npm -w`, `npx -p` y el binario `node_modules/.bin/playwright` | `bin/guardia-punta-a-punta.py` sigue los `cd` encadenados y reconoce esas formas; `probar-guardia-punta-a-punta` pasó de 157 a 202 casos. Lo que no cubre (scripts propios, `cd` con variable o subshell, `--filter` y nombres de paquete) está como «límites conocidos» en el encabezado del script y en `bin/README.md` |
| 4 (bajo, parcial) | El código aceptaba `Actividad = Testing` siempre y la plantilla decía que sin la declaración del tablero no contaba | La plantilla dice lo que hace el código: el script acepta esa forma si se la pasan, y las skills sólo la pasan si el tablero la declara |
| 5 (bajo) | `tablero-autorizado.md` sumó `Predecessor`, `Related` y `Actividad = Testing` en la columna del tablero de un proveedor | Las tres celdas quedan como «⚠ según el tablero»; no se tocó lo que la ficha ya traía |
| 6 (bajo) | `lote.py` partía por caracteres unas etiquetas escritas como texto en un `items.json` a mano | `_lista_de_etiquetas` normaliza al leer y en los dos usos; `probar-lote` pasó de 132 a 135 casos |


## Informe idéntico al origen y DEC-011

Pedido del dueño del 2026-12-14, en dos partes, hecho después de la última re-verificación: que el informe HTML del
molde sea **tal cual** el del proyecto de origen (cambiando sólo lo que nombra al negocio) y que `DEC-011` diga la
decisión real, no «⚠ a confirmar». Commits `d542327` (informe) y `4a79499` (`DEC-011` y su alineación); las
correcciones de la auditoría independiente, en `ab807f4`.

### El informe, archivo por archivo

Se compararon los 7 archivos de `src/informe/` y lo que los usa (`playwright.config.ts`, `scripts/evidencia.mjs` y
`scripts/evidencia-resumen.mjs`) contra el origen. Clases: **a**, neutralizar el negocio (se queda); **b**, cualquier
otra diferencia en el informe (vuelve al origen); **c**, agregado del molde fuera del informe, que con su valor por
defecto no lo cambia (se queda, declarado); **s**, agregado de seguridad (se queda).

| Archivo | Diferencia | Clase | Qué se hizo |
|---|---|---|---|
| `plantilla.ts` | La franja EXTERNO con estilo propio en rojo y el aviso «los datos pueden ser reales: no se comparte ni se adjunta» (se había portado de la fase 1) | b | **Vuelve al origen**: EXTERNO se pinta como LOCAL (ámbar), con el texto del origen. No es un bug que deje un informe engañoso: la franja dice EXTERNO en grande y explica que es una corrida contra una URL externa, que no son los datos de prueba ni la prueba formal y que la IA queda apagada; y lo que el aviso rojo pedía (no adjuntar) lo hace cumplir `evidencia-resumen.mjs` (externo: reducido y sin adjunto, ni con un «sí») |
| `plantilla.ts` | La franja LOCAL nombraba la base en memoria y los datos del negocio; el pie, el nombre de la suite del origen | a | Se quedan («con datos de prueba»; «la suite de pruebas de punta a punta») |
| `informe-reporter.ts` | El filtro del log del back sumaba `FATAL` | b | **Vuelve al origen** (sin `FATAL`) |
| `informe-reporter.ts` | El filtro del log buscaba las líneas de pila del paquete del cliente | a | Se queda: cualquier línea de pila (`at …(`) |
| `informe-reporter.ts`, `playwright.config.ts` | El nombre de la aplicación escrito en el código | a | Se queda: `E2E_NOMBRE_APP` |
| `diagnostico-ia.ts`, `informe-reporter.ts` | El contexto del negocio y del stack en el prompt de la IA | a | Se queda: `E2E_DESCRIPCION_APP`, opcional |
| `diagnostico-ia.ts` | El filtro de lo que no llega a la IA suma `E2E_BACK_ENV_*`, `E2E_FRONT_ENV_*` y los nombres con clave, contraseña, secreto o token | s | Se queda: un secreto no puede llegar a la IA (`AGENTS.md`). No cambia el informe |
| `modelo.ts`, `evidencia.ts`, `informe-reporter.ts`, `resumen.ts`, `diagnostico-ia.ts` | El total de pruebas previstas y su texto en el prompt usaban un término del negocio del origen | a | Se queda con un nombre neutro (`totalPrevistos`, «Pruebas previstas»). El texto que se ve («Se ejecutaron N de M pruebas») es el mismo |
| `informe-reporter.ts`, `playwright.config.ts`, `evidencia.mjs`, `evidencia-resumen.mjs` | El número de Tarea de 1 a 7 cifras (el origen, de 5 a 7) | a | Se queda: el formato de los IDs es el del tablero del origen; el de `DEC-006` puede numerar con pocas cifras |
| `diagnostico-reglas.ts` | El equipo de soporte, las URLs del back, el nombre del atributo y el adaptador de datos del origen | a | Se quedan, neutros |
| `evidencia.ts`, `modelo.ts`, `resumen.ts`, `evidencia-resumen.mjs` | Comentarios con el tablero de un proveedor o un ejemplo del negocio | a | Se quedan, neutros |
| `evidencia-resumen.mjs` | El `comentarioHtml` se armaba con un código nuevo (bloques que interpretan `**`), distinto del origen | b | **Vuelve al origen**: el HTML se arma con el mismo código del origen y sale **idéntico byte a byte** al del script del origen sobre la misma evidencia (completo y reducido; los demás campos del JSON, también). El `comentarioMarkdown` (tableros que muestran Markdown, `DEC-006`) se arma aparte |
| `evidencia-resumen.mjs` | Una variable interna renombrada (`conDatosPrueba`) | a | Se queda: el nombre del origen contiene, como subcadena, la sigla del cliente, y el grep de negocio lo encuentra (se probó volver al original y lo marcó) |
| `evidencia-resumen.mjs`, `playwright.config.ts` | `E2E_CARPETA_EVIDENCIAS` y la lectura del `.env` | c | Se queda: la carpeta la usan las skills; por defecto, `evidencias/` como el origen |
| `evidencia.mjs` | El comentario de uso nombra el atajo `--rapido` | c | Se queda: es sólo el comentario; el atajo existe en `opciones-corrida.mjs`, igual al del origen |
| `playwright.config.ts` | `E2E_IDIOMA` y `E2E_ZONA_HORARIA` | c | Se quedan: por defecto, el idioma y la zona horaria del origen |
| `playwright.config.ts` | `E2E_ESPERA_BACK_S` y `E2E_ESPERA_FRONT_S`; el back y el front se levantan sólo si el `.env` trae su comando | a | Se quedan: los comandos del origen eran de su stack; las esperas, por defecto, las del origen (5 y 2 minutos) |
| `playwright.config.ts` | El nombre del proyecto de Playwright (el del origen nombraba al negocio) | a | Se queda: `e2e` |
| `playwright.config.ts` | El atributo de identificación fijo del origen | a | Se queda: el de `DEC-003` (`src/soporte/atributo.ts`) |
| `playwright.config.ts` | El navegador por defecto (`chromium`; el origen, `msedge`) y el canal en minúsculas | c | Se queda, declarado en «Cambios respecto del origen» del README: el navegador de Playwright anda en cualquier sistema. Con el default, el informe dice «Chromium» en «Datos de la corrida» en lugar de «Microsoft Edge»; con `E2E_CANAL=msedge`, lo mismo que el origen. ⚠ Si el dueño lo quiere también acá tal cual, se vuelve a `msedge` |

**Cómo se verificó** (copia en `%TEMP%` con `bin/armar-suite-e2e.py`, `npm install` del registro público, `tsc`
sin errores, `E2E_CANAL=msedge` sin pantalla, IA apagada, sin abrir el informe, contra un `node` con
`http.createServer` en `127.0.0.1`, apagado al terminar): una corrida en verde, una con fallas, una externa (con
`E2E_API_URL` a una dirección que no se contacta) y una evidencia por Tarea con fallas. El CSS y el script del visor
son **idénticos byte a byte** a los de dos informes del origen (uno en verde, uno con fallas), con las mismas
secciones en el mismo orden (cabecera, franja, cifras, resumen, diagnóstico, pruebas, pie, visor); las clases que
cambian son las de los datos (IA apagada, fallido o aprobado). La externa sale con la franja ámbar de LOCAL y el
nombre EXTERNO, como el origen. El `comentarioHtml`, después de `ab807f4`, idéntico byte a byte al del script del
origen (corrido sólo en la copia temporal y borrado después).

### DEC-011, fila por fila

Cada fila sale del proyecto de origen (sus decisiones, la plantilla de la Tarea de punta a punta y las skills de la
suite) y del pedido del dueño; queda como default del template. **Dos filas siguen con `⚠`.**

| Fila | De dónde sale | Estado |
|---|---|---|
| La tarjeta de la prueba (nueva) | Pedido del dueño (tarjeta aparte, vinculada a las Features que cubre) y la plantilla del origen (hija de la Historia, «depende de» las Tareas de desarrollo; nunca dos por Historia) | Decidida, con dos `⚠`: que una Tarea cubra varias Historias de la misma Feature (el origen la tiene como regla propuesta; **a confirmar por el dueño**, se le preguntó; recomendación: sólo si se pide, Historia padre = una y «relacionada con» = las demás) y si lleva además un vínculo directo con la Feature (el origen no lo fija; recomendación: no, alcanza con el de sus Historias) |
| Dónde viven | Origen: un proyecto aparte de los repositorios de la aplicación, con rama por Tarea y un Merge Request que abre una persona; evidencias sólo en local | Decidida (en el template, `qa/e2e/`, M-045). Las skills, unificadas: el Merge Request lo abre una persona, no lo autoriza `DEC-005` |
| Quién las escribe y las corre | Origen (el dev con la IA, sólo cuando lo pide) y pedido del dueño (se desarrollan como su propia tarjeta); la evidencia reemplaza al Merge Request de la aplicación | Decidida |
| Cuándo se corren (nueva) | Origen (a mano, sin pipeline, con la consecuencia aceptada) y pedido del dueño (cuando se pide, se corre lo desarrollado); una Tarea sin pruebas, como en la skill del origen: se pregunta «¿Las escribo ahora?», y con un «sí» que nombra cada Tarea se escriben y se corren | Decidida |
| Un equipo de QA propio | Origen: la IA no las escribe, no las corre, no publica ni mezcla; pregunta ante un pedido ambiguo | Decidida |
| Ambientes | Origen: local y el desplegado de desarrollo; nunca test, preproducción ni producción; externo como tal | Decidida, más los GATEs del template: el desplegado y una URL externa, sólo si figuran en el inventario autorizado (GATE de SERVIDOR) y con el GATE de PRUEBA ACTIVA |
| Cuándo se propone cerrar | Origen: sólo en el desplegado en verde, con las pruebas mergeadas; también las Tareas de desarrollo con su Merge Request mergeado; el Estado, una persona | Decidida |
| Qué se publica | Origen: local completo con adjunto; desplegado reducido sin adjunto salvo datos de prueba pedidos; externo reducido ni con un «sí»; un adjunto no se reemplaza | Decidida |
| Adjunto en una tarjeta congelada | Origen: **sí**, como excepción a su regla | **Sigue en ⚠**: choca con el GATE de TARJETA CONGELADA de `AGENTS.md`, una barrera dura; cambiarla es una mejora que aprueba el dueño. Mientras tanto, sólo el comentario |

Con eso, la capa de aceptación queda alineada: `pruebas-de-aceptacion.md` (de `desarrollo`), `qa/README.md`,
`qa/index.md` y la fila de aceptación de `DEC-003` dicen que ningún pipeline corre la suite y que no frena la entrega
(`DEC-011`); en `DEC-003` sigue en ⚠ sólo la herramienta.

Se alinearon las 4 skills de punta a punta, `cerebro-digital/qa/index.md`, la plantilla y el checklist de la Tarea
de punta a punta, el MANUAL del molde (que describe el flujo: tarjeta aparte → se desarrolla → se corre a pedido) e
`INFORME-ESQUELETO.html` (la fila de `DEC-011`, con la misma regla del generador); `bin/` no necesitó cambios (ya
hacía lo que dice la decisión). Espejos regenerados.

**Pruebas** (de a una, después de `ab807f4`): `probar-armar-suite-e2e` 31, `probar-guardia-punta-a-punta` 226,
`probar-auditar-punta-a-punta` 40, `probar-auditar-tarea` 85, `probar-armar-e2e` 23, `probar-cobertura-e2e` 8,
`probar-lote` 135, `probar-sync-espejos` 30 y `probar-hook` 12, en OK; `verificar-skills` (151, 0 hallazgos),
`puerta-skills --verificar` y `verificar-staged --todo` en OK. Grep de los términos del negocio y del cliente sobre
lo agregado frente a `develop`: 0 coincidencias.

### Auditoría de esta parte

| Qué se auditó | Quién | Veredicto | Qué se hizo |
|---|---|---|---|
| Informe idéntico al origen y `DEC-011` (`d542327`, `4a79499` y su registro) | Otro agente, contexto limpio, sólo lectura | HALLAZGO: 2 medios y 6 bajos | Corregidos en `ab807f4` (tabla de abajo) |
| La corrección `ab807f4`: re-verificación | El mismo agente independiente, contexto limpio, sólo lectura | HALLAZGO: los ocho en OK (citados archivo:línea), el `comentarioHtml` igual al del origen en el código; un bajo nuevo: el MANUAL del molde no marcaba con ⚠ la Tarea para varias Historias de la misma Feature; `verificar-skills`, `puerta-skills --verificar`, `verificar-staged --todo`, `verificar-revisiones`, `probar-auditar-punta-a-punta` 40 y `probar-sync-espejos` 30 en OK | El bajo, corregido en el commit siguiente (una frase del MANUAL, sin re-verificación aparte) |

| # | Hallazgo | Qué se hizo |
|---|---|---|
| 1 (medio) | «Cuándo se corren» decía que una Tarea sin pruebas no se escribe en esa corrida, contra la skill y el origen | `DEC-011` copia la regla de `probar-punta-a-punta`: se pregunta y, con un «sí» que nombra cada Tarea, se escriben y se corren |
| 2 (medio) | `pruebas-de-aceptacion.md` corría la suite al desplegar y una vez por día, y frenaba la entrega; la fila de `DEC-003` seguía en ⚠ | Alineados con `DEC-011` (sin pipeline, no frena la entrega), también `qa/README.md` y `qa/index.md`; en `DEC-003` queda en ⚠ sólo la herramienta |
| 3 (bajo) | Quién abre el Merge Request de las pruebas: «una persona» en la decisión, «quien fija `DEC-005`» en `escribir-pruebas-punta-a-punta` | Unificado como en el origen: una persona |
| 4 (bajo) | «Una fila sigue en ⚠», pero eran dos | Contadas bien, con recomendación para las de la tarjeta |
| 5 (bajo) | Ambientes no decía que una URL externa exige el inventario y el GATE de PRUEBA ACTIVA | Agregado |
| 6 (bajo) | Un paréntesis dentro de la cita del dueño; la Tarea para varias Historias se había dado por decidida | El paréntesis, afuera; la regla, a ⚠ a confirmar por el dueño, con su recomendación (decisión, plantilla, checklist y skills) |
| 7 (bajo) | La tabla de diferencias estaba incompleta y el filtro de secretos mal clasificado | Completada arriba (idioma, zona horaria, esperas, nombre del proyecto, la variable interna, `--rapido`, navegador) y el filtro como agregado de seguridad |
| 8 (bajo) | El `comentarioHtml` del molde interpretaba `**` y no era el del origen | Se arma con el código del origen: idéntico byte a byte; la frase de este registro, corregida |
| Además | Un término del negocio citado en este postmortem; el MANUAL no describía el flujo de la tarjeta aparte | Sacado (el grep da 0); el MANUAL lo describe en «Usarla con la IA» |
