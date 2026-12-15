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