# Evidencias por Tarea

Una carpeta por Tarea del tablero, con una evidencia por corrida, identificada por **número de Tarea,
fecha y ambiente**:

```
evidencias/
  12/
    12_2026-11-05_12-57-16_local.html   informe autocontenido: capturas y videos incrustados
    12_2026-11-05_12-57-16_local.json   resumen para la IA
```

- **Quedan solo en local: no se versionan.** Git ignora todo lo de esta carpeta salvo este README.
  El archivo histórico es la **tarjeta del tablero** (el de `DEC-006`), donde la IA adjunta el HTML, con un «sí» sobre lo
  que se publica (regla G4).
- **Qué se publica, según dónde se corrió:** en `local`, el comentario completo y el informe adjunto (si el tablero deja adjuntar); en `desa`, un comentario reducido sin adjunto (el completo sólo con una corrida pedida con datos de prueba); en una corrida `externa` o de ambiente desconocido, siempre el reducido, sin adjunto, ni con un «sí»; en una tarjeta congelada (en un sprint y con un estado distinto del inicial), sólo el comentario. Lo decide `evidencia-resumen.mjs` y las reglas de `AGENTS.md` del proyecto.
- **Se generan a pedido**, con `npm run evidencia -- <número de Tarea>` (atajos: `--lento`,
  `--rapido`, `--sin-pantalla`). Corre las pruebas que llevan `#<número>` en sus títulos. Las
  corridas comunes (`npm test`) no dejan nada acá: van a `resultados/`.
- **Qué pruebas son de la Tarea:** las que tienen `#<número>` en algún título (el `describe` o la
  prueba). Una prueba con dos números cuenta para las dos Tareas. Lo prolijo es un solo número, en el
  `describe`. La Historia no cuenta: su número va en un comentario, no en un título.
- **El ambiente va en el nombre** y en grande arriba del informe («Probado en …»):
  - `local`: back y front de esta máquina, con datos de prueba.
  - `desa`: el primer ambiente desplegado (`AMBIENTE=desa`).
  - `externo`: corrida desde esta máquina contra una URL de otro lado (`E2E_BASE_URL`, o el front
    local contra un back remoto por `E2E_API_URL`). No es la prueba local de datos de prueba ni la
    prueba formal en un ambiente, y el diagnóstico con IA queda apagado.
- **El HTML se abre solo**, sin otra carpeta al lado: es el archivo para adjuntar a la tarjeta.
- **La carpeta se puede cambiar** con `E2E_CARPETA_EVIDENCIAS` en el `.env`.

## El JSON

| Campo | Qué tiene |
|---|---|
| `formato` | Versión del formato del JSON (hoy `2`). Sin este campo es una evidencia anterior: su `resultado` puede no coincidir con las reglas actuales (ver abajo) |
| `tarea`, `fecha` | Número de Tarea y fecha de la corrida, en UTC (ISO). El nombre del archivo lleva la hora local |
| `resultado` | `aprobada`: todas las ejecutadas pasaron y ninguna quedó pendiente. `con-pendientes`: ninguna falló, pero alguna quedó sin ejecutar (`test.fixme` / `test.skip`). `fallida`: alguna falló, o la corrida no arrancó, se cortó o terminó con errores. `sin-ejecutar`: no corrió ninguna |
| `ambiente`, `ambienteClave` | Nombre del ambiente y su clave: `local`, `desa` o `externo` (`sin-ambiente` si el informe no recibió el ambiente: no habilita un cierre) |
| `pruebas` | `total`, `aprobadas`, `fallidas`, `pendientes` |
| `detalle[]` | Una línea por prueba (`prueba`, `resultado`). Si falló, su diagnóstico completo: `diagnostico` (resumen), `donde` (`test`, `front`, `back`, `datos`, `ambiente` o `desconocido`), `confianza`, `causa`, `solucion` (los pasos), `verificar` y `origenDiagnostico` (`Claude (haiku)`, `Gemini (…)` o `reglas`) |
| `errores` | Solo si la corrida tuvo errores que no son de una prueba (por ejemplo, el back no arrancó). En ese caso hay evidencia aunque no haya corrido ninguna prueba |
| `advertencias` | Avisos para quien carga la evidencia (por ejemplo, un HTML de más de 40 MB, que puede superar el límite de adjuntos del tablero) |
| `informe`, `bytesInforme` | Nombre del HTML (en la misma carpeta) y su tamaño |

