# Auditoría independiente, premortem y postmortem

Parte de la skill `mejorar-ecosistema`: se lee al aplicar un cambio, al pedir una auditoría, y al abrir o cerrar un
lote de mejoras.

> El núcleo del método (`AGENTS.md`, regla 8.1): **quien construye no certifica.** Todo cambio del **ecosistema**
> (reglas, skills, scripts de `bin/`) pasa por una auditoría de **otro agente, con contexto limpio y en sólo lectura**,
> antes de darse por hecho. Un lote de mejoras **empieza con un premortem y cierra con un postmortem**, que quedan en
> `cerebro-digital/configuracion-ia/revisiones/` (moldes e `index.md` ahí mismo); al cerrar el lote, los dos pasan a
> `historial/revisiones/` y sus filas de `mejoras.md`, a `historial/mejoras-archivo.md`. Lo controla
> `bin/verificar-revisiones.py`. El **código de la aplicación** no entra por acá: sigue con `DEC-005` y `DEC-006`
> y el método de `desarrollo`.

## Por qué es el mejor chequeo

Quien construyó ya sabe qué quiso hacer y lee eso, no lo que escribió. Un agente con contexto limpio lee lo que hay.
Caso real, en la Puerta de Skills: el primer resultado daba **98,7 %** de aciertos y la auditoría lo **descartó**,
porque la prueba le daba pistas al modelo; medía la prueba, no la skill. Y un **premortem** («ya fracasó: ¿por qué?»)
cambió el diseño **antes** de construirlo, cuando cambiarlo costaba un párrafo y no una semana.

## El ciclo de una mejora

1. **Construye** un agente, con la prueba primero y vista en rojo (un script sin prueba no se cambia).
2. **Audita otro agente**: contexto limpio, sólo lectura, sin la conversación de quien construyó. Es el mismo
   principio del Juez de [[cerebro-orquestador]] (`references/orquestacion-de-sub-agentes.md`, «Revisión
   adversarial») y de «Quien verifica ≠ quien produce» de [[orquestador-desarrollo]], aplicado al ecosistema.
   - **Con subagentes** (Claude Code, opencode): un subagente nuevo, en sólo lectura; otro motor si hay dos, el mismo
     con contexto nuevo si hay uno, declarado.
   - **Sin subagentes** (Gemini CLI, Antigravity): **una sesión nueva** de la herramienta, con la misión de
     auditoría pegada entera y la orden de no modificar nada.
   - **Sin ninguna de las dos**: no se auditó. La fila queda `aplicada AAAA-MM-DD · sin auditoría independiente`, que
     el control cuenta como **SIN DATOS**, nunca como auditada. Quien construyó no se audita a sí mismo.
3. **Se corrigen** los hallazgos; si alguno fue alto o crítico, se audita de nuevo.
4. **Recién entonces** se sube, y la fila de `mejoras.md` lo dice en su Estado (ver «Cómo se anota»).

## Cómo se pide la auditoría

**Qué recibe el auditor** (la misión es su único contexto):

- **El qué y el porqué**: el pedido original, la fila `M-nnn`, los archivos tocados (o el diff) y cómo se corren las
  pruebas.
- **Nunca la conclusión** de quien construyó («está bien», «ya lo probé», «el número dio 98 %»). Un auditor al que se
  le entrega la hipótesis tiende a devolverla confirmada.
- El idioma (español de Argentina) y la orden de **no modificar nada**.

**Qué tiene que hacer:**

- **Buscar problemas reales**, no estilo: lo que rompe, lo que mide mal, lo que deja pasar.
- **Probar mutantes**: romper a propósito el código (sacar una condición, invertir una comparación, borrar una
  línea) **siempre en una copia fuera del repositorio**, nunca en el árbol de trabajo, y ver si la prueba se pone en
  rojo. Un mutante que sobrevive es un caso que la prueba no cubre.
- **Buscar «OK sin datos»**: un control que da OK cuando no pudo mirar (archivo que falta, tabla con otro formato,
  cero filas, error tragado). Lo que no se pudo mirar es `SIN DATOS`, nunca OK.
- **Probar con formatos y datos reales**: el registro, las fichas y los archivos como están en el repositorio (BOM,
  listas en bloque, celdas con negritas, estados encadenados), no sólo los del fixture que escribió quien construyó.
- **Ver que no se salte una barrera ni un GATE** de `AGENTS.md`: que el cambio no escriba, publique ni toque algo
  que pide un «sí», y que no abra un camino para que otro lo haga.
- **Contrastar lo dicho con lo hecho**: lo que dicen el reporte, la skill o el commit contra lo que hacen los
  archivos (conteos, rutas, casos que «se probaron»).
- **Ver si la prueba ayuda**: que no le pase la respuesta a lo que mide.
- **Sin datos de personas ni secretos** en los casos de prueba ni en los fixtures: datos de mentira, siempre.

**Qué tiene que devolver:**

| Gravedad (crítica · alta · media · baja) | `archivo:línea` | Qué pasa | Cómo se arregla |
|---|---|---|---|

