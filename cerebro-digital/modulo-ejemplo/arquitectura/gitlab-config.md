---
id: gitlab-config
tipo: guia
estado: F-Draft
modulo: modulo-ejemplo
title: Configuración de GitLab como código — modulo-ejemplo
description: Lo que la configuración del proyecto en GitLab DEBERÍA tener (ajustes, ramas y tags protegidos, aprobaciones, ambientes protegidos y variables, sin valores), versionado. bin/gitlab-como-codigo.py lo compara con lo que la plataforma tiene y reporta la deriva; nunca la corrige.
tags: [arquitectura, gitlab, configuracion, modulo-ejemplo]
last_updated: 2026-12-01
author: "equipo"
---

# Configuración de GitLab como código — modulo-ejemplo

> Lo que **debería** tener el proyecto en GitLab, escrito y versionado. La plataforma no se toca desde acá: un
> script compara lo declarado con lo que tiene la plataforma y reporta la **deriva** como `HALLAZGO`:
> `python -I bin/gitlab-como-codigo.py --export borrador/gitlab/<fecha>/`.
> El export es la carpeta de respuestas guardadas de la API (la misma de `bin/auditar-gitlab.py --desde`) o un JSON
> con esas mismas claves. **Corregir la deriva no lo hace la IA**: tocar la protección es N3 (GATE de DESPLIEGUE);
> el cambio exacto lo aplica una persona, con el molde de [[gestion-de-gitlab]].
> Nace con **filas de molde**: mientras ninguna sección tenga una fila cargada, el script da `SIN DATOS`. Una
> sección sin filas no se compara (y el script lo dice). Una celda vacía o con `—` no se compara.

## Destino

| Instancia | Ruta del proyecto |
|---|---|
| `<https://host-gitlab>` | `<grupo>/<proyecto>` |

## Ajustes del proyecto

| Atributo (de la API) | Valor |
|---|---|
| `<only_allow_merge_if_pipeline_succeeds>` | `<true · false · un valor>` |

Atributos que el script conoce (los demás son `HALLAZGO`: probablemente mal escritos): `default_branch`,
`visibility`, `only_allow_merge_if_pipeline_succeeds`, `only_allow_merge_if_all_discussions_are_resolved`,
`autoclose_referenced_issues`, `remove_source_branch_after_merge`, `merge_method`, `squash_option`,
`ci_separated_caches`, `ci_forward_deployment_enabled`, `ci_allow_fork_pipelines_to_run_in_parent_project`,
`ci_pipeline_variables_minimum_override_role`, `restrict_user_defined_variables`,
`ci_push_repository_for_job_token_allowed`, `shared_runners_enabled`, y de las aprobaciones (Premium)
`merge_requests_author_approval` y `merge_requests_disable_committers_approval`.

## Ramas protegidas

| Rama | Empujan | Mergean | Force push | CODEOWNERS |
|---|---|---|---|---|
| `<main>` | `<No one>` | `<Maintainers>` | `<no>` | `<sí · — (Free)>` |

## Tags protegidos

| Tag | Crean |
|---|---|
| `<v*>` | `<Maintainers>` |

## Reglas de aprobación

| Regla | Aprobaciones requeridas |
|---|---|
| `<equipo>` | `<1>` |

## Ambientes protegidos

| Ambiente | Despliegan | Aprobaciones requeridas |
|---|---|---|
| `<produccion>` | `<Maintainers>` | `<1>` |

## Variables

| Variable | Protegida | Enmascarada | Ambiente |
|---|---|---|---|
| `<NOMBRE_DE_LA_VARIABLE>` | `<sí>` | `<sí>` | `<*>` |

Roles, como los escribe GitLab: `No one`, `Developers`, `Maintainers`, `Owners`, `Admins` (varios, separados por
coma). Sí y no: `sí`, `no`, `true`, `false`.

## Lo que este archivo no guarda

- **Ningún valor de variable, token ni secreto**: sólo el nombre de la variable y si está protegida y enmascarada.
  Una columna `Valor`, una celda `NOMBRE=valor` o algo con forma de token es `HALLAZGO`, y el valor no se repite.
- **Quién es cada persona**: los accesos van por rol; un acceso dado a un usuario, un grupo o una deploy key es
  deriva y lo mira una persona.
- **La protección misma**: vive en GitLab y la cambia una persona; esto dice qué debería haber.

_Últ. modif.: 2026-12-01 — @equipo — plantilla heredada del template (M-057)_
