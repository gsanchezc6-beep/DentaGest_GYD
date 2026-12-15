"""RF-01 (acceso con usuario y contraseña) y RNF-03 (sesión, hash, inactividad). Pantalla P-01."""
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA, es_odontologa

CLAVE = "Clave-Segura-2026"


@pytest.fixture
def odontologa(db):
    u = get_user_model().objects.create_user("dra", password=CLAVE)
    u.groups.add(Group.objects.get(name=ODONTOLOGA))
    return u


# --- Configuración (RNF-02, RNF-03) ---

def test_usuario_personalizado():
    assert settings.AUTH_USER_MODEL == "cuentas.Usuario"


def test_sesion_expira_a_los_15_min_de_inactividad():
    assert settings.SESSION_COOKIE_AGE == 900
    assert settings.SESSION_SAVE_EVERY_REQUEST is True


def test_zona_horaria():
    assert settings.TIME_ZONE == "America/Guayaquil"
    assert settings.USE_TZ is True


def test_contrasena_guardada_con_hash(odontologa):
    assert odontologa.password != CLAVE
    assert odontologa.password.startswith(("pbkdf2_", "argon2", "scrypt", "bcrypt"))


# --- Roles (RF-01) ---

@pytest.mark.django_db
def test_existen_solo_los_dos_roles_fijos():
    nombres = set(Group.objects.values_list("name", flat=True))
    assert {ODONTOLOGA, ADMINISTRADOR} <= nombres
    assert not any("asistente" in n.lower() for n in nombres)


@pytest.mark.django_db
def test_es_odontologa(odontologa):
    otro = get_user_model().objects.create_user("soporte", password=CLAVE)
    otro.groups.add(Group.objects.get(name=ADMINISTRADOR))
    assert es_odontologa(odontologa)
    assert not es_odontologa(otro)


# --- Pantalla P-01 ---

@pytest.mark.django_db
def test_pagina_login_se_muestra(client):
    r = client.get(reverse("login"))
    assert r.status_code == 200
    html = r.content.decode()
    assert 'name="username"' in html and 'name="password"' in html
    assert 'name="viewport"' in html  # RNF-01 responsivo
    assert "logo" in html  # placeholder hasta recibir el logo


@pytest.mark.django_db
def test_login_tiene_boton_mostrar_ocultar_clave(client):
    html = client.get(reverse("login")).content.decode()
    assert 'data-dg-ver-clave="id_password"' in html
    assert 'aria-label="Mostrar contraseña"' in html


def test_animacion_respeta_movimiento_reducido():
    css = (settings.BASE_DIR / "static" / "css" / "dentagest.css").read_text(encoding="utf-8")
    assert "@keyframes" in css
    assert "prefers-reduced-motion: reduce" in css


def test_login_valido_redirige_al_inicio(client, odontologa):
    r = client.post(reverse("login"), {"username": "dra", "password": CLAVE})
    assert r.status_code == 302
    assert r.url == reverse("inicio")


def test_login_con_clave_incorrecta_muestra_error(client, odontologa):
    r = client.post(reverse("login"), {"username": "dra", "password": "otra"})
    assert r.status_code == 200
    assert "_auth_user_id" not in client.session
    assert r.context["form"].non_field_errors()
    assert 'alert-danger' in r.content.decode()


@pytest.mark.django_db
def test_login_con_usuario_inexistente_falla(client):
    r = client.post(reverse("login"), {"username": "nadie", "password": CLAVE})
    assert r.status_code == 200
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
def test_login_con_campos_vacios_falla(client):
    r = client.post(reverse("login"), {"username": "", "password": ""})
    assert r.status_code == 200
    assert "_auth_user_id" not in client.session


def test_usuario_inactivo_no_puede_entrar(client, odontologa):
    odontologa.is_active = False
    odontologa.save()
    client.post(reverse("login"), {"username": "dra", "password": CLAVE})
    assert "_auth_user_id" not in client.session


# --- Acceso protegido y salida ---

@pytest.mark.django_db
def test_inicio_exige_sesion(client):
    r = client.get(reverse("inicio"))
    assert r.status_code == 302
    assert r.url.startswith(reverse("login"))


def test_inicio_con_sesion(client, odontologa):
    client.force_login(odontologa)
    assert client.get(reverse("inicio")).status_code == 200


def test_cerrar_sesion(client, odontologa):
    client.force_login(odontologa)
    r = client.post(reverse("logout"))
    assert r.status_code == 302
    assert r.url == reverse("login")
    assert "_auth_user_id" not in client.session
