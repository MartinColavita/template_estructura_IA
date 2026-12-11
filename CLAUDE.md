# CLAUDE.md — reglas del repo (Claude Code)

Importa las reglas del ecosistema; las skills se descubren solas desde `.claude/skills/` (instalación, espejos y cómo carga cada herramienta: `INSTALACION.md`).

@AGENTS.md

## Modelos por tipo de trabajo (Claude Code)

Default del equipo (`.claude/settings.json`). Skills y agentes no copian un modelo: se pasa explícito al lanzar.

| Trabajo | Quién | Modelo | Esfuerzo |
|---|---|---|---|
| Análisis, planificación, decisiones, conversación | Sesión principal | `claude-opus-5-5` | medio (alto con `/effort high`) |
| Planificación delegada (arquitectura, orquestación) | Sub-agente | `claude-opus-5-5` | alto |
| Programar en un worktree | Worker | `claude-sonnet-5-5` | alto |
| Redacción en lote, requisitos, curaduría, auditorías, revisión de código | Sub-agente | `claude-sonnet-5-5` | alto (Opus medio si es crítico) |
| Buscar, leer, resumir | Sub-agente (Explore) | `claude-haiku-5-5` | alto |
| Sub-agente sin modelo asignado | — | `claude-sonnet-5-5` (`CLAUDE_CODE_SUBAGENT_MODEL`) | — |

Antes de lanzar un worker o sub-agente se anuncia trabajo, modelo y esfuerzo, explícitos según la tabla (a un
sub-agente, el alias: `opus`, `sonnet`, `haiku`; si se aparta, dice por qué); `claude-fable-5-2`, sólo a pedido.
Es un default: cada persona lo cambia sin commitear (`/model`, `.claude/settings.local.json`, `ANTHROPIC_MODEL`;
`INSTALACION.md`) y la IA respeta lo que eligió.
