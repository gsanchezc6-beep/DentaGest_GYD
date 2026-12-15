"""P-02 Inicio y estructura general. RF-01: cada rol ve solo sus módulos. RF-05: citas de hoy y recordatorios de mañana."""
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA, menu_para

CLINICOS = {"Agenda", "Pacientes", "Cobros", "Reportes", "Bitácora"}
CONFIGURACION = {"Usuarios", "Servicios", "Horarios", "Promociones"}


def _usuario(nombre, rol=None):
    u = get_user_model().objects.create_user(nombre, password="Clave-Segura-2026", first_name=nombre.title())
    if rol:
        u.groups.add(Group.objects.get(name=rol))
    return u


@pytest.fixture
def odontologa(db):
    return _usuario("dra", ODONTOLOGA)


@pytest.fixture
def administrador(db):
    return _usuario("soporte", ADMINISTRADOR)


# --- Menú por rol (servicio puro) ---

def test_menu_odontologa_tiene_todo(odontologa):
    nombres = {m["nombre"] for m in menu_para(odontologa)}
    assert {"Inicio"} | CLINICOS | CONFIGURACION <= nombres


def test_menu_administrador_sin_modulos_clinicos_ni_ingresos(administrador):
    nombres = {m["nombre"] for m in menu_para(administrador)}
    assert CONFIGURACION <= nombres
    assert not (nombres & CLINICOS)


@pytest.mark.django_db
def test_menu_sin_rol_solo_inicio():
    assert [m["nombre"] for m in menu_para(_usuario("nadie"))] == ["Inicio"]


def test_historia_clinica_no_esta_en_el_menu(odontologa):
    # Corrección aprobada: la historia clínica solo se abre desde la ficha del paciente.
    assert not any("istoria" in m["nombre"] for m in menu_para(odontologa))


def test_modulos_no_implementados_marcados_proximamente(odontologa):
    menu = {m["nombre"]: m for m in menu_para(odontologa)}
    assert menu["Inicio"]["url"] == reverse("inicio")
    assert menu["Agenda"]["url"] is None


# --- Pantalla de inicio ---

def test_inicio_odontologa(client, odontologa):
    client.force_login(odontologa)
    html = client.get(reverse("inicio")).content.decode()
    for texto in ("Citas de hoy", "Recordatorios de mañana", "Ingresos de hoy", "Pacientes", "Agenda"):
        assert texto in html
    assert "Próximamente" in html
    assert 'aria-disabled="true"' in html


def test_inicio_administrador_no_ve_datos_clinicos(client, administrador):
    client.force_login(administrador)
    html = client.get(reverse("inicio")).content.decode()
    for texto in ("Citas de hoy", "Recordatorios de mañana", "Ingresos", "Pacientes", "Agenda"):
        assert texto not in html
    assert "Usuarios" in html and "Servicios" in html


@pytest.mark.django_db
def test_inicio_sin_rol_avisa(client):
    client.force_login(_usuario("nadie"))
    html = client.get(reverse("inicio")).content.decode()
    assert "no tiene un rol asignado" in html
    assert "Citas de hoy" not in html


def test_inicio_muestra_fecha_en_espanol(client, odontologa):
    from django.utils import timezone
    from django.utils.formats import date_format
    client.force_login(odontologa)
    html = client.get(reverse("inicio")).content.decode()
    assert date_format(timezone.localdate(), "l j \\d\\e F").lower() in html.lower()


def test_barra_lateral_y_menu_movil(client, odontologa):
    client.force_login(odontologa)
    html = client.get(reverse("inicio")).content.decode()
    assert 'id="dg-menu"' in html  # barra lateral (offcanvas en móvil)
    assert 'data-bs-target="#dg-menu"' in html