y un **veredicto**: `OK` (sin hallazgos de gravedad media o más), `HALLAZGO` (con la lista) o `SIN DATOS` (qué no
pudo mirar y por qué). Más los mutantes probados: cuántos, cuáles murieron, cuáles sobrevivieron.

El informe crudo va a `borrador/`; al registro va la línea del Estado, y al postmortem del lote, su línea.

## Cómo se anota en `mejoras.md`

En la columna **Estado**, después de `aplicada AAAA-MM-DD`, separado con `·`:

| Lo que pasó | Lo que se escribe | Qué dice el control |
|---|---|---|
| Sin hallazgos | `auditada (OK)` | OK |
| Con hallazgos, corregidos | `auditada (HALLAZGO: 2 medios, corregidos; re-auditada OK)` | OK |
| Con hallazgos sin corregir | `auditada (HALLAZGO: 1 alto) sin corregir` | HALLAZGO |
| El auditor no pudo mirar | `auditada (SIN DATOS: <qué faltó>)` | SIN DATOS |
| No hubo otro agente ni sesión nueva | `sin auditoría independiente` | SIN DATOS |

`revisión independiente (<veredicto>)` vale igual que `auditada (<veredicto>)`. Sin el veredicto entre paréntesis,
o con «no», «sin», «falta», «pendiente» o «no fue» delante, no cuenta. El estado de la fila es el **primer verbo** de
cada tramo (`aceptada 2026-12-01 · aplicada 2026-12-03 · auditada (OK)` es aplicada; `rechazada: ya está aplicada`
es rechazada); se escribe con las palabras de la lista (propuesta, aceptada, rechazada, pospuesta, diferida, aplicada,
descartada, cubierta, absorbida, en curso): un sinónimo («hecha», «terminada») el control no lo reconoce.

## Antes y después de aplicar

- **Antes de escribir una regla, se busca dónde vive ya el tema** y se elige una sola fuente; el resto, punteros (`M-009`).
- **Lo que se afirma de una herramienta externa** (permisos, flags, comportamiento) se verifica en su documentación
  oficial y se cita.
- **Antes de publicar, la auditoría** de arriba, que mira corrección, y sobregiro y redundancia.
- **Un archivo generado** (`INFORME-ESQUELETO.html`) se regenera con su script; nunca a mano.

## Premortem: al empezar un lote

Molde: `cerebro-digital/configuracion-ia/revisiones/molde-premortem.md`; se copia como
`AAAA-MM-DD-premortem-<tema>.md`, con las `M-nnn` del lote en el frontmatter (`mejoras: [M-014, M-015]`).

**Toda mejora aplicada desde el 2026-12-01 tiene que estar en un lote** (nombrada por un premortem, o por un
postmortem si el lote no empezó con uno): una mejora suelta, aunque sea una sola, se anota igual con su premortem
corto. Así no se saltea la regla no escribiendo nada.

1. **Qué se va a hacer**: el lote, el objetivo en una frase, quién construye y quién audita.
2. **Imaginemos que fracasó: por qué**: causas concretas, cada una con probabilidad, impacto y la señal temprana que
   la delataría. Conviene que otro agente sume causas sin leer las ya escritas.
3. **Qué se cambia en el diseño** por cada causa, o por qué se acepta el riesgo.
4. **Cómo se va a medir**: el número que dice que salió bien, con qué script se mide y el umbral para frenar.

## Postmortem: al cerrar el lote

Molde: `cerebro-digital/configuracion-ia/revisiones/molde-postmortem.md`; se copia como
`AAAA-MM-DD-postmortem-<tema>.md`, con el **mismo tema** que el premortem, y se llenan **todos** los `<…>`.

1. **Qué se planeó y qué pasó**, con números (antes → después, casos, mutantes).
2. **Qué se descartó y por qué**, con la evidencia.
3. **Qué salió mal y su causa**, sin culpar personas.
4. **Qué se aprendió**; lo que vale para siempre se propone como `M-nnn` (de a una, como siempre).
5. **Qué queda pendiente**, con su `M-nnn`.
6. **Auditorías hechas**: una línea por auditoría, con su veredicto (`OK` · `HALLAZGO` · `SIN DATOS`). «Ninguna» no
   es una auditoría.

## Qué controla el script

`python -I bin/verificar-revisiones.py` (0 OK · 1 HALLAZGO · 2 SIN DATOS):

- Cada fila de `mejoras.md` aplicada desde el **2026-12-01** (cuando entró la regla) dice su auditoría con veredicto
  en la columna Estado (tabla de arriba) y está en un lote. Lo anterior no se exige.
- Cada lote cerrado (todas sus `M-nnn` en estado final: aplicada, rechazada, descartada, cubierta o absorbida) tiene
  su postmortem, que las nombra a todas, no tiene huecos del molde y trae al menos una auditoría con veredicto.
- Lee también lo archivado (`historial/mejoras-archivo.md` e `historial/revisiones/`) con las mismas reglas; una
  `M-nnn` en los dos registros, o un tema en las dos carpetas, es HALLAZGO.
- Una fila que no puede leer (celdas de menos, ID con adornos) es HALLAZGO; un registro sin filas, SIN DATOS.
- No mira si la auditoría fue independiente de verdad ni si el premortem es bueno: eso es criterio, y lo confirma una
  persona.
