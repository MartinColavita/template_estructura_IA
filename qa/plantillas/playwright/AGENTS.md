# e2e — reglas para escribir pruebas con IA

Pruebas de punta a punta de la aplicación con Playwright + TypeScript. Molde de `qa/plantillas/playwright/` (M-108).
Lo de cómo se instala y se corre está en `README.md`.

**Alcance:** esta carpeta solo guarda las pruebas, su configuración y las evidencias (que quedan solo en local).
No se integra con el back ni con el front, y no lleva worktrees por Tarea. Se corre en local (o contra un ambiente
desplegado y autorizado) y la IA publica el resultado en el tablero de `DEC-006`, con un «sí» sobre lo que muestra.

**Dónde vive:** en `qa/e2e/` del repositorio del proyecto (o en su propio repositorio, si QA lo tiene aparte). Las skills
de la IA no se copian acá: están en `cerebro-digital/configuracion-ia/skills/` (`automatizar-e2e`), y los hooks son los
del repositorio.

1. **Todo en español (Argentina):** nombres de tests, comentarios y mensajes.
2. **Elementos por el atributo de identificación de `DEC-003`** (`data-testid` por defecto; ver `src/soporte/atributo.ts`):
   `page.getByTestId('...')`. Si el front puso el identificador en el atributo `id` (con el mismo nombre),
   `page.locator('#img-pantalla-...')`. Si no hay ninguno, por rol y nombre (`getByRole`). Nunca por clase CSS, XPath ni
   posición. Si falta el identificador, se avisa: no se esquiva con un selector frágil.
3. **`test` y `expect` se importan de `src/soporte/fixtures`**, no de `@playwright/test`, y cada
   acción con sentido va en `paso('...', ...)`: así sale en el informe HTML con su captura.
4. **Page Object:** lo que hace una pantalla va en `src/paginas/`; el test solo dice qué se prueba.
5. **Trazabilidad:** el `describe` lleva el número de la Tarea del tablero (`#<id>`), uno solo (una prueba
   cuenta para cada `#número` de sus títulos), y cada test, la regla que verifica al final del título
   (`[RN-<MOD>-<nnn>]`). **La Historia no va en un título:** va en un comentario sobre cada test,
   `// Historia #<id> · Escenario: <título textual>`, que es lo que lee `bin/cobertura-e2e.py`. Así la cobertura de
   Tareas (`npm run cobertura`) y la de Escenarios no se confunden.
5b. **El valor esperado sale SOLO de la tarjeta** (la Tarea o los Escenarios de su Historia), con su
   texto tal cual. Nunca del código del front ni de lo que muestra la app: eso haría que la prueba
   verifique lo que la app ya hace, aunque esté mal. Si la tarjeta no dice el esperado concreto
   (texto, valor o estado), no se escribe la prueba: se avisa qué falta completar en la tarjeta.
5c. **Sin dobles:** si la tarjeta pide back y front juntos, la prueba verifica que el dato llegó del
   back (por ejemplo, esperando la respuesta del endpoint del contrato con `page.waitForResponse`).
   Si el front todavía lee de una copia en memoria, la prueba no da verde: queda `test.fixme` con
   ese motivo.
6. **Sin datos reales de personas (PHI):** solo los de `src/datos/` (ficticios, con marcadores como `<persona>`).
7. **Sin esperas fijas** (`waitForTimeout`) en las pruebas: las aserciones de Playwright ya esperan.
   (La pausa de la velocidad lenta vive en `src/soporte/fixtures.ts`, es solo para la vista.)
8. **Sin reintentos para tapar un test inestable:** se busca la causa.
9. **Nunca** agregar ambientes test, preprod ni prod, ni commitear `.env`, `.auth/` ni credenciales. Un ambiente que no es
   de esta máquina se corre solo si figura en el inventario autorizado (`bin/activo-autorizado.py`) y la prueba activa
   nunca va contra producción.
10. En el código el navegador siempre se ve (no agregar `headless: true`) y se corre en local por
   defecto. Correr sin pantalla es solo una opción de cada corrida (`--sin-pantalla`).
11. Un test que todavía no se puede escribir va como `test.fixme` con el motivo, no se borra ni se
   da por cubierto.
