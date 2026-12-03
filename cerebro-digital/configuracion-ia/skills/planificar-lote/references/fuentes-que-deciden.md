# Qué se decide sin preguntar (fuentes, en orden)

Parte de la skill `planificar-lote` (§«Qué se decide sin preguntar»): se lee en la Fase 0, al clasificar cada duda en
F, R o P, y cada vez que se duda si algo se pregunta.

| # | Fuente | Qué decide |
|---|---|---|
| 1 | **El Cerebro** (`[RN-…]`, `[DEC-…]`, pendientes resueltos, decisiones del día en la ficha) | Reglas, estados, datos, decisiones ya tomadas |
| 2 | **La maqueta vigente**: la que la ficha cita en `fuente_maqueta` | Comportamiento de pantalla: textos, botones, avisos, estados vacíos, formatos, orden de campos, paginación. Una maqueta «propuesta» o que ninguna ficha cita no decide. **Si contradice una regla del Cerebro, gana el Cerebro** y se avisa en el cierre |
| 3 | **Lo que el humano ya respondió**, en esta conversación o en el arranque | Lo respondido no se vuelve a preguntar |
| 4 | **Los contratos ya cargados** (Tareas hermanas, el back que consume el front) | Nombres, códigos, formas |
| 5 | **La recomendación técnica** de la IA, cuando hay una clara | Partición, nombres internos (clases, rutas, nombres de test), patrones del esqueleto. Se aplica y se lista para que el humano la vete. **No decide** códigos HTTP, códigos de error, números de regla ni valores de negocio, y no se guarda en el Cerebro como decisión |
