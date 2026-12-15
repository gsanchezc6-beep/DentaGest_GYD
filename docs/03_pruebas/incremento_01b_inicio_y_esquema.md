# Incremento 1b: página principal (P-02) y esquema propio

Ejecución: 2026-12-15, PostgreSQL 18.7 (rol `dentagest_app`, esquema `dentagest`), Python 3.12.16, Django 5.2.20.

```
python -m coverage run --source=apps,config -m pytest
40 passed in 7.71s
TOTAL 390 sentencias, 9 sin cubrir, 98 %
```

Nuevas: `test_inicio.py` (10) y `test_esquema.py` (2). Revisión manual en Chrome a 1024 px y 375 px: sin desplazamiento horizontal; el menú lateral se abre como panel en móvil.
Evidencia: `inicio_p02.jpg`, `inicio_p02_menu_movil.jpg`.