# Incremento 6: reportes (RF-08), usuarios (RF-01), tablas tipo gridview y datos de demostración

Ejecución: 2026-12-15, PostgreSQL 18.7 (rol `dentagest_app`, esquema `dentagest`), Python 3.12, Django 5.2.20.

```
python -m coverage run -m pytest
292 passed in 75.45s
TOTAL 2874 sentencias, 36 sin cubrir, 99 %
```

Nuevas: `apps/reportes/tests/test_reportes.py` (14), `apps/usuarios/tests/test_usuarios.py` (25 con parametrizaciones), `apps/cuentas/tests/test_cargar_demo.py` (6), 3 de bitácora, 1 de pacientes y 2 de servicios (grilla y radios).
Se cambió el ejemplo de módulo sin implementar en `test_inicio.py` a Promociones, porque Reportes y Usuarios ya existen.

Casos límite: cobro el 31 de enero a las 23:30 en Guayaquil (ya es febrero en UTC: cuenta en enero), día sin cobros, año o fecha mal escritos, porcentaje de inasistencias sin citas, página 999 de la bitácora, contraseña corta o que no coincide, usuario repetido con otras mayúsculas, el Administrador intentando dar el rol Odontóloga, conceder o quitar «ver bitácora» o editar la cuenta de la odontóloga.

## Barrido completo antes del push (2026-12-15)
- 292 pruebas pasan, cobertura 99 %; `makemigrations --check` sin cambios; 0 migraciones pendientes; SQL de `01_esquema` regenerado (29 archivos); respaldo `backups/2026-12-14/dentagest_235022.sql`.
- Base desechable (`dentagest_barrido`, borrada al terminar) con `cargar_demo`: 50 pacientes, 694 citas y 438 cobros de demostración.
- Escritorio 1280 px y móvil 375 px: bitácora, pacientes (3 páginas), servicios, editar servicio con la lista abierta, cobros, cierre de caja, resumen anual, usuarios y su formulario. Sin desplazamiento horizontal.
- Permisos (código HTTP): odontóloga 200 en todo; administrador 403 en agenda, cobros, pacientes, reportes, bitácora y en la cuenta de la odontóloga, 200 en usuarios, servicios y horarios; sin rol 403 en todo menos inicio.
- Consola sin errores propios.
- Hallazgo corregido: en el teléfono el detalle de la bitácora caía bajo la columna de etiquetas; ahora todo el contenido de la celda va en la columna del valor.

Capturas: `bitacora_grilla.jpg`, `bitacora_movil.jpg`, `editar_otro_servicio.jpg`, `cierre_de_caja.jpg`, `reporte_anual.jpg`, `usuarios.jpg`.