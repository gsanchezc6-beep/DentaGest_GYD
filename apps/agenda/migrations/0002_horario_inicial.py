"""Horario de atención (RF-04): lunes a sábado de 8:30 a 19:00 con almuerzo de 13:00 a 14:00; domingo cerrado.
Confirmado el 2026-12-15; se cambia desde Configuración → Horarios."""
import datetime

from django.db import migrations


def cargar(apps, schema_editor):
    HorarioDia = apps.get_model("agenda", "HorarioDia")
    t = datetime.time
    for dia in range(7):
        abierto = dia < 6
        HorarioDia.objects.get_or_create(dia=dia, defaults={
            "abierto": abierto,
            "manana_inicio": t(8, 30) if abierto else None, "manana_fin": t(13) if abierto else None,
            "tarde_inicio": t(14) if abierto else None, "tarde_fin": t(19) if abierto else None})


def quitar(apps, schema_editor):
    apps.get_model("agenda", "HorarioDia").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("agenda", "0001_initial")]
    operations = [migrations.RunPython(cargar, quitar)]