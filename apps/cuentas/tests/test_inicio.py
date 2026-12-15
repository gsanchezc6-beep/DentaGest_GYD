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


def test_enlace_admin_solo_para_superusuario(client, administrador):
    client.force_login(administrador)
    assert reverse("admin:index") not in client.get(reverse("inicio")).content.decode()
    administrador.is_superuser = administrador.is_staff = True
    administrador.save()
    assert reverse("admin:index") in client.get(reverse("inicio")).content.decode()


def test_un_solo_boton_de_menu_para_escritorio_y_movil(client, odontologa):
    client.force_login(odontologa)
    html = client.get(reverse("inicio")).content.decode()
    assert html.count('aria-controls="dg-menu"') == 1
    assert 'id="dg-plegar"' in html and "localStorage" in html
    assert 'id="dg-menu"' in html  # barra lateral (offcanvas en móvil)


def test_nombre_del_modulo_en_la_barra_superior(client, odontologa):
    client.force_login(odontologa)
    html = client.get(reverse("inicio")).content.decode()
    assert '<h1 class="dg-superior-titulo">Inicio</h1>' in html


def test_admin_tema_claro_y_volver_a_dentagest(client, administrador):
    administrador.is_superuser = administrador.is_staff = True
    administrador.save()
    client.force_login(administrador)
    html = client.get(reverse("admin:index")).content.decode()
    assert "dark_mode.css" not in html  # siempre tema claro, aunque Windows esté en oscuro
    assert "Volver a DentaGest" in html and 'href="/"' in html
    assert "logo-icono.png" in html
    assert "theme-toggle" not in html  # sin selector de tema oscuro


@pytest.mark.django_db
def test_permisos_en_espanol():
    from django.contrib.auth.models import Permission
    assert Permission.objects.get(codename="add_group").name == "Puede agregar grupo"
    assert Permission.objects.get(codename="view_usuario").name == "Puede ver usuario"
    assert not Permission.objects.filter(name__startswith="Can ").exists()


def test_nueva_cita_marcada_como_proximamente(client, odontologa):
    client.force_login(odontologa)
    html = client.get(reverse("inicio")).content.decode()
    inicio = html.index("Nueva cita")
    assert 'aria-disabled="true"' in html[inicio - 300:inicio] and "Próximamente" in html[inicio:inicio + 80]
