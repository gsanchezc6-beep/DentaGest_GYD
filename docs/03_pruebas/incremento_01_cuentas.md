# Incremento 1: cuentas, roles y acceso (RF-01, RNF-03)

Ejecución: 2026-12-14, PostgreSQL 18.7, Python 3.12.16, Django 5.2.20.

```
python -m coverage run --source=apps,config -m pytest -v
26 passed in 8.75s
TOTAL 273 sentencias, 9 sin cubrir, 97 %
```

Casos: `apps/cuentas/tests/test_login.py` (15) y `apps/cuentas/tests/test_recuperar_clave.py` (11). Detalle por requisito en [../trazabilidad.md](../trazabilidad.md).