# Cómo se verifica cada CAMBIO, por modo

Parte de la skill `gestion-de-gitlab` (paso 3 de «Cómo se trabaja»): se lee al completar la línea **Verifica:** del
molde del CAMBIO exacto. El chequeo tiene que pasar a OK al volver a correr el comando.

| Modo | Verifica |
|---|---|
| `proyecto` | `python -I bin/auditar-gitlab.py proyecto --instancia <instancia> --ruta <grupo/proyecto>` |
| `grupo` | `python -I bin/auditar-gitlab.py grupo --instancia <instancia> --ruta <grupo>` |
| `runner` | `python -I bin/auditar-gitlab.py runner --config borrador/gitlab/<fecha>/config.toml` (la copia nueva, con el token tapado) |
| `instancia` | `python -I bin/auditar-gitlab.py instancia --instancia <instancia> --versiones borrador/gitlab/versiones-<fecha>.json` (lo corre una persona: pide un token de administrador) |
| `como-codigo` | `python -I bin/auditar-gitlab.py exportar --instancia <instancia> --ruta <ruta>` y `python -I bin/gitlab-como-codigo.py --export <la carpeta que informa>` (el chequeo de deriva pasa a OK; las variables y los ambientes protegidos se administran con rol Maintainer y la identidad de la IA no pasa de Developer: o los exporta una persona con su rol, o quedan SIN DATOS, nunca OK) |
