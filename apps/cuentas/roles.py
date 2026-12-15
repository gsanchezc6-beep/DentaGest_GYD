"""Roles fijos de RF-01, implementados como grupos de Django (creados por la migración 0002)."""
ODONTOLOGA = "Odontóloga"
ADMINISTRADOR = "Administrador"


def es_odontologa(usuario):
    return usuario.groups.filter(name=ODONTOLOGA).exists()
