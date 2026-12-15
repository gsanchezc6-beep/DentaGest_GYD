"""RF-01: crea los dos roles fijos. Sus permisos se asignan en el incremento de cada módulo."""
from django.db import migrations

ROLES = ["Odontóloga", "Administrador"]


def crear(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for nombre in ROLES:
        Group.objects.get_or_create(name=nombre)


def borrar(apps, schema_editor):
    apps.get_model("auth", "Group").objects.filter(name__in=ROLES).delete()


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0001_initial")]
    operations = [migrations.RunPython(crear, borrar)]
