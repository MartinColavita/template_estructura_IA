---
id: 2026-12-11-postmortem-maquina-fallos-y-secretos
tipo: revision
estado: F-Draft
modulo: general
title: "Postmortem: la máquina, los fallos por causa, los tokens y los procesos sin secretos (M-114)"
description: Cierre de M-114; qué se trajo, adaptó y descartó de la segunda tanda del proyecto que adoptó la Puerta, las pruebas, las dos auditorías y lo que queda para decidir.
tags: [revisiones, postmortem, M-114, seguridad, tokens]
mejoras: [M-114]
last_updated: 2026-12-11
author: "equipo"
---

# Postmortem — la máquina, los fallos por causa, los tokens y los procesos sin secretos

> Lo que pasó de verdad, con números. Sin culpar personas: las causas están en el diseño y en las pruebas.

## Qué se planeó y qué pasó

| Mejora | Qué se planeó | Qué pasó (con números) | Estado final en mejoras.md |
|---|---|---|---|
| M-114 | Las seis partes de la segunda tanda (A diagnóstico de la máquina, B fallos por causa, C tokens y base del arranque, D procesos sin secretos, E modelo por rol, F respaldo del verificador), adaptadas al template y sin su contenido | Scripts nuevos: `clasificar-fallo.py` (82 casos de prueba), `verificar-maquina.py` (33), `probar-fallos-de-llamada.py`; casos nuevos en `probar-secretos` (12 → 24), `probar-medir-arranque` (18 → 29), `probar-verificar-sello` (19 → 25), `probar-puerta-skills` (254 → 255), `probar-verificar-skills` (47 → 50), `probar-instalar` (21 → 23) y `probar-medir-invocacion`. `verificar-maquina.py` en esta máquina: 19 OK, 1 aviso, 0 hallazgos. Base del arranque (Haiku, sesión aislada, mediana de 3): **15.050** tokens del proyecto, +2,9 % sobre la medición de cierre de M-111 sin que cambiara nada de lo que se carga (dentro del umbral de 5 %) | aplicada 2026-12-11 · auditada (HALLAZGO: 1 alto y 4 bajos en dos rondas, corregidos) |

### Traído, adaptado y descartado

| Parte | Decisión | Por qué |
|---|---|---|
| A. Diagnóstico de la máquina | **Adaptado** como `bin/verificar-maquina.py`, aparte del Doctor y de `instalar.py`, sin red | El Doctor mira el proyecto y corre sin red; `instalar.py` deja listo el repo. «Entorno» en el template es donde corre la aplicación: se llama «máquina» para no chocar. Los bloques de red y accesos de la fuente eran de su organización: el template ya prueba tokens con `verificar-sello.py` y `auditar-gitlab.py` |
| A. Lecciones de seguridad | **Traídas** | `verificar-sello.py` seguía una redirección con el token: ahora no; encabezado no redirigible en los tres scripts que mandan un token; `_host` sin usuario ni clave; excepción = SIN DATOS sin su mensaje; `re.fullmatch` para nombres de herramientas; proxy = AVISO |
| B. Fallos por causa | **Traído** (`bin/clasificar-fallo.py`, con B1, R4 y R5) | Aplicado en los cuatro scripts del template que llaman a un modelo: `puerta-skills.py --probar-modelo`, `medir-arranque.py`, `medir-invocacion.py`, `probar-reglas.py` |
| C. Tokens por caso | **Adaptado** | `probar-reglas.py` muestra y guarda los tokens por caso separando la caché; **no** calcula plata (los precios cambian y un número viejo engaña) |
| C. Control del arranque | **Adaptado** | La base compara «lo del proyecto» en la sesión **aislada**, no el total de la sesión normal, que depende de los plugins de cada máquina; con otro modelo o sesión no compara |
| D. Procesos sin secretos | **Adaptado** al criterio único de secretos del template (`bin/auditoria/secretos.py`) | El template no lanza workers desde un script: se aplicó al `npx` de terceros de `instalar.py` y a lo que guardan `medir-invocacion.py` y `probar-reglas.py`; para los workers que lanza el modelo, la lección escrita en `lanzar-workers.md` |
| D. Los escáneres (`escanear-imagenes.py`, `escanear-seguridad.py`) | **No se tocaron** | Corren herramientas que pueden necesitar credenciales de registro: cambiarles el entorno sin probarlas con esas herramientas podía romper algo que funciona. Queda pendiente |
| E. Archivo único rol → modelo | **Descartado**; se trajo el **chequeo** | Un archivo versionado con ids de modelo contradice que el template deja elegir el modelo a cada persona (agentes con `model: inherit`). `verificar-skills.py` frena un modelo fijo en una skill o un agente |
| F. Respaldo del verificador por cuota | **Adaptado** | El template sí tiene verificador cruzado (programa Claude, verifica Gemini). El respaldo lo declara la persona en el plan (no hay archivo de modelos), sólo con `sin_cuota`, nunca Claude, máximo 2 saltos, anotado en el cierre |

