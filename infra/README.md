# infra — el repositorio de infraestructura

El código de infraestructura (Terraform u OpenTofu, el `Dockerfile` y el `docker-compose`, los manifiestos de
Kubernetes, lo que fije [[decisiones#DEC-007 — Infraestructura, ambientes y entrega|DEC-007]]) vive en **su propio repositorio de git**, y se **clona acá adentro**,
igual que el backend en `back/` y cada front en `front/`. Esta carpeta no es el repositorio: es el lugar donde se lo
enchufa.

```bash
git clone <url-del-repo-de-infra> infra/<nombre-del-repo>
```

**En una subcarpeta, no en `infra/` directo**: `infra/` ya tiene este README, así que `git clone ... infra` falla.

Lo clonado **no se versiona en este repositorio** ([[decisiones#DEC-001 — El código de la aplicación no vive en este repositorio|DEC-001]]): el `.gitignore` de la raíz ignora todo
`infra/` salvo este README.

**Por qué se clona acá.** Con el código adentro, un asistente lee en una sola sesión las fichas de arquitectura del
Cerebro ([[infraestructura]], [[red]], [[ambientes]], [[vista-c4]]), las barreras de `AGENTS.md` y el código que las
implementa. El código **cita** las fichas, no las copia.

## Qué se puede hacer acá y qué no

Lo fija el **GATE de INFRAESTRUCTURA** de `AGENTS.md`, y el método está en la puerta
`arquitectura-e-infraestructura`:

- La IA escribe el código de infraestructura con el ciclo de `desarrollo` y corre lo que no toca la nube:
  `fmt` y los escáneres (`python -I bin/auditar-iac.py --repo infra/<nombre-del-repo>`). `validate` va después de
  `init -backend=false`, que baja proveedores de internet: ese paso lo corre la persona o el pipeline.
- El `plan` contra un ambiente real y el `apply` los corre **el pipeline**, y aprueba una persona con el resumen de
  `bin/resumir-plan.py`. `destroy`, `state`, `force-unlock`, `import` y una prueba que aplique, nunca la IA.
- El estado y el plan pueden traer secretos: no se versionan ni se publican.
