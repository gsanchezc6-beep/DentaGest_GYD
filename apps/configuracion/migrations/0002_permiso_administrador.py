"""Concede «cambiar configuración» al grupo Administrador (la odontóloga sola no la tiene)."""
from django.db import migrations


def conceder(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    tipo, _ = ContentType.objects.get_or_create(app_label="configuracion", model="configuracion")
    permiso, _ = Permission.objects.get_or_create(content_type=tipo, codename="cambiar_configuracion",
                                                  defaults={"name": "Puede cambiar nombre, logo y colores"})
    grupo, _ = Group.objects.get_or_create(name="Administrador")
    grupo.permissions.add(permiso)


def retirar(apps, schema_editor):
    Permission = apps.get_model("auth", "Permission")
    Permission.objects.filter(content_type__app_label="configuracion", codename="cambiar_configuracion").delete()


class Migration(migrations.Migration):
    dependencies = [("configuracion", "0001_initial"), ("cuentas", "0002_roles_iniciales"), ("contenttypes", "0002_remove_content_type_name")]
    operations = [migrations.RunPython(conceder, retirar)]