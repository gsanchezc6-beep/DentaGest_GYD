# Incremento 5: cobros (RF-06, RF-11), listas con búsqueda y edición de servicios

Ejecución: 2026-12-15, PostgreSQL 18.7 (rol `dentagest_app`, esquema `dentagest`), Python 3.12, Django 5.2.20.

```
python -m coverage run -m pytest
242 passed in 49.08s
TOTAL 2243 sentencias, 31 sin cubrir, 99 %
```

Nuevas: `apps/cobros/tests/test_cobros.py` (37 casos con parametrizaciones), 3 pruebas de servicios (botón Editar, selector para cambiar de servicio, precio con punto decimal) y 1 de agenda (listas con búsqueda).
Se reemplazó el ejemplo de módulo sin implementar en `test_inicio.py` (de Cobros a Reportes) porque Cobros ya existe.

Casos límite: ejemplo del requisito (consulta 5 + dos resinas extensas 25 → 52,50), subtotal elegible 49,99 (sin descuento), 50,00 (con descuento), 50,10 (descuento 2,51 por redondeo), precio «desde» bajo el mínimo, «por valoración» vacío, 0 o negativo, cantidad 0, negativa, vacía o con letras, cobro sin servicios, segundo cobro de la misma cita, cita atendida, cancelada o con inasistencia, sesión de otro paciente.

## Barrido completo antes del push (2026-12-15)
- 242 pruebas pasan, cobertura 99 %; `makemigrations --check` sin cambios; 0 migraciones pendientes; SQL de `01_esquema` regenerado (29 archivos, uno por migración); respaldo `backups/2026-12-14/dentagest_223157.sql`.
- Revisión en una base desechable (`dentagest_barrido`, borrada al terminar) con 42 pacientes. Escritorio 1280 px y móvil 375 px: agenda, cobrar, cobros del día, servicios, editar servicio. Sin desplazamiento horizontal.
- Prueba manual: escribir «jose ced» deja una sola coincidencia y Enter la elige; cobro de limpieza + dos resinas extensas muestra subtotal 65,00, descuento 3,25 y total 61,75, y el servidor guarda lo mismo; elegir «orto» en «Editar otro servicio» abre la edición de Ortodoncia.
- Permisos (código HTTP): odontóloga 200 en todo; administrador y superusuario-administrador 403 en agenda, cobros y pacientes, 200 en servicios y horarios; sin rol 403 en todo menos inicio.
- Consola sin errores propios (solo los 403 esperados de la prueba de permisos).
- Hallazgo corregido: al editar un servicio con precio, el campo salía vacío porque el precio iba como «80,00» y un campo numérico no acepta coma; guardar obligaba a escribirlo de nuevo. Ahora va como «80.00» (prueba de regresión añadida).

Capturas: `lista_con_busqueda.jpg`, `cobro_formulario.jpg`, `cobros_del_dia.jpg`.