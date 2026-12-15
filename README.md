# DentaGest

Plataforma web de citas, pacientes, historia clínica básica y cobros para un consultorio odontológico (V&V de Software, UTEQ, 5.º B, Grupo 3).

| Carpeta | Contenido |
|---|---|
| `config/` | Configuración de Django |
| `apps/` | Módulos (`cuentas`, y en próximos incrementos `pacientes`, `servicios`, `agenda`, `cobros`, ...) con sus pruebas en `tests/` |
| `templates/`, `static/` | Pantallas (Bootstrap) y recursos |
| `docs/trazabilidad.md` | Requisito → código → pruebas |
| `prototipo/` | Plugin de Figma del prototipo y su análisis estático y pruebas con Node (ver su README) |

## Puesta en marcha (Windows)

Requiere Python 3.12 y PostgreSQL.

```
uv venv --python 3.12 .venv
uv pip install --python .venv -r requirements.txt
copy .env.example .env      # completar valores
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
.venv\Scripts\python manage.py runserver
```

## Pruebas

```
.venv\Scripts\python -m coverage run -m pytest
.venv\Scripts\python -m coverage report
```