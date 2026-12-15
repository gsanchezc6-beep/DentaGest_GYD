"""Catálogo inicial confirmado por el consultorio (docs/01_requisitos/requisitos.md).
Duraciones referenciales: [PENDIENTE] propuestas por el equipo, confirmar con la odontóloga."""
from decimal import Decimal

from django.db import migrations

# (nombre, tipo, precio, elegible, duración propuesta en minutos)
CATALOGO = [
    ("Consulta odontológica", "fijo", "5", False, 20),
    ("Curación dental sencilla", "fijo", "8", True, 30),
    ("Resina simple", "fijo", "15", True, 30),
    ("Resina de dos caras", "fijo", "20", True, 45),
    ("Resina extensa", "fijo", "25", True, 60),
    ("Limpieza (profilaxis)", "fijo", "15", True, 40),
    ("Aplicación de flúor", "fijo", "8", True, 15),
    ("Sellante por pieza", "fijo", "8", True, 15),
    ("Extracción sencilla", "fijo", "15", True, 30),
    ("Extracción con mayor dificultad", "desde", "25", False, 60),
    ("Radiografía periapical", "fijo", "8", False, 10),
    ("Urgencia odontológica", "desde", "10", False, 30),
    ("Blanqueamiento", "desde", "80", False, 60),
    ("Prótesis dental", "desde", "120", False, 60),
    ("Ortodoncia", "valoracion", None, False, 30),
]


def cargar(apps, schema_editor):
    Servicio = apps.get_model("servicios", "Servicio")
    for nombre, tipo, precio, elegible, minutos in CATALOGO:
        Servicio.objects.get_or_create(nombre=nombre, defaults={
            "tipo_precio": tipo, "precio": Decimal(precio) if precio else None,
            "elegible_descuento": elegible, "duracion_minutos": minutos})


def quitar(apps, schema_editor):
    apps.get_model("servicios", "Servicio").objects.filter(nombre__in=[c[0] for c in CATALOGO]).delete()


class Migration(migrations.Migration):
    dependencies = [("servicios", "0001_initial")]
    operations = [migrations.RunPython(cargar, quitar)]