- **La evidencia más nueva** de una Tarea es la de `fecha` más alta (comparada como fecha). El
  nombre también ordena: la fecha va justo después del número, y si dos corridas caen en el mismo
  segundo, la segunda lleva una letra pegada a la hora (`…_12-57-16b_local`), que ordena después.
- **Las anteriores al formato 2** (sin el campo `formato`) no sirven para decidir un cierre. En algunas
  `resultado` decía «aprobada» con pruebas pendientes, y las más viejas no tienen ambiente.

## El resumen para la IA

`node scripts/evidencia-resumen.mjs <tarea> --desde <fecha ISO UTC>` elige la evidencia
de esa corrida (la más nueva con `fecha` posterior al inicio) y devuelve, en JSON:

- **`evidencia`:** la del `.json`, más `resultadoEfectivo`, `titulo` (En verde, Con pendientes, Con
  fallas, Sin ejecutar o No arrancó), la ruta absoluta del HTML, su tamaño y la fecha en hora de Argentina.
  Para las evidencias anteriores, el resultado se recalcula con las cifras.
- **`propuestaDeCierre`:** `permitida` y los `motivos` si no se puede proponer: resultado distinto de
  «En verde», errores, corrida externa, ambiente desconocido, o **la corrida no fue en `desa`**: el cierre se
  propone solo con la prueba en el ambiente desplegado. Una corrida en local se puede cargar igual, y su
  comentario dice «a la espera de la prueba en el ambiente desplegado (DESA)». Las Tareas de desarrollo,
  sus Merge Requests y sus pendientes los revisa la IA aparte. (`--pide-desa` se sigue aceptando, pero ya no cambia nada.)
- **`adjuntarRecomendado`:** en falso si la corrida no arrancó (el HTML no tendría pruebas), si el HTML no
  está o si se pidió `--sin-detalle`.
- **`comentarioHtml` y `comentarioMarkdown`:** el mismo comentario para la tarjeta, con todo escapado, en el formato
  que muestra el tablero de `DEC-006` (HTML o Markdown).
- **`candidatos`:** todas las evidencias de la Tarea, de la más nueva a la más vieja.

Sin `--desde`, toma la más nueva. Con `--archivo <nombre.json>`, una puntual. Con `--sin-adjunto`, el
comentario no menciona ningún archivo adjunto. **Fuera de local el comentario sale reducido por defecto**: sin adjunto, sin el
detalle de las fallas, sin los motivos de las pendientes y sin el texto de los errores. En `desa` las pruebas
usan los datos de la base del ambiente, y todo eso (más las capturas y los videos del HTML) puede traerlos.
`desa` sale completo, con adjunto, sólo con `--datos-de-prueba`: una corrida pedida con datos de prueba y
confirmada así por la persona. Una corrida externa o de ambiente desconocido sale siempre reducida.
`--sin-detalle` pide el reducido también en local. El cierre se propone igual en `desa` si todo pasó: no
depende del adjunto. Quedan el ambiente,
la fecha, las cifras, cada prueba con su resultado y el nombre de la evidencia, que queda sólo en local.
Si `--desde` o `--archivo` vienen sin valor (por ejemplo,
una variable de la terminal que quedó vacía), da `ERROR` en vez de tomar la más nueva: el valor se pega
literal. Se lee por la terminal,
así que anda aunque esta carpeta esté ignorada por git (Gemini no lee archivos ignorados con su
herramienta de archivos).
- **Sin datos reales en local:** en local se usan los datos de prueba del back.
