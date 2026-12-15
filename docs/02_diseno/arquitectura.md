# Arquitectura

- Python 3.12, Django 5.2 LTS, PostgreSQL 18 (RNF-02). Interfaz con plantillas de Django y Bootstrap 5.3, tema menta.
- Pruebas con pytest + pytest-django; cobertura con coverage.

## Estructura

| Carpeta | Contenido |
|---|---|
| `config/` | Configuración (lee `.env`) y rutas |
| `apps/cuentas/` | Usuario personalizado, roles, acceso y recuperación de contraseña |
| `apps/bitacora/` | Registro de solo inserción (RF-10), consulta con filtros y señales de roles y permisos |
| `apps/pacientes/` | RF-02: registro, edición y búsqueda; representante para menores; consentimiento (RNF-03) |
| `apps/<módulo>/` | Un módulo por incremento: pacientes, servicios, agenda, cobros, reportes, clínica, bitácora |
| `templates/`, `static/` | `app_base.html` (barra lateral y superior), pantallas y estilos (`static/css/dentagest.css`) |
| `prototipo/` | Plugin de Figma del prototipo validado (no es lógica de negocio) |

Reglas de negocio en `services.py` de cada módulo, nunca en vistas ni plantillas.

## Base de datos

El esquema lo crean las migraciones de Django. Fuera del repositorio, en `F:\Proyectos Programación\BD_PostgreSQL DentaGest`, se guarda el SQL de cada migración, funciones, procedimientos, vistas, datos iniciales y respaldos por fecha.

## Decisiones

