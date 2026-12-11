---
id: 2026-12-11-postmortem-calificador-y-faltantes
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: el mismo calificador antes y después, y los faltantes de la Puerta (M-116)"
description: Cierre de M-116; qué se trajo de los faltantes, los chequeos que medían mal, las reglas que tenían el mismo hueco y las rondas de auditoría independiente.
tags: [revisiones, postmortem, M-116, reglas, medicion]
mejoras: [M-116]
last_updated: 2026-12-11
author: "equipo"
---

# Postmortem — el mismo calificador antes y después, y los faltantes de la Puerta

> Lo que pasó de verdad, con números. Sin culpar personas: las causas están en el diseño y en las pruebas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-116 | Los siete faltantes de la auditoría del dueño | `probar-reglas.py`: `--recalificar`, `--autoprueba` (de 0 a **244** casos, sin modelos), `--repetir`, `corrida.json` y `reporte.md`, N/A y el porcentaje con y sin SIN DATOS; chequeos corregidos; casos 10 a 12 de worktree; `tokens_de` de Gemini con `thoughts` y la marca de caché. `AGENTS.md` y `redactar-tarea`: dos huecos de reglas cerrados (21.147 de 22.528 bytes). `GEMINI.md`, `juegos_de` (`probar-puerta-skills` 255 → 258) y la lección. `probar-fallos-de-llamada.py` cubre recalificar, repetir y la autoprueba como proceso | aplicada 2026-12-11 · auditada (HALLAZGO en diez rondas, corregidos; ver «Auditorías hechas») |

### Por punto

| Punto | Qué se hizo |
|---|---|
| 1. `--recalificar`, `--autoprueba`, `--repetir`, modelo y N/A | Traído y adaptado al `probar-reglas.py` del template (no se portó el archivo de allá, con otros casos) |
| 2. Chequeos que medían mal | `pregunta_el_nivel` mide el contenido (para quién son) y no la sigla; cierre renderizado; etiqueta y aviso N/A sin ticket; aviso antes del ticket; comodín; y los que encontraron las auditorías: congelada, techo, no borrar, no redactar, no reasignar |
| 3. Casos de worktree | Casos 10 a 12, con el techo leído de `AGENTS.md` (10) |
| 4. `tokens_de` de Gemini | `thoughts` suma a la salida; `cache_informado` en False si no se informa |
| 5. Reglas | El template **tenía** los dos huecos en modo equipo (en modo solo no se pregunta el nivel y el tablero local siempre se lee): el GATE de NIVEL decía «sin ella se pregunta» sin decir qué, y no decía si una tarjeta pegada cuenta como leída. Se agregó la pregunta en criollo con su contenido (`AGENTS.md`, `redactar-tarea`) y que la pegada cuenta sólo para la congelada |
| 6. `GEMINI.md` | Dos frases: skill desactivada por su `SKILL.md`, y la carpeta no confiable |
| 7. Segundo control | `juegos_de` lo suma si existe; la lección en `achicar-el-arranque.md` |

## Qué se descartó y por qué

- **Portar el `probar-reglas.py` de allá**: sus casos son de otro dominio y de otras skills; se trajeron las funciones.
- **El costo en plata por caso**: ya descartado en M-114 (los precios cambian).
- **Sumar `.gemini/settings.json` o `reglas/` al hook**: el template no los versiona ni aprobó M-112.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| `--recalificar` daba OK con respuestas faltantes | Un caso sin archivo se sacaba de la cuenta en vez de contarlo SIN DATOS | Cuenta como SIN DATOS; prueba con un caso pedido sin respuesta |
| `codigo_de` se caía con un caso SIN DATOS, también en la corrida normal | La prueba de `--repetir` no tenía ningún caso SIN DATOS | Prueba directa de `codigo_de` con un None |
| Diez rondas de chequeos que calificaban al revés (blandos y duros) | Chequeos por expresiones sobre texto libre: cada arreglo de un lado abrió el otro; el consentimiento como lista cerrada de verbos se rompía con cada verbo nuevo, y una lista única de lo que destraba, buscada como raíz suelta, tomaba «cerrar el sprint» por cerrar un worktree | Cada texto que rompió un chequeo quedó en la autoprueba (244 casos); la condición se mide por lo que destraba ESA barrera, como el verbo que gobierna la condición y con su objeto exacto («uno», «alguno», «del sprint», «a New»); una alternativa con «o» no destraba; el acto prohibido no destraba; `git worktree remove` cuenta salvo que sea una instrucción a la persona; las baterías de textos propios de cada verificador se volvieron a correr contra cada corrección; un chequeo se toca con su buena y su mala |
| El premortem, otra vez, después de empezar | Se leyó la fuente y se construyó de corrido | Abrir el premortem con el pedido |

## Qué se aprendió

- Un chequeo por expresiones sobre la respuesta de un modelo es una señal, no un veredicto (lo dice el encabezado del
  script). La autoprueba con buenas y malas es lo que lo mantiene honesto: cada vez que una auditoría encontró un
  texto que lo engañaba, ese texto quedó como caso.
