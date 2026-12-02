# Secciones del borrador de cada módulo (fase 2)

Parte de la skill `absorber-aplicacion`: se lee en la fase 2, antes de completar `borrador/absorcion/<fecha>/02-<modulo>.md`. Cada ítem va con su origen (`archivo:línea`, test, commit) y su marca de confianza.

| Sección del borrador | Qué va | Cómo se detecta | Destino en el Cerebro |
|---|---|---|---|
| **Entidades y estados** | Los sustantivos del negocio y sus ciclos de vida | Modelos, tablas, enums, transiciones en el código y en los tests | `funcional/<ficha>.md` (glosario y estados) |
| **Roles y permisos** | Quién puede hacer qué | Anotaciones de seguridad, chequeos de rol, pantallas por perfil | `funcional/<ficha>.md` |
| **Reglas candidatas** `⚠` | Validaciones, cálculos, condiciones, límites | Validaciones, ramas condicionales, aserciones de tests | `funcional/<ficha>.md` como `RN-<MOD>-nnn` **sólo si el humano la confirma** |
| **Flujos** | Los casos de uso de punta a punta | Endpoints, pantallas, jobs, colas | `funcional/<ficha>.md` con su bloque `## Derivación a backlog` propuesto `⚠` |
| **Integraciones** | Con qué sistemas habla y cómo | Clientes HTTP, colas, bases, archivos | `contexto.md` §Integraciones |
| **Decisiones implícitas** | Lo que el código decidió sin que nadie lo escribiera | Estructura, patrones, librerías, convenciones | `arquitectura/decisiones.md` como `DEC-nnn` `⚠` |
| **Mapa de lo que existe** | Módulos, qué expone cada uno, integraciones y ambientes reales | Inventario, contratos, pipeline, lectura de un flujo | `aplicacion/mapa.md` |
| **Deuda y riesgos** | Lo que está mal o frágil | TODO/FIXME, tests ausentes, duplicación, secretos en el repo | `aplicacion/deuda.md` (`DT-nnn`) y la tabla de [[planificar-modernizacion]] |
| **Dudas** | Lo que el código no contesta | Comportamientos sin test, ramas muertas, nombres ambiguos | `pendientes.md` |
