# Repo destino por tarjeta

Parte de la skill `desarrollar-asignadas`: se lee en el paso 3, para decidir a qué repo va cada tarjeta antes de armar el plan del paso 4.

3. **Repo destino por tarjeta.** La lista de repos no está fija en esta
skill: se descubre en cada corrida, porque van a ir apareciendo más
(`<repo-front-1>`, `<repo-front-2>`, `<repo-infra>`, etc.).

**3.1 Descubrir los repos candidatos.**
- **Primero, la carpeta padre de este repo** (repos hermanos, que es
  como están clonados hoy: por ejemplo `<repo-back>`,
  `<repo-front>`): cada subcarpeta que sea un repo git
  (`git -C <carpeta> rev-parse --is-inside-work-tree`).
- **Después, adentro de este repo**, en `back/*`, `front/*` e `infra/*` (mismo
  chequeo). Es la convención documentada en `back/README.md` y
  `front/README.md`: el código se clona en `back/<repo>` y
  `front/<app>`.
- Dónde viven los repos de código es una **decisión abierta** (ver la
  tabla de decisiones abiertas de `references/sin-orca.md`); mientras
  tanto se aceptan las dos ubicaciones, sin aviso.
- De cada uno, anotar la ruta, el nombre de la carpeta y el remoto
  `origin` (el último tramo de la URL es el nombre real del repo en
  GitLab).
- Si un mismo repo (mismo remoto `origin`) aparece en los dos lugares,
  **preguntar** cuál usar.
- `orca repo list --json`: qué repos ya están registrados en Orca y con
  qué `id`. El `--repo id:<id>` del paso 6 sale de acá.
- **Excluir este repositorio** (el del Cerebro): es el del
  conocimiento, no el del código ([[decisiones#DEC-001 — El código de la aplicación no vive en este repositorio|DEC-001]]). Solo es
  destino si la tarjeta es explícitamente sobre el Cerebro o las skills.

**3.2 Buscar la evidencia en la tarjeta**, en este orden:
1. El campo **«Componente / repo:»** de la Descripción (plantilla de
   Tarea).
2. El **Área** (Area Path) y la **etiqueta**, si nombran un repo o una
   capa.
3. El **prefijo del título** («Backend -», «API -», «Front -»,
   «Infra -»…).
4. La **Historia padre**: si todas sus Tareas hermanas ya tienen repo, se
   muestra como pista, nunca como prueba.

**3.3 Decidir.**
- **Coincidencia exacta y única** entre la evidencia y el nombre de un
  repo descubierto → repo inferido. En el plan del paso 4 se muestra
  **de dónde salió** (por ejemplo: «Componente / repo: <repo-back>»).
- **Coincidencia aproximada** (un alias o un nombre viejo, por ejemplo
  «backend-monolito» → `<repo-back>`) → se muestra como
  **propuesta ⚠** con el porqué, y se confirma en el paso 4. No se da
  por buena en silencio.
- **Varias opciones, ninguna o evidencia contradictoria** (el título
  dice «Front» y el campo dice back) → **preguntar** por tarjeta, en
  criollo y con los repos descubiertos como opciones. Nunca repartir a
  ciegas.
- **La tarjeta nombra un repo que no está clonado** (ni en la carpeta
  padre ni en `back/` / `front/` / `infra/`) → avisar y preguntar (¿se clona?, ¿se deja para otra corrida?). No
  clonar por cuenta propia. Si **no existe en la plataforma** porque la app es nueva, va §3.4.
- **El repo está clonado pero no registrado en Orca** → avisar y
  preguntar antes de `orca repo add`.

**3.4 Repo que ya existe vs. app nueva sin repo.**
- **Ya existe en la plataforma** (GitLab, GitHub, Azure Repos): se clona
  como hoy, en `back/<repo>`, `front/<app>` o `infra/<repo>`, con un
  «sí» que nombra la URL y la carpeta. Nada más.
- **App nueva, sin repo todavía** (la Tarea de F-01/F-02/F-03 de
  `arquitectura/esqueleto-proyectos.md`, «Derivación a backlog»): el repo
  **nace local** y en este orden, cada paso en su propio turno:
  1. La IA **propone** `git init -b develop` en la carpeta exacta
     (`back/<repo>`, `front/<app>` o `infra/<repo>`) y espera un «sí» que
     **nombre esa carpeta**. Pregunta, en criollo: *«Esta app todavía no
     tiene repo. Propongo crearlo vacío, sólo en tu máquina, en
     `back/<repo-back>`, con la rama `develop`. No sale nada hacia
     afuera. ¿Lo creo?»*. La carpeta ya la ignora el `.gitignore` de
     este repo ([[decisiones#DEC-001 — El código de la aplicación no vive en este repositorio|DEC-001]]):
     el código no entra al Cerebro.
  2. **Commit inicial**, con su «sí»: un `README.md` mínimo (nombre de
     la app y para qué es, sin datos reales ni PHI). Sin él `develop` no
     tiene commits y `git worktree add` no puede salir de ella.
  3. **El remoto lo crea una persona** en la plataforma (proyecto,
     visibilidad). **La IA nunca crea el proyecto ni el remoto**, ni por
     MCP ni por API (GATE de GITLAB; G4): a lo sumo deja escrito qué
     crear y con qué nombre.
  4. Con la URL **que da la persona**, antes de `git remote add`, se
     verifica que esté dentro del **destino autorizado** de
     `arquitectura/gitlab.md` (si es GitLab, con `bin/auditar-gitlab.py`;
     si vive en GitHub u otra plataforma, la URL la da la persona y se
     anota tal cual). **Si no figura, se frena.** Con eso, la IA propone
     `git remote add origin <url>` y lo corre con un «sí». No inventa ni
     deduce la URL.
  5. El **primer push es de `develop`**, no de la rama de una Tarea:
     **`DEC-005` no lo cubre**; pide su propio «sí», en su turno, sobre
     lo que se publica (G4). Va **antes** de que la persona proteja
     `develop` en la plataforma; si ya está protegida, el push lo hace
     la persona. Las **credenciales** para el push las configura la
     persona; la IA no las toca (N3).
  6. Se anota en `arquitectura/esqueleto-proyectos.md` §«Repositorios
     objetivo»: nombre real, carpeta, URL del `origin` y Estado
     («local, sin remoto» → «con remoto»). Esa escritura en el Cerebro
     va por `cerebro-curator`, con su «sí».
- Recién con el repo creado corre el GATE de WORKTREE (la base, por lo
  general `develop`, se pregunta igual).
- Aviso: §3.4 crea el repo **adentro** (`back/`, `front/`, `infra/`),
  aunque §3.1 admite repos hermanos mientras dónde viven sea decisión
  abierta. Si el equipo decide hermanos, se pregunta la carpeta.

Si varias tarjetas del lote van a repos distintos, se reparten en
worktrees de su propio repo. El techo de paralelo (paso 6) es por
máquina, no por repo.
