# Dependencias externas de skills — manifiesto

> **Para una auditoría:** este archivo contesta, solo, tres preguntas. Qué material externo
> usan las skills del proyecto, de dónde sale, y en qué condiciones. Para **leerlo** no hace
> falta clonar nada.

---

## Declaración

**Ninguna skill de terceros se copia ni se redistribuye en este repositorio, salvo las de licencia permisiva que se vendorizan con su licencia y su aviso, declaradas abajo en «Herramientas externas».** Todas las skills
de `cerebro-digital/configuracion-ia/skills/` están escritas acá, en español y con las reglas
del proyecto.

Si el proyecto decide **seguir** skills de un tercero (por ejemplo, las de un área de
Arquitectura corporativa), el mecanismo recomendado es el que usó el proyecto de origen de este
template: **no se copian, no se clonan, no se instalan**; se **leen del servidor en el momento de
usarlas** (por un MCP del repositorio que las publica) y se descartan. Lo que queda acá es
**un envoltorio** que las rutea, les aplica encima las correcciones del proyecto y declara quién
gana cuando difieren. Ese envoltorio se escribe como sección de la skill `desarrollo` y la tabla
de abajo se completa.

## Skills externas que el proyecto sigue

| Skill | Origen (repositorio) | Licencia | ¿Se usa? | Hash de árbol verificado | Corrido el |
|---|---|---|---|---|---|
| *(ninguna todavía)* | | | | | |

> **Cómo se llena.** Una fila por skill, con el **hash de árbol de la carpeta completa** de esa
> skill en el commit de referencia (`git rev-parse <commit>:<ruta>`), que es el ancla contra la
> que se detecta deriva. El Doctor lee esta tabla: toda ruta `skills/<nombre>/…` que una skill
> del proyecto cite y que **no esté en disco** se reporta como `SIN DATOS` sólo si la skill figura
> acá con su hash; si no figura, se reporta como referencia rota (HALLAZGO). Se exige el hash
> para que ninguna fila "decorativa" funcione como exención.

## Otro material externo

