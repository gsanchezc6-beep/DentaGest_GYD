# Incremento 3: pacientes (RF-02) y ajustes del admin

Ejecución: 2026-12-15, PostgreSQL 18.7 (rol `dentagest_app`, esquema `dentagest`), Python 3.12.16, Django 5.2.20.

```
python -m coverage run --source=apps,config -m pytest
104 passed in 21.59s
TOTAL 1030 sentencias, 14 sin cubrir, 99 %
```

Nuevas: `apps/pacientes/tests/test_pacientes.py` (40 casos con parametrizaciones) y `test_permisos_en_espanol`.
Casos límite: cumple 18 hoy (adulto), cumple 18 mañana (menor), nacido el 29 de febrero, teléfonos con 9 u 11 dígitos, que no empiezan en 09, con letras o con +593.
Revisión manual: el bloque del representante aparece solo para menores; errores en rojo junto a cada campo; sin desplazamiento horizontal a 375 px (`paciente_menor_validacion.jpg`). Contraste del admin revisado con un script en 5 pantallas, sin textos bajo 4,5:1 (`admin_contraste_permisos.jpg`).
## Barrido completo antes del push (2026-12-15)
- 106 pruebas pasan, cobertura 99 %; `makemigrations --check` sin cambios; 0 migraciones pendientes; SQL de `01_esquema` al día (una por migración).
- Revisión visual en una base desechable (`dentagest_barrido`, borrada al terminar) con 5 perfiles: sin sesión, odontóloga, administrador, sin rol y superusuario-administrador; escritorio 1280 px y móvil 375 px. Sin desplazamiento horizontal ni imágenes rotas; consola sin errores propios (solo las respuestas 403 esperadas).
- Hallazgos corregidos: página 403 en inglés → página propia en español (también 404); lista de pacientes en móvil con columnas ocultas y nombre enlazado; botón «Nueva cita» marcado como «Próximamente».
