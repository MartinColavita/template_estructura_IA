---
id: historial
tipo: indice
estado: F-Draft
modulo: general
title: "Historial del ecosistema: mejoras y revisiones de lotes cerrados"
description: Dónde quedan las filas cerradas de mejoras.md y los premortems y postmortems de los lotes cerrados; no se edita salvo para archivar, y lo lee bin/verificar-revisiones.py.
tags: [historial, mejoras, revisiones, ecosistema]
last_updated: 2026-12-02
author: "equipo"
---

# Historial del ecosistema

Lo cerrado sale de la vista diaria sin perder trazabilidad (M-089): ninguna `M-nnn` se borra.

| Qué | Dónde | De dónde viene |
|---|---|---|
| Mejoras cerradas (aplicadas, rechazadas, descartadas, cubiertas, absorbidas), mismo formato | [[mejoras-archivo]] | Las filas de [[mejoras]] cuando cierra su lote |
| Premortems y postmortems de lotes cerrados | `revisiones/` (esta carpeta) | `../revisiones/`, con `git mv` al cerrar el lote ([[revisiones]]) |

- **No se edita**, salvo para archivar: mover acá las filas y los documentos de un lote que cerró.
- **El control lo lee.** `python -I bin/verificar-revisiones.py` revisa lo archivado con las mismas reglas que lo
  vigente; una `M-nnn` en los dos registros, o un tema en las dos carpetas, es HALLAZGO.
- Los wikilinks van por nombre de archivo: mover un documento acá no los rompe.
