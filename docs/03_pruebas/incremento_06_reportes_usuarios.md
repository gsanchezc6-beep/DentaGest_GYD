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
## Mensajes de error específicos (2026-12-15, pedido del usuario)

Inventario de los mensajes de validación (agenda, cobros, pacientes, servicios, usuarios). Cada uno ahora dice qué pasó y qué hacer:
- Cita que choca: paciente, día, hora de inicio y fin y servicio de la otra cita, y el próximo horario libre con la misma duración (busca 14 días, salta almuerzo, días cerrados y canceladas).
- Fuera de horario: el horario de atención de ese día; día cerrado: lo dice. Hora pasada: muestra la fecha y hora actuales.
- Cobro duplicado: cuándo y por cuánto se cobró; cita no cobrable: su estado; precio «desde» menor al mínimo: el mínimo.
- Menor sin representante: su edad y qué datos faltan; teléfono: formato esperado; fecha futura: la fecha de hoy.
- Servicio repetido: cuál, y si está desactivado, cómo reactivarlo. Usuario repetido: cuál.
- Administrador: por qué no puede dar el rol Odontóloga ni ver la bitácora, y por qué una cuenta está protegida (también en la página 403).
- Sin cambios (ya eran claros): horario de atención del formulario de horarios, contraseña, consentimiento, monto mayor a cero.

Ejecución: 319 pruebas pasan, cobertura 99 %; `makemigrations --check` sin cambios; SQL regenerado; permisos por rol iguales al barrido anterior; mensaje de cruce revisado en escritorio y en móvil (`cita_cruce_movil.jpg`) sin desplazamiento horizontal.
## Configuración de la marca (2026-12-15, pedido del usuario)

Sección «Configuración» solo para la administración: nombre de la aplicación, logo y paleta (Menta, Azul clínico, Lavanda, Coral, Grafito), sin colores libres.

Ejecución: 345 pruebas pasan (26 nuevas), cobertura 99 %; `makemigrations --check` sin cambios; 0 migraciones pendientes; SQL regenerado (31 archivos); respaldo `backups/2026-12-15/dentagest_075233.sql`.
Barrido en base desechable: el administrador cambió nombre, paleta Lavanda y logo; se revisaron inicio de sesión, agenda semanal, reportes y configuración en escritorio y móvil, sin desplazamiento horizontal ni errores de consola.
Permisos (HTTP): odontóloga 403 en configuración; administrador y superusuario 200; sin rol 403; el logo es público (se ve en el inicio de sesión).
Hallazgos corregidos: la casilla «Volver al logo original» iba pegada a su texto; el fondo del inicio de sesión seguía en menta con otra paleta.

Capturas: `configuracion_marca.jpg`, `login_paleta_lavanda.jpg`, `agenda_paleta_lavanda.jpg`.
### Vista previa de la paleta (2026-12-15, pedido del usuario)
Al hacer clic en una paleta toda la pantalla toma esos colores; aparece «Vista previa: guarda para aplicarla» con un botón para volver a la actual. Nada se guarda hasta pulsar «Guardar configuración».
348 pruebas pasan (3 nuevas). Revisado en el navegador: elegir Coral y salir sin guardar deja Menta; volver a la actual; elegir Lavanda y guardar la aplica; en móvil sin desplazamiento horizontal. Hallazgo corregido: el aviso con `hidden` se mostraba porque `.d-flex` de Bootstrap ganaba; ahora `[hidden]` siempre oculta. Captura: `vista_previa_paleta.jpg`.