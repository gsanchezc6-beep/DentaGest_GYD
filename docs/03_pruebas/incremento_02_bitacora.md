# Incremento 2: bitácora (RF-10), barra lateral plegable y acceso a /admin

Ejecución: 2026-12-15, PostgreSQL 18.7 (rol `dentagest_app`, esquema `dentagest`), Python 3.12.16, Django 5.2.20.

```
python -m coverage run --source=apps,config -m pytest
62 passed in 15.95s
TOTAL 692 sentencias, 15 sin cubrir, 98 %
```

Nuevas: `apps/bitacora/tests/test_bitacora.py` (20) y 2 en `test_inicio.py`. La prueba de base de datos confirma que PostgreSQL rechaza UPDATE, DELETE y TRUNCATE directos sobre la bitácora.
Revisión manual: barra lateral se oculta y el estado se mantiene al recargar; /admin muestra la bitácora solo con «Vista».