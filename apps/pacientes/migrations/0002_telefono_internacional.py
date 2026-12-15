"""Teléfonos con código de país (E.164). Los celulares ecuatorianos guardados como 09XXXXXXXX pasan a +5939XXXXXXXX."""
import re

from django.db import migrations, models

import apps.pacientes.telefonos


def a_internacional(numero):
    if numero and re.fullmatch(r"09\d{8}", numero):
        return "+593" + numero[1:]
    return numero


def convertir(apps, schema_editor):
    Paciente = apps.get_model("pacientes", "Paciente")
    for p in Paciente.objects.all():
        nuevo, nuevo_r = a_internacional(p.telefono), a_internacional(p.representante_telefono)
        if (nuevo, nuevo_r) != (p.telefono, p.representante_telefono):
            Paciente.objects.filter(pk=p.pk).update(telefono=nuevo, representante_telefono=nuevo_r)


def revertir(apps, schema_editor):
    Paciente = apps.get_model("pacientes", "Paciente")
    for p in Paciente.objects.all():
        atras = lambda n: "0" + n[4:] if n and n.startswith("+593") else n  # noqa: E731
        Paciente.objects.filter(pk=p.pk).update(telefono=atras(p.telefono), representante_telefono=atras(p.representante_telefono))


class Migration(migrations.Migration):
    dependencies = [("pacientes", "0001_initial")]
    operations = [
        migrations.AlterField("paciente", "telefono", models.CharField(
            "teléfono", max_length=16, blank=True, validators=[apps.pacientes.telefonos.e164])),
        migrations.AlterField("paciente", "representante_telefono", models.CharField(
            "teléfono del representante", max_length=16, blank=True, validators=[apps.pacientes.telefonos.e164])),
        migrations.RunPython(convertir, revertir),
    ]