## Qué se descartó y por qué

- **El archivo rol → modelo** (E): ver la tabla.
- **El costo en plata por caso** (C): los precios cambian; se informan tokens.
- **Los bloques de red y accesos de la fuente** (A): eran de la organización del otro proyecto; el template ya los cubre con sus scripts.

## Qué salió mal y su causa

| Qué salió mal | Causa (no una persona) | Cómo se evita la próxima |
|---|---|---|
| `probar-puerta-skills.py` quedó en rojo (se cortaba a la mitad) y se commiteó así | Se cambió `_ejecutor_gemini` para leer `stderr` y no se corrió esa prueba antes de commitear: se confió en el barrido, que todavía no había llegado | Correr la prueba de cada script tocado antes de su commit, no sólo el barrido |
| `medir-invocacion.py` no miraba el stderr | Se portó el corte mirando sólo el stream, como en el otro script | Al portar un mecanismo, revisar qué entradas tiene cada lugar donde se aplica |
| El premortem se escribió después de construir (segunda vez en el día) | La lectura de la fuente y la adaptación se hicieron de corrido | Abrir el premortem antes de abrir la fuente |

## Qué se aprendió

- La lección de las redirecciones encontró un caso real en el template (`verificar-sello.py`): vale buscar en el código
  propio cada lección que llega, no sólo copiar el script que la trae.
- Lo que no encaja con una regla del template (un archivo de modelos) se puede traer igual por su intención: el
  chequeo de que nada fije un modelo protege lo mismo sin contradecirla.
- La base del arranque varió +2,9 % sin cambios en lo que se carga: el umbral de 5 % no es exagerado.

## Qué queda pendiente

| Pendiente | Mejora | Por qué no entró |
|---|---|---|
| Entorno mínimo para los escáneres (`escanear-imagenes.py`, `escanear-seguridad.py`) | — | Hay que probarlo con las herramientas reales y sus credenciales de registro |
| Medir con modelos el corte real por cuota (`--probar-modelo`, `probar-reglas`) | — | Se probó con fallos simulados; correrlos gasta cuota y `probar-reglas` se corre sólo a pedido |
| M-112 y M-113 (de M-111) | M-112, M-113 | Siguen para decidir |

## Auditorías hechas

| Qué se auditó | Quién (motor, contexto limpio, sólo lectura) | Veredicto | Qué se hizo |
|---|---|---|---|
| `d0bd8c6..0ce9f83` (los 7 commits del lote) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura; recibió el qué y el porqué, no la conclusión | HALLAZGO: 1 alto (`probar-puerta-skills` en rojo) y 3 bajos (stderr en `medir-invocacion`, aviso de npm en `instalar.py`, texto de la fila M-114); sin contenido del otro proyecto | Corregidos en ff8f491 |
| ff8f491 (las correcciones) | `nucleo-verificador`, Claude Opus 5.5, contexto limpio, sólo lectura (acotada) | OK en los cuatro puntos, sin regresiones; HALLAZGO bajo: el aviso de npm sin prueba | Prueba agregada en el commit de cierre. **Esa prueba no tuvo otra re-verificación independiente** |