| Origen | Licencia | Qué se tomó |
|---|---|---|
| [`wshobson/commands`](https://github.com/wshobson/commands) | **MIT** (permite uso y modificación **con atribución**) | **Ideas y estructura, no texto**, para escribir el método de desarrollo en español y con nuestras reglas. Detalle archivo por archivo en `cerebro-digital/desarrollo/fuentes.md` |
| [`DietrichGebert/ponytail`](https://github.com/DietrichGebert/ponytail) | **MIT** (permite uso y modificación **con atribución**) | **Ideas, no texto**: la escalera antes de escribir código, la revisión más allá del diff, la dimensión «lo que sobra», el hallazgo en cuatro partes y la marca `atajo:` (con `bin/atajos.py`). Qué se tomó y dónde nos quedamos con lo nuestro, en el mismo `cerebro-digital/desarrollo/fuentes.md` |

**No se instala ni se invoca nada de ahí.** Es bibliografía, no una dependencia de ejecución.

## Herramientas externas opcionales (por máquina, no del repositorio)

Una herramienta externa entra de una de dos formas: **vendorizada** como skill canónica (si su licencia lo permite, con su licencia y aviso; viaja en el clone) o **instalada por máquina** (nunca copiada a mano en los espejos `.claude/skills` ni `.agents/skills`: los regenera `bin/sync-skills`). No son parte del método: lo que producen es un entregable
de `borrador/` que se promueve con un «sí».

### Skills vendorizadas (copiadas al disco; no se editan)

El Doctor lee esta tabla: las rutas que estas skills citan hacia adentro de sí mismas y sus enlaces de doble corchete no se
reportan como rotos, porque el contenido es de terceros y lo que no viaja (columna «Qué no viaja») se quitó a
propósito. Lo que vigila que no queden viejas es el detector de deriva, con el hash de esta tabla.

Hoy no hay ninguna (M-084: Archify dejó de viajar en el template y se instala a pedido, tabla de abajo). Una que se
vendorice se anota así:

| Skill | Origen | Versión | Hash de árbol | Qué no viaja |
|---|---|---|---|---|

| Herramienta | Origen | Licencia | Para qué | Cómo se instala | Qué NO hace |
|---|---|---|---|---|---|
| **Archify** | [tt-a1i/archify](https://github.com/tt-a1i/archify) | Apache-2.0 (LICENSE, NOTICE y THIRD_PARTY_NOTICES viajan con la instalación upstream, no con el template) | Diagramas de arquitectura, flujo, secuencia, ERD y estados como HTML interactivo, con evidencia opcional `archivo:líneas`; para **presentar** lo que la radiografía y la lectura encontraron | **A pedido, por máquina** (M-084; no viaja en el template: pesaba 5,2 MB × 3 copias): `python -I bin/instalar.py --con-archify`, que corre `npx -y skills@1.10.0 add tt-a1i/archify -g -a claude-code -y --copy` en la carpeta global de Claude Code (sólo ahí `skillOverrides` la deja por nombre; en otras herramientas, a mano); requiere Node. **Instala la última versión de Archify, sin fijar** (el CLI `skills` admite un tag en la URL `…/tree/<tag>/…`, M-095; fijarla queda pendiente). Versión de referencia: 3.2. La deriva se verifica a mano tras instalar: la `version` de `skill-release.json` de la carpeta instalada contra la 3.2, y `node bin/archify.mjs doctor` parado en ella (tiene que dar listo). Hash `b1c638776f2bca56`: **histórico, de la copia vendorizada sin `examples/`; no verificable contra una instalación completa**. Sin instalarla, el diagrama es el Mermaid de `radiografiar-codigo.py --mermaid` | No reemplaza el Mermaid de `radiografiar-codigo.py --mermaid`, que es lo que entra al Cerebro; su salida va a `borrador/` y se promueve con un «sí» |
| **Modern Web Guidance** | [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance) (npm `modern-web-guidance`) | Apache-2.0 | Guías de la plataforma web (Chrome, Edge, Firefox, MDN) para que el front use lo que el navegador ya trae: `search` y `retrieve` antes de escribir UI, CSS o JS de cliente (skill `desarrollo`, `tdd-stack-front.md`); `legacy-scan` para medir un front viejo | **A pedido, por máquina** (M-095; no viaja en el template): `python -I bin/instalar.py --con-modern-web`, que corre `npx -y skills@1.10.0 add https://github.com/GoogleChrome/modern-web-guidance/tree/v1.0.3/skills/modern-web-guidance -g -a claude-code -y --copy` (el `install` de upstream es un asistente interactivo que envuelve ese mismo `skills add`; el CLI `skills` va fijado en la 1.10.0); requiere **Node 22+** (sin él, HALLAZGO). **Sólo para Claude Code** (`-a claude-code`): `skillOverrides`, que la deja sólo por nombre, existe sólo ahí; en Codex, Gemini CLI u otra herramienta no se instala como skill (su descripción le ganaría a `desarrollo`) y el método la llama igual por `npx`. **Versión fijada: 1.0.3** (tag `v1.0.3`, commit `9eb7c28`; npm `integrity` `sha512-X9X/4ML15R05w8kYqc29x8h2ctlKqczLQOeTULnPIM5gTpvuYi0shE4jq1NAsMgJmQaZNX/2HAgXpjcjafIOrg==`); el proyecto la llama siempre como `npx -y modern-web-guidance@1.0.3`, aunque su `SKILL.md` diga `@latest`. **Deriva:** `npx -y modern-web-guidance@1.0.3 --version` y el `--skill-version` que trae el `SKILL.md` instalado (`2026_11_26-0b45137d`) contra esta fila; `npm view modern-web-guidance dist-tags.latest` dice si hay una nueva, y subirla es una decisión. **Qué sale de la máquina** (leído en el código de la 1.0.3): `search`, `retrieve` y `legacy-scan` corren **locales** (índice y guías dentro del paquete, sin pedir nada a un servidor), pero **manda telemetría a Google** (Clearcut) cuando hay red: la consulta de `search`, los IDs que se piden, el agente que llama, sistema operativo y latencia; el proyecto la exige **apagada siempre**: `DISABLE_TELEMETRY=1` y `DO_NOT_TRACK=1` en el `env` de `.claude/settings.json`, en el entorno de `bin/instalar.py` y, en las otras herramientas, en el comando (`tdd-stack-front.md`). Segunda barrera: la consulta lleva sólo palabras genéricas de la plataforma, en inglés, nunca nombres del proyecto ni del dominio. Bajar el paquete por `npx` sí va a npm | Su descripción («MANDATORY: Execute FIRST») no le gana a la puerta: va `name-only` en `skillOverrides` (ASIGNADA a `desarrollo` en `bin/puerta-skills.py`). No decide: el Cerebro y `DEC-003` (navegadores soportados) le ganan (tabla de precedencia de `desarrollo`). Sin instalar o sin red: SIN DATOS y se sigue con el método |
| **tbls** / **SchemaCrawler** (opcionales) | [k1LoW/tbls](https://github.com/k1LoW/tbls) · [schemacrawler](https://www.github.com/schemacrawler/SchemaCrawler) | MIT · EPL/GPL/LGPL (sólo se ejecutan) | Documentar el esquema real de una base que no es SQLite (Postgres, MySQL, SQL Server) a Markdown y Mermaid, cuando `bin/esquema-base.py` no alcanza con el DDL exportado | Por máquina, con acceso de **sólo lectura**; nunca se vendorizan | No leen datos: sólo esquema. Lo que entra al Cerebro es el Markdown, de donde salga |
| **Google Stitch** | `stitch.withgoogle.com` | Servicio de Google, con sus términos; no se vendoriza | Diseño UX/UI: generar y pulir pantallas, exportar HTML/CSS y capturas | Por máquina: API key en `STITCH_API_KEY` y el servidor MCP remoto (`integracion-stitch-mcp/00-index.md`); sin MCP, modo manual pegando el prompt | No decide reglas (el Cerebro gana a la maqueta); la clave nunca en un archivo; sin PHI en prompts ni pantallas |
| **Molde de pruebas de punta a punta** (`@playwright/test`, `typescript`, `@types/node`, `dotenv`) | npm: `microsoft/playwright`, `microsoft/TypeScript`, `DefinitelyTyped/DefinitelyTyped`, `motdotla/dotenv` | Apache-2.0 · Apache-2.0 · MIT · BSD-2-Clause | Correr las pruebas de punta a punta de `qa/e2e/` (M-108): un navegador real, el informe en castellano y la evidencia | Por proyecto y con la persona: `npm install` en `qa/e2e/`, con las versiones fijadas sin `^` en el `package.json` del molde (`1.65.1`, `7.0.2`, `26.6.6`, `18.0.10`); el molde no trae `package-lock.json`, lo genera esa instalación | No se vendorizan; la IA no instala nada sola (sin instalar, `npm run tipos` es `SIN DATOS`); el diagnóstico con IA del informe usa el Claude Code o el Gemini CLI que la persona ya tiene, aislado y sólo en local |

### Herramientas que ejecutan los scripts de las funciones (por máquina, opcionales)

Los scripts de arquitectura, despliegue, operación, seguridad y GitLab **no instalan nada y no bajan nada de
internet**. Una herramienta de esta tabla la corren sólo si está instalada en la máquina y se la piden; si falta, esa
parte del veredicto es `SIN DATOS`, nunca OK. Ninguna se vendoriza. **Se instalan por versión exacta y se verifica su
hash** (en marzo de 2026 publicaron versiones de Trivy comprometidas: un escáner es cadena de suministro como
cualquier otra). **La versión y el hash los fija cada proyecto** (en `DEC-007` y `DEC-009`) y se verifican al
instalar: el template no puede fijarlos por todos. Los scripts informan la versión que corrió y rechazan sólo la de
Trivy comprometida. En el CI, las acciones y las plantillas van por SHA. Qué idea se tomó de cada fuente, en las
páginas de fuentes de cada sección del Cerebro: `cerebro-digital/arquitectura/fuentes.md`, `cerebro-digital/devops/`
(`fuentes-despliegue.md`, `fuentes-operacion.md`, `fuentes-gitlab.md`), `cerebro-digital/seguridad/`
(`fuentes-aplicaciones.md`, `fuentes-servidores.md`) y `cerebro-digital/networking/fuentes.md`.

| Herramienta | Origen | Licencia | La ejecuta | Lo que el script nunca le pasa |
|---|---|---|---|---|
| Terraform **u** OpenTofu | hashicorp/terraform · opentofu/opentofu | BSL 1.1 · MPL-2.0 | `auditar-iac.py` (`fmt -check`, `validate -json`) | `init`, `plan`, `apply`, `test` |
| TFLint | terraform-linters/tflint | MPL-2.0 | `auditar-iac.py` | `--fix`, `--init` |
| Checkov | bridgecrewio/checkov | Apache-2.0 | `auditar-iac.py` | Corre con `--skip-download` |
| Trivy | aquasecurity/trivy | Apache-2.0 | `auditar-iac.py` (`config`), `escanear-imagenes.py` | `--exit-code`; corre sin bajar su base. Nunca la 0.69.4 ni las imágenes 0.69.5 y 0.69.6 |
| hadolint | hadolint/hadolint | GPL-3.0 (sólo se ejecuta) | `auditar-iac.py` | — |
| kubeconform | yannh/kubeconform | Apache-2.0 | `auditar-iac.py` | Sin esquemas locales no corre (bajaría los de internet) |
| zizmor · actionlint · poutine | zizmorcore/zizmor · rhysd/actionlint · boostsecurityio/poutine | MIT · MIT · Apache-2.0 | `verificar-pipeline.py --profundo` (lee sus reportes) | `--fix`; `analyze_org`; un token |
| Opengrep **o** Semgrep CE | opengrep/opengrep · semgrep/semgrep | LGPL-2.1 | `escanear-seguridad.py` | Métricas encendidas; las reglas comunitarias no viajan en el template |
| Bandit | PyCQA/bandit | Apache-2.0 | `escanear-seguridad.py` | — |
| OSV-Scanner | google/osv-scanner | Apache-2.0 (los datos, según cada ecosistema: sin verificar) | `escanear-seguridad.py` | `fix`; la base la baja una persona, con fecha |
| Gitleaks | gitleaks/gitleaks | MIT | `escanear-seguridad.py` | Nada que imprima el secreto: va con `--redact` |
| ZAP (imagen) | zaproxy/zaproxy | Apache-2.0 | `escanear-ambiente.py`, sólo contra la URL del inventario | Una URL que no sea la de la fila; la imagen va por digest, sin bajarla (`--pull never`) |
| Grype | anchore/grype | Apache-2.0 | `escanear-imagenes.py` | `--fail-on`; corre sin actualizar su base |
| ssh-audit | jtesta/ssh-audit | MIT | `auditar-host.py`, desde afuera | `--dheat`, `--conn-rate-test`, `-T` |
| Lynis | CISOfy/lynis | GPL-3.0 (sólo se ejecuta) | **La corre una persona** en el servidor; `auditar-host.py` lee su reporte | — |
| OpenSCAP | OpenSCAP/openscap | LGPL-2.1 (sólo se ejecuta) | **La corre una persona** en el servidor (`oscap xccdf eval`); `leer-openscap.py` lee su resultado | `--remediate`, `oscap xccdf remediate`, un `generate fix` aplicado sin plan |
| Cliente OpenSSH y las herramientas base del servidor (`df`, `systemctl`, `timedatectl`, `journalctl`…) | Las del sistema | Las del sistema (sin relevar) | `salud-host.py` y el colector `operacion-de-servidores/assets/colector-salud.sh`, que una persona instala en el servidor | Comandos que no sean el colector: la identidad de lectura sólo puede correr ése |
| `@zereight/mcp-gitlab` | zereight/gitlab-mcp | MIT | El MCP de GitLab de cada persona (`integracion-gitlab-mcp/00-index.md`) | Versión `2.3.22` con su `integrity` del registro de npm; el servidor de escritura, nunca en modo `full` |

## Dónde está el resto

| Qué | Dónde |
|---|---|
| El método de desarrollo y sus guardarraíles | `cerebro-digital/configuracion-ia/skills/desarrollo/SKILL.md` |
| La bibliografía del método | `cerebro-digital/desarrollo/fuentes.md` |
| Las reglas y las barreras | `AGENTS.md` |
| De dónde salió cada idea de las funciones de arquitectura, despliegue, operación, seguridad y GitLab, y de la red | Las fuentes de cada sección del Cerebro (`cerebro-digital/arquitectura/`, `cerebro-digital/devops/`, `cerebro-digital/seguridad/`, `cerebro-digital/networking/`); el índice, en `cerebro-digital/configuracion-ia/referencias-externas/00-index.md` |
