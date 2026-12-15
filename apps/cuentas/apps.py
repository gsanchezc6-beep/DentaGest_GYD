from django.apps import AppConfig
from django.conf import settings
from django.db.backends.signals import connection_created
from django.db.models.signals import post_migrate


def crear_esquema(sender, connection, **kwargs):
    """Crea el esquema propio si falta (la base de pruebas nace vacía y migrate lo necesita)."""
    # Django abre conexiones auxiliares a la base "postgres" para crear/borrar la de pruebas: ahí no se toca nada.
    if connection.vendor != "postgresql" or connection.settings_dict.get("NAME") in (None, "", "postgres"):
        return
    with connection.cursor() as c:
        c.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", [settings.DB_SCHEMA])
        if not c.fetchone():
            c.execute(f'CREATE SCHEMA "{settings.DB_SCHEMA}"')


VERBOS = {"add": "agregar", "change": "modificar", "delete": "eliminar", "view": "ver"}


def permisos_en_espanol(sender, using="default", **kwargs):
    """Django crea los permisos por defecto en inglés ("Can add group"); los dejamos en español."""
    from django.contrib.auth.models import Permission
    from django.utils import translation

    with translation.override("es"):
        for p in Permission.objects.using(using).select_related("content_type").filter(name__startswith="Can "):
            accion = p.codename.split("_", 1)[0]
            modelo = p.content_type.model_class()
            if accion in VERBOS and modelo is not None:
                nombre = f"Puede {VERBOS[accion]} {modelo._meta.verbose_name}"[:255]
                Permission.objects.using(using).filter(pk=p.pk).update(name=nombre)


class CuentasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.cuentas"

    def ready(self):
        connection_created.connect(crear_esquema, dispatch_uid="dentagest_crear_esquema")
        post_migrate.connect(permisos_en_espanol, dispatch_uid="dentagest_permisos_en_espanol")
