# Arquitectura

- Python 3.12, Django 5.2 LTS, PostgreSQL 18 (RNF-02). Interfaz con plantillas de Django y Bootstrap 5.3, tema menta.
- Pruebas con pytest + pytest-django; cobertura con coverage.

## Estructura

| Carpeta | Contenido |
|---|---|
| `config/` | Configuración (lee `.env`) y rutas |
| `apps/cuentas/` | Usuario personalizado, roles, acceso y recuperación de contraseña |
| `apps/<módulo>/` | Un módulo por incremento: pacientes, servicios, agenda, cobros, reportes, clínica, bitácora |
| `templates/`, `static/` | Pantallas y estilos (`static/css/dentagest.css`) |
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