| Fecha | Decisión |
|---|---|
| 2026-12-14 | Bootstrap como librería de estilos, tema menta (odontología). |
| 2026-12-14 | Sin registro público: las cuentas las crea el Administrador (RF-01). |
| 2026-12-14 | Recuperación de contraseña: respuesta genérica, enlace de un solo uso que vence en 1 h, límite de 3 envíos/h por correo y 10/h por IP (confirmado). |
| 2026-12-14 | El material de Figma se mueve a `prototipo/`. |
| 2026-12-15 | Logo oficial (`static/img/logo-completo.png`, `logo-icono.png`, favicon). La paleta de la interfaz sale del logo: marino #1e405b, menta #2ab097, azul #0a6aa8 y menta oscuro #17806d para botones con contraste AA. |
| 2026-12-15 | Esquema propio `dentagest` en lugar de `public` y rol `dentagest_app` (dueño de la base, sin superusuario) para la aplicación. `search_path` por configuración; la base de pruebas crea el esquema al conectarse (`apps/cuentas/apps.py`). |
| 2026-12-15 | Estructura general: barra lateral según rol (`MODULOS` en `apps/cuentas/roles.py`). Módulos aún no hechos se muestran como «Próximamente». JS mínimo: Bootstrap (menú móvil y desplegable) y saludo/reloj. |
| 2026-12-15 | Bitácora adelantada (RF-10): solo inserción en tres capas (modelo, trigger de PostgreSQL contra UPDATE/DELETE/TRUNCATE y admin solo lectura). Único permiso `bitacora.ver_bitacora`. Los cambios de roles y permisos se registran solos con señales. Límite conocido: el dueño de la base podría quitar el trigger; se mitigará con un rol de solo inserción al desplegar. |
| 2026-12-15 | /admin solo para superusuarios (enlace «Administración» en la barra lateral). En el admin nunca se registran pacientes, citas, cobros ni historia clínica, porque el superusuario salta los permisos (RF-01, LOPDP). |
| 2026-12-15 | Pacientes solo para quien tiene el rol Odontóloga, sin importar permisos sueltos ni superusuario (RF-01). Sin eliminación de pacientes (no lo pide RF-02 y se conserva el registro clínico). Búsqueda sin tildes con la extensión `unaccent` de PostgreSQL. La bitácora guarda qué campos cambiaron, no sus valores. Texto del consentimiento propuesto por el equipo: **[PENDIENTE]** confirmarlo con la odontóloga. |
| 2026-12-15 | Barra lateral plegable también en escritorio; el estado se guarda en `localStorage` del navegador. |
| 2026-12-14 | Estilo único de botones: mismo alto, borde y radio para `.btn` (normal y `.btn-sm`), así «Cancelar» queda alineado con «Guardar cambios». |
| 2026-12-14 | Servicios (RF-03): se desactivan, no se borran, para no perder el historial de citas y cobros. Precio `fijo`, `desde` (mínimo) o `valoracion` (sin precio); un servicio «desde» nunca es elegible para el descuento del 5 %. Lo gestionan la odontóloga y el Administrador (es configuración, no dato clínico). La bitácora guarda valor anterior y nuevo. Duraciones referenciales propuestas por el equipo: **[PENDIENTE]** confirmarlas con la odontóloga. |
| 2026-12-14 | Agenda (RF-04): horario de atención configurable por día (Configuración → Horarios, también para el Administrador). Horario inicial: lunes a sábado 08:30–13:00 y 14:00–19:00, domingo cerrado (confirmado por el usuario el 2026-12-15). La superposición se impide en dos capas: validación en `services.py` y restricción de exclusión de PostgreSQL (`TSTZRANGE` con `&&`) sobre las citas programadas y atendidas; las canceladas e inasistencias liberan el horario. Una cita debe caber entera en una jornada (no cruza el almuerzo). La atención sin cita empieza en la hora actual y usa la duración del servicio. Citas solo para la odontóloga (RF-01). |
| 2026-12-15 | Listas largas (pacientes, servicios) con búsqueda al escribir: `static/js/buscador.js` mejora cada `<select data-buscable>` sin librerías nuevas; el `<select>` sigue enviando el valor, así que sin JavaScript el formulario funciona igual. Al editar un servicio hay un selector para pasar a otro sin volver a la lista. |
| 2026-12-15 | Cobros (RF-06, RF-11): un cobro tiene líneas (servicio, cantidad, precio) y cubre una o varias citas (`Cita.cobro`); con una sola FK por cita no se puede cobrar dos veces. Precio fijo = catálogo (no editable), «desde» ≥ mínimo, «por valoración» > 0. Descuento 5 % sobre el subtotal elegible si llega a 50 USD, redondeado al centavo hacia arriba en la mitad. No hay abonos, así que todo cobro se paga completo en la visita. Los cobros no se editan ni se borran y no se emite factura. Las promociones (que no se acumulan con el 5 %) se harán en su módulo. Solo la odontóloga (RF-01). || 2026-12-15 | Tablas tipo «gridview» en todo el sistema (`.dg-grid`): tarjeta, encabezado fijo, filas alternadas, columnas de ancho fijo, contador «Mostrando X–Y de N» y páginas numeradas (`cuentas/paginacion.py` + `_paginacion.html`). En el teléfono cada fila es una tarjeta con la etiqueta de cada dato (`data-label`). |
| 2026-12-15 | Datos de demostración en un comando (`python manage.py cargar_demo`), nunca en migraciones: se niega a correr sin `DEBUG=True`, no duplica si se repite, nombres que empiezan con «Demo», teléfonos 0900…, correos `@ejemplo.invalid`. Lo que crea queda en la bitácora como «sistema» y no se puede borrar (solo inserción). |
| 2026-12-15 | Reportes (RF-08) solo para la odontóloga: cierre de caja del día (imprimible) y resumen anual (ingresos por mes, inasistencias con porcentaje sobre atendidas + inasistencias, servicios más solicitados sin canceladas). Gráficos con CSS, sin librerías. Meses en la hora de Guayaquil. |
| 2026-12-15 | Usuarios desde la aplicación (RF-01): los gestionan la odontóloga y el Administrador. El rol Odontóloga y el permiso «ver bitácora» solo los concede la odontóloga; el Administrador no modifica su cuenta; solo un superusuario modifica a otro superusuario; nadie se desactiva ni cambia su propio rol. Las cuentas se desactivan, no se borran. El correo es obligatorio (recuperar contraseña). Acceso temporal de 24 h: **[PENDIENTE]**, llega con historia clínica. || 2026-12-15 | Marca configurable (pedido del usuario): `apps/configuracion`, una fila con nombre (máx. 40), paleta y logo. Solo la administración: permiso `configuracion.cambiar_configuracion` dado al grupo Administrador por migración (la odontóloga sola no lo tiene; si además es Administrador, sí). Paletas fijas en `models.PALETAS`, cada una con contraste AA comprobado por pruebas; se aplican como variables CSS en `_marca_estilo.html`. El logo se guarda en la base (entra en los respaldos, sin Pillow ni carpeta MEDIA), solo PNG, JPG o WebP comprobados por sus primeros bytes, 512 KB máximo; SVG no se acepta porque puede llevar código. Se sirve con `nosniff` y CSP `default-src 'none'`. El panel /admin y el asunto del correo de recuperación siguen diciendo DentaGest. |