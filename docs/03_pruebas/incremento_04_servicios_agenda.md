# Incremento 4: servicios (RF-03), agenda (RF-04) y botones unificados

Ejecución: 2026-12-14, PostgreSQL 18.7 (rol `dentagest_app`, esquema `dentagest`), Python 3.12, Django 5.2.20.

```
python -m coverage run -m pytest
201 passed in 41.27s
TOTAL 1843 sentencias, 24 sin cubrir, 99 %
```

Nuevas: `apps/servicios/tests/test_servicios.py` (48 casos con parametrizaciones) y `apps/agenda/tests/test_agenda.py` (47 casos).
Se reemplazaron dos pruebas de inicio porque cambió el requisito, no el resultado esperado: «Nueva cita» ya no es «Próximamente» (ahora enlaza a la agenda) y el ejemplo de módulo sin implementar pasa de Agenda a Cobros.

Casos límite: cita que termina justo al cerrar (se acepta), cita que cruza el almuerzo (se rechaza), citas seguidas 10:00–10:30 y 10:30–11:00 (no se cruzan, rango `[)`), reprogramar en su mismo horario (no choca consigo misma), horario de citas canceladas o con inasistencia (queda libre), inserción directa superpuesta (la base la rechaza), fecha mal escrita en la vista (usa hoy), precio con tres decimales, servicio «desde» marcado elegible.

## Barrido completo antes del push (2026-12-14)
- 201 pruebas pasan, cobertura 99 %; `makemigrations --check` sin cambios; 0 migraciones pendientes; SQL de `01_esquema` regenerado (27 archivos, uno por migración); respaldo `backups/2026-12-14/dentagest_215837.sql`.
- Revisión visual en una base desechable (`dentagest_barrido`, borrada al terminar) con citas en los cuatro estados. Escritorio 1280 px y móvil 375 px: inicio, agenda diaria y semanal, nueva cita, horarios, servicios y edición de servicio. Sin desplazamiento horizontal (`agenda_dia.jpg`, `agenda_dia_movil.jpg`, `agenda_semana.jpg`, `horario.jpg`).
- Permisos por rol (código HTTP): odontóloga entra a todo; administrador y superusuario-administrador reciben 403 en agenda y pacientes y 200 en horarios y servicios; usuario sin rol recibe 403 en todo menos inicio.
- Consola sin errores propios (solo las respuestas 403 esperadas de la prueba de permisos).
- Hallazgos corregidos: la vista semanal partía el sábado en otra fila a 1280 px (ahora una columna por día); «Recordatorios de mañana» seguía vacío aunque hubiera citas (ahora las lista con su teléfono; el botón de WhatsApp sigue «Próximamente»).
- Prueba manual: agendar sobre una cita existente muestra «Ese horario se cruza con otra cita. Elige otra hora.» y el servicio propone su duración al elegirlo.