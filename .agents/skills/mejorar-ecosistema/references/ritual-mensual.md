# El ritual mensual

Parte de la skill `mejorar-ecosistema`: se lee cuando toca la revisión mensual del ecosistema, cuando la persona pide revisarlo entero, o cuando la tendencia dice PEOR.

## El ritual mensual (quince minutos)

```
python -B bin/medir-uso-skills.py --dias 60 --proyecto <ruta del núcleo>   # qué se usó, qué no, qué pesa
bash doctor/bin/doctor.sh --comparar                                         # cómo venimos
python -B bin/verificar-skills.py                                            # la especificación
/doctor                     (en Claude Code: skills, MCP y plugins sin uso frente a su costo; CLAUDE.md derivable)
/doctor prompt-audit        (en Claude Code: instrucciones viejas o contradictorias, con ediciones propuestas)
```

Lo que salga se convierte en propuestas, **de a una**, y se decide. Las dos herramientas de Claude Code informan
primero y piden confirmación antes de tocar: encajan en esta regla sin cambiarla.

## La tendencia, cada sesión (sin hacer nada)

Al cerrar una sesión de Claude Code, el hook `SessionEnd` corre `bin/registrar-sesion.py`: deja **una línea de conteos** en el
archivo `sesiones.jsonl` de `configuracion-ia/` (skills usadas, veredictos con sus bloqueantes y SIN DATOS, fricciones
reportadas por los agentes, Tareas terminadas y fallidas, preguntas que frenaron, errores de script, duración). Nunca
texto, nunca datos de personas. Al abrir la siguiente, el hook `SessionStart` muestra la frase de `bin/tendencia.py`:

```
[tendencia] Ultimas 5 sesion(es): MEJOR que las 5 anteriores. Mejora: bloqueantes por veredicto 0,4 -> 0,0; fricciones por sesion 6,0 -> 2,0.
```

**Cuando dice PEOR**, esta skill mira qué cambió entre las sesiones buenas y las malas (qué skills se usaron, qué
veredictos, qué fricciones) y propone **un** ajuste, como siempre: la persona decide, nada se aplica solo. Lo único que
se escribe sin preguntar es la línea de métricas. Los hooks viajan en el `settings.json` de la carpeta `.claude/` (sin secretos) y
`bin/instalar.py` avisa si faltan. Detalle completo: `python bin/tendencia.py` (sin `--breve`).
