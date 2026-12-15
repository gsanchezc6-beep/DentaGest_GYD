"""Roles fijos de RF-01, implementados como grupos de Django (creados por la migración 0002)."""
from django.urls import reverse

ODONTOLOGA = "Odontóloga"
ADMINISTRADOR = "Administrador"

# Módulos del menú: (nombre, icono de Bootstrap Icons, sección, roles, nombre de URL o None si aún no existe).
# RF-01: el Administrador solo ve configuración; la historia clínica no va aquí (se abre desde la ficha del paciente).
MODULOS = [
    ("Inicio", "house", None, {ODONTOLOGA, ADMINISTRADOR, None}, "inicio"),
    ("Agenda", "calendar-week", "Consultorio", {ODONTOLOGA}, None),
    ("Pacientes", "people", "Consultorio", {ODONTOLOGA}, None),
    ("Cobros", "cash-coin", "Consultorio", {ODONTOLOGA}, None),
    ("Reportes", "bar-chart-line", "Consultorio", {ODONTOLOGA}, None),
    ("Bitácora", "journal-text", "Consultorio", {ODONTOLOGA}, None),
    ("Usuarios", "person-gear", "Configuración", {ODONTOLOGA, ADMINISTRADOR}, None),
    ("Servicios", "clipboard2-pulse", "Configuración", {ODONTOLOGA, ADMINISTRADOR}, None),
    ("Horarios", "clock", "Configuración", {ODONTOLOGA, ADMINISTRADOR}, None),
    ("Promociones", "tag", "Configuración", {ODONTOLOGA, ADMINISTRADOR}, None),
]


def rol_de(usuario):
    """Rol fijo del usuario, o None si no tiene ninguno. Odontóloga prevalece si tuviera ambos."""
    nombres = set(usuario.groups.values_list("name", flat=True))
    return ODONTOLOGA if ODONTOLOGA in nombres else ADMINISTRADOR if ADMINISTRADOR in nombres else None


def es_odontologa(usuario):
    return rol_de(usuario) == ODONTOLOGA


def menu_para(usuario):
    rol = rol_de(usuario)
    return [
        {"nombre": n, "icono": i, "seccion": s, "url": reverse(u) if u else None}
        for n, i, s, roles, u in MODULOS
        if rol in roles
    ]
