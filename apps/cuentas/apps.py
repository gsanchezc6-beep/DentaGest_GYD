from django.apps import AppConfig
from django.conf import settings
from django.db.backends.signals import connection_created


def crear_esquema(sender, connection, **kwargs):
    """Crea el esquema propio si falta (la base de pruebas nace vacía y migrate lo necesita)."""
    # Django abre conexiones auxiliares a la base "postgres" para crear/borrar la de pruebas: ahí no se toca nada.
    if connection.vendor != "postgresql" or connection.settings_dict.get("NAME") in (None, "", "postgres"):
        return
    with connection.cursor() as c:
        c.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", [settings.DB_SCHEMA])
        if not c.fetchone():
            c.execute(f'CREATE SCHEMA "{settings.DB_SCHEMA}"')


class CuentasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.cuentas"

    def ready(self):
        connection_created.connect(crear_esquema, dispatch_uid="dentagest_crear_esquema")
