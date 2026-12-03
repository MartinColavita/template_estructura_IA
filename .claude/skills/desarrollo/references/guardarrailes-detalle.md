# Guardarraíles G5 y G6 — el detalle

Parte de la skill `desarrollo`: se lee cuando el proyecto envuelve un estándar o skills externas (G5) o cuando se
duda en qué lenguaje escribir un test, un script o algo del pipeline (G6).

## G5 — Lo externo se declara, con hash y detector de deriva

**Sólo aplica si el proyecto envuelve un estándar externo**; el template no trae el detector: se agrega
junto con la primera dependencia declarada, como dice `DEPENDENCIAS-EXTERNAS.md`. Si el proyecto sigue
skills de terceros, se declaran en `DEPENDENCIAS-EXTERNAS.md` con el hash
de árbol de cada una. **Importa más con el mecanismo de "leer del servidor", no menos:** como el
contenido se lee siempre actualizado, lo que puede quedar viejo son **nuestras correcciones**. Un
detector de deriva (comparar los hashes de hoy contra el ancla declarada) se corre una vez por
mes y devuelve **OK / HALLAZGO / SIN DATOS**; `SIN DATOS` no es OK. El ancla vive en el
manifiesto y en el script que compara: actualizarla es actualizar los dos.

## G6 — Por qué el lenguaje lo pone el repositorio

> En el proyecto de origen de este template entraron dos scripts en otro lenguaje
> para probar el pipeline: sumaron un requisito más, activaron un job del template que falló y
> quedaron fuera del runner de tests, así que no protegían nada.