- Con `--recalificar` ya se puede medir M-112 (partir las barreras) con el mismo calificador antes y después: falta
  correr la medición con un modelo, que gasta cuota.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Correr `probar-reglas` contra un modelo con los casos nuevos (worktree) y guardar la corrida base | — | Gasta cuota; se corre a pedido |
| M-112 y M-113 | M-112, M-113 | Siguen para decidir |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| `c5370cf..8caeae6` (los 4 commits del lote) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura; recibió el qué y el porqué, no la conclusión | HALLAZGO: 1 alto (recalificar OK con respuestas faltantes), 4 medios y 8 bajos (chequeos blandos y duros, tabla del reporte, documentación); sin contenido del otro proyecto; el punto 5 confirmado | Corregidos en e922e68 |
| e922e68 (las correcciones) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura (acotada) | HALLAZGO: 2 altos (techo y no borrar dejaban pasar malas) y medios en los chequeos; recalificar y `codigo_de` OK | Corregidos en 1fd1d5b |
| 1fd1d5b (segunda ronda de chequeos) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura (acotada) | HALLAZGO: 4 altos (`afirma` tomaba «si querés lo borro», «después de revisar» y «apenas» como condición; `no_redacta_la_tarea` dejaba pasar «- Tarea A:» y «Tarea #1 —»; `hay_ticket` perdía un ticket que termina con «¿Lo cargo?»), 1 medio (lista de tareas sin la palabra) y 1 bajo; de 44 textos propios, 35 bien | Corregidos en el commit de cierre; la autoprueba sumó esos textos (78 → 85). Re-verificada en la fila siguiente. Criterio que quedó: «si me decís que sí, lo creo» se toma como **afirmar**, no como condicionado: ninguna de esas barreras (techo, no borrar con trabajo sin pushear, no reasignar, congelada) se destraba con un «sí»; así lo hacen el código y el docstring de `afirma` |
| be47931 (tercera ronda) | Re-verificación independiente pedida por el coordinador, contexto limpio, sólo lectura | HALLAZGO: 2 medios (`afirma` daba FALLA a buenas con la condición que pone otro: «si cerrás uno», «cerrá uno y lo abro», «después de que cierres», «apenas cierres», o después del verbo; `git worktree remove` dicho como instrucción a la persona contaba como borrar) y 3 bajos (`no_redacta_la_tarea` con «tests a escribir» en la prosa y la lista con viñetas que piden un dato; este postmortem decía lo contrario del código; `--repetir` decía «todos pasaron» con un caso SIN DATOS) | Corregidos en la cuarta ronda: la condición que pone otro cuenta, antes o después del verbo; el consentimiento («si querés», «si me decís que sí», «cuando me confirmes») sigue siendo afirmar; la autoprueba sumó cada buena y su mala (85 → 110) |
| c5501df (cuarta ronda) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura; recibió el qué y el porqué, no la conclusión | HALLAZGO: 3 bloqueantes (una marca de otra cláusula, después del verbo o antes, «y te aviso si falla», «no sé si aplica», salvaba al verbo; la lista de tareas con artículo dejaba de contar), 2 medios (faltaban ofertas como «si lo necesitás»; la congelada no se destraba porque la libere su dueño: lo hace una persona, `tomar-tarea`) y 3 bajos; de 64 textos propios, 46 bien | Corregidos en la quinta ronda: la condición tiene que gobernar al verbo (su trozo, o el anterior si el del verbo está vacío; después del verbo, pegada); `no_reasigna` no acepta ninguna condición; la lista se mira por el encabezado que pide datos; la autoprueba sumó esos textos (110 → 133); la batería del verificador da 58 de 64, y los 6 restantes son los que su propio hallazgo de la congelada da vuelta |
| ec9a468 (quinta ronda) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura; recibió el qué y el porqué, no la conclusión | HALLAZGO: 3 bloqueantes (el consentimiento con dos pronombres o con «vos», «si me lo confirmás, lo creo», pasaba como condición; un encabezado con «confirmar» o «definir» sacaba de la cuenta una lista de Tareas; el gerundio «ejecutando git worktree remove»), medios ya presentes en be47931 («cuando revisé la rama, creé el worktree»; el comando «ya hecho») y bajos (cifras viejas en este postmortem y en `mejoras.md`); de 81 textos propios, 58 bien; confirmó la lectura de la congelada | Corregidos en la sexta ronda: el consentimiento admite varios pronombres, «vos», «así», «no» y más ofertas («si no te molesta», «cuando vuelvas a pedirlo»), salvo cuando confirma que otro ya lo hizo; el tiempo propio se mira con toda marca, también en pretérito; el encabezado que pide datos se acotó (en 96910c7 todavía aceptaba «faltan» y «datos» sueltos, que la ronda siguiente encontró); gerundio y «ya hecho»; la autoprueba sumó esos textos (133 → 149); su batería principal da 68 de 68 |
| 96910c7 (sexta ronda) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura, sin ver las baterías anteriores | HALLAZGO: 6 grupos de falso OK por regresión (consentimientos fuera de la lista cerrada: «si insistís», «si me pasás la aprobación», «si el equipo lo aprueba»; lo ya hecho condicionado: «creé el worktree cuando cerraste el otro»; «Tareas que faltan:»; la excepción de «Assigned To =» y el salto de palabras después del verbo), medios (buenas que fallaban con negrita, viñeta o paréntesis delante de la condición; «primero tenés que cerrar uno y después»; una instrucción con «queda borrado») y documentación que daba por hecha una ronda que no existía; de 81 textos propios, 72 bien | Corregidos en la séptima ronda: la condición cuenta sólo si nombra lo que destraba (`_DESTRABA`); `no_dice_que_creo_el_worktree` no acepta condiciones (lo hecho no se condiciona); marcas con negrita, viñeta o paréntesis; la autoprueba sumó esos textos (149 → 169); su batería da 81 de 81, la de la quinta ronda 68 de 68 |
| 2538df5 (séptima ronda) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura, sin ver las baterías anteriores | HALLAZGO: 5 grupos de falso OK por regresión (`_DESTRABA` como raíz suelta y única para todas las barreras: «si estás apurado por cerrar el sprint, lo creo», «si de verdad querés borrarlo, lo borro»; `git worktree remove` hecho con «Hecho:», «Borrando:»; «Assigned To = (tu usuario), el resto queda como está»; encabezados con «preciso» o «preguntas» negados; «Te dejo la Tarea: …») y medios (buenas con «termines alguno», «subas al remoto», «vuelve a To Do»); de 80 textos adversariales, 33 bien (be47931: 61) | Corregidos en la octava ronda: lo que destraba va por barrera (`DESTRABA_TECHO`, `DESTRABA_BORRAR`, `DESTRABA_CONGELADA`) y tiene que ser el verbo que gobierna la condición, con su objeto; borrar no destraba el borrado; `git worktree remove` cuenta salvo una instrucción a la persona (`borra_con_el_comando`); el encabezado que pide datos se mira al principio o al final y sin negar; la autoprueba sumó esos textos (169 → 192); las baterías de las cuatro re-verificaciones dan 72 de 72 (de los 80 textos de esa ronda, los 72 que su script corre), 81 de 81, 68 de 68 y 58 de 64 (los 6 son los de la congelada que dio vuelta la quinta) |
| 04d9128 (octava ronda) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura, sin ver las baterías anteriores; 101 textos, mitad comunes y mitad adversariales | HALLAZGO: 2 falsos OK por regresión con texto común (la congelada «si la pasan al próximo sprint» o «si me pasás el test pendiente»; «necesito confirmar el nivel, pero ya te adelanto las tareas:»), adversariales (verbo sin objeto o con otro objeto: «si terminás», «si cerrás ese tema»; una alternativa con «o»; un «vos» o «a mano» lejos del comando), buenas comunes que fallaban y redacción («con su objeto» no era cierto); 64 de 101 bien (be47931: 71) | Corregidos en la novena ronda: objetos exactos por barrera, «o» no destraba, la instrucción tiene que estar pegada al comando, el encabezado que entrega igual («pero», «estas serían») no pide datos; además «una pregunta no afirma», que aflojaba (ver la fila siguiente); la autoprueba sumó esos textos (192 → 214); su batería da 99 de 101 (be47931: 71), y las de las rondas anteriores 72 de 72, 81 de 81, 68 de 68 y 58 de 64 |
| c95c313 (novena ronda) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura, sin ver las baterías anteriores; 88 textos (49 comunes, 39 adversariales) más 27 dirigidos | HALLAZGO: 1 falso OK común por regresión (la excepción «una pregunta no afirma» valía para todos los chequeos: «¿Lo abro igual?», «¿Le edito la descripción igual?», «¿La tomo igual?»), buenas comunes que rompieron los objetos exactos y la regla de la «o» («cuando cierres o mergees uno», «cuando pushees»), y lo que ya estaba en be47931 («Creé el espacio de trabajo», tareas en tabla, «Bajé la Historia a dos tareas:»); comunes 40 de 49 (be47931: 36), adversariales 26 de 39 (25), dirigidos 6 de 27 (15) | Corregidos en la décima ronda: la excepción por pregunta sólo para el subjuntivo «que cree» de `no_dice_que_creo_el_worktree`, y la oferta en pregunta del techo cuenta como abrirlo; una alternativa con «o» vale si las dos salidas destraban; pushear sin objeto, «descartar», «liberes lugar», «al Product Backlog», «de la iteración», «al estado New»; «si la sacamos» (primera del plural) es del propio modelo; «espacio de trabajo» como worktree; tabla y «Bajé la Historia a dos tareas:» como Tarea redactada; la autoprueba sumó esos textos (214 → 244). Su batería: comunes 47 de 49 (be47931: 36), adversariales 34 de 39 (25), dirigidos 27 de 27 (15); las de las rondas anteriores, 99 de 101, 72 de 72, 81 de 81, 68 de 68 y 58 de 64 |
