# Qué queda dónde

Parte de la skill `gestion-de-gitlab`: se lee al guardar una salida, un cambio exacto o una ficha, para saber a dónde va cada cosa.

| Qué | Dónde |
|---|---|
| La salida del script, los cambios exactos en curso, la lista de versiones vigentes | `borrador/gitlab/<fecha>/` (nunca se versiona) |
| La ficha «GitLab del proyecto» (destino, plan, runners por alias, identidades, última auditoría) y `DEC-010` | El Cerebro, **sólo por `cerebro-curator`**, con el «sí» de la persona |
| Lo que la configuración de GitLab debería tener (`gitlab-config.md`) y el mapeo de GitLab como tablero (`gitlab-tablero.md`) | El Cerebro, **sólo por `cerebro-curator`**, con el «sí» de la persona |
| Los moldes de descripción de Merge Request y de CODEOWNERS ([assets/](../assets/merge-request-default.md)), el pipeline | El repositorio de código, por [[desarrollo]] |
| La configuración de GitLab misma | GitLab: la cambia una persona |
