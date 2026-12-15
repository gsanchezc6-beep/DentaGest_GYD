"""Gestión de usuarios y roles desde la aplicación (RF-01). Sin registro público: las cuentas las crea el Administrador
o la odontóloga. El Administrador no concede acceso clínico ni de ingresos: no asigna el rol Odontóloga ni el permiso
«ver bitácora», y no modifica la cuenta de la odontóloga. RF-10: altas y cambios quedan en la bitácora."""
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from apps.bitacora.models import RegistroBitacora
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA, menu_para, rol_de

Usuario = get_user_model()
CLAVE = "Clave-Segura-2026"


def _usuario(nombre, rol=None, **extra):
    u = Usuario.objects.create_user(nombre, password=CLAVE, **extra)
    if rol:
        u.groups.add(Group.objects.get(name=rol))
    return u


@pytest.fixture
def dra(db):
    return _usuario("dra", ODONTOLOGA)


@pytest.fixture
def soporte(db):
    return _usuario("soporte", ADMINISTRADOR)


def _entrar(client, usuario):
    client.force_login(usuario)
    return client


def _datos(**cambios):
    datos = {"username": "recepcion", "first_name": "Rosa", "last_name": "Mora", "email": "rosa@ejemplo.com",
             "rol": ADMINISTRADOR, "is_active": "on", "password1": "Otra-Clave-Larga-77", "password2": "Otra-Clave-Larga-77"}
    datos.update(cambios)
    return {k: v for k, v in datos.items() if v is not None}


# --- Crear ---

def test_odontologa_crea_usuario_con_rol(client, dra):
    r = _entrar(client, dra).post(reverse("usuarios:nuevo"), _datos())
    assert r.status_code == 302
    u = Usuario.objects.get(username="recepcion")
    assert rol_de(u) == ADMINISTRADOR and u.is_active and u.check_password("Otra-Clave-Larga-77")
    assert not u.is_superuser and not u.is_staff


def test_administrador_crea_usuario_administrador(client, soporte):
    _entrar(client, soporte).post(reverse("usuarios:nuevo"), _datos())
    assert rol_de(Usuario.objects.get(username="recepcion")) == ADMINISTRADOR


def test_usuario_sin_rol(client, dra):
    _entrar(client, dra).post(reverse("usuarios:nuevo"), _datos(rol=""))
    assert rol_de(Usuario.objects.get(username="recepcion")) is None


def test_administrador_no_puede_dar_el_rol_odontologa(client, soporte):
    c = _entrar(client, soporte)
    assert f'value="{ODONTOLOGA}"' not in c.get(reverse("usuarios:nuevo")).content.decode()
    r = c.post(reverse("usuarios:nuevo"), _datos(rol=ODONTOLOGA))
    assert r.status_code == 200 and not Usuario.objects.filter(username="recepcion").exists()


def test_odontologa_si_puede_dar_el_rol_odontologa(client, dra):
    _entrar(client, dra).post(reverse("usuarios:nuevo"), _datos(rol=ODONTOLOGA))
    assert rol_de(Usuario.objects.get(username="recepcion")) == ODONTOLOGA


@pytest.mark.parametrize("cambios", [
    {"password1": "corta", "password2": "corta"},                           # validadores de Django
    {"password2": "No-Coincide-123"},                                         # no coinciden
    {"password1": None, "password2": None},                                   # obligatoria al crear
    {"username": "DRA"},                                                      # repetido sin importar mayúsculas
    {"username": ""},
    {"email": "no-es-correo"},
])
def test_datos_invalidos_no_crean_el_usuario(client, dra, cambios):
    r = _entrar(client, dra).post(reverse("usuarios:nuevo"), _datos(**cambios))
    assert r.status_code == 200 and Usuario.objects.count() == 1


# --- Editar ---

def test_editar_nombre_rol_y_desactivar(client, dra, soporte):
    r = _entrar(client, dra).post(reverse("usuarios:editar", args=[soporte.pk]),
                                  _datos(username="soporte", rol="", is_active=None, password1="", password2=""))
    assert r.status_code == 302
    soporte.refresh_from_db()
    assert soporte.first_name == "Rosa" and rol_de(soporte) is None and not soporte.is_active
    assert soporte.check_password(CLAVE)  # sin contraseña nueva se conserva la anterior


def test_cambiar_contrasena_al_editar(client, dra, soporte):
    _entrar(client, dra).post(reverse("usuarios:editar", args=[soporte.pk]), _datos(username="soporte"))
    soporte.refresh_from_db()
    assert soporte.check_password("Otra-Clave-Larga-77")


def test_nadie_se_desactiva_ni_se_quita_el_rol_a_si_mismo(client, dra):
    _entrar(client, dra).post(reverse("usuarios:editar", args=[dra.pk]),
                              _datos(username="dra", rol=ADMINISTRADOR, is_active=None, password1="", password2=""))
    dra.refresh_from_db()
    assert dra.is_active and rol_de(dra) == ODONTOLOGA


def test_administrador_no_modifica_la_cuenta_de_la_odontologa(client, soporte, dra):
    c = _entrar(client, soporte)
    assert c.get(reverse("usuarios:editar", args=[dra.pk])).status_code == 403
    assert c.post(reverse("usuarios:editar", args=[dra.pk]), _datos(username="dra", password1="", password2="")).status_code == 403
    dra.refresh_from_db()
    assert dra.check_password(CLAVE) and dra.first_name == ""


def test_solo_un_superusuario_modifica_a_un_superusuario(client, dra):
    jefe = Usuario.objects.create_superuser("jefe", password=CLAVE)
    assert _entrar(client, dra).get(reverse("usuarios:editar", args=[jefe.pk])).status_code == 403


# --- Permiso «ver bitácora» (dato clínico: lo concede solo la odontóloga) ---

def test_odontologa_concede_ver_bitacora(client, dra, soporte):
    _entrar(client, dra).post(reverse("usuarios:editar", args=[soporte.pk]),
                              _datos(username="soporte", ver_bitacora="on", password1="", password2=""))
    assert Usuario.objects.get(pk=soporte.pk).has_perm("bitacora.ver_bitacora")


def test_administrador_no_concede_ver_bitacora(client, soporte):
    otro = _usuario("otro", ADMINISTRADOR)
    c = _entrar(client, soporte)
    assert "ver_bitacora" not in c.get(reverse("usuarios:editar", args=[otro.pk])).content.decode()
    c.post(reverse("usuarios:editar", args=[otro.pk]), _datos(username="otro", ver_bitacora="on", password1="", password2=""))
    assert not Usuario.objects.get(pk=otro.pk).has_perm("bitacora.ver_bitacora")


def test_administrador_no_quita_ver_bitacora_concedido_por_la_odontologa(client, dra, soporte):
    otro = _usuario("otro", ADMINISTRADOR)
    _entrar(client, dra).post(reverse("usuarios:editar", args=[otro.pk]), _datos(username="otro", ver_bitacora="on", password1="", password2=""))
    client.logout()
    _entrar(client, soporte).post(reverse("usuarios:editar", args=[otro.pk]), _datos(username="otro", first_name="Otro", password1="", password2=""))
    assert Usuario.objects.get(pk=otro.pk).has_perm("bitacora.ver_bitacora")


# --- Lista ---

def test_lista_de_usuarios_con_rol_y_busqueda(client, dra, soporte):
    c = _entrar(client, dra)
    html = c.get(reverse("usuarios:lista")).content.decode()
    assert "soporte" in html and ADMINISTRADOR in html and "dg-grid" in html and "Mostrando 1–2 de 2 usuarios" in html
    html = c.get(reverse("usuarios:lista"), {"q": "sop"}).content.decode()
    assert "Mostrando 1–1 de 1 usuario" in html


# --- Bitácora (RF-10) ---

def test_alta_y_cambios_quedan_en_la_bitacora(client, dra):
    c = _entrar(client, dra)
    c.post(reverse("usuarios:nuevo"), _datos())
    u = Usuario.objects.get(username="recepcion")
    c.post(reverse("usuarios:editar", args=[u.pk]), _datos(is_active=None, password1="Clave-Nueva-Larga-88", password2="Clave-Nueva-Larga-88"))
    registros = list(RegistroBitacora.objects.filter(modulo="Usuarios").order_by("id"))
    assert [r.accion for r in registros] == [RegistroBitacora.CREAR, RegistroBitacora.MODIFICAR]
    assert "Desactivado" in registros[1].detalle and "Contraseña cambiada" in registros[1].detalle
    assert "Clave-Nueva" not in registros[1].detalle  # nunca la contraseña
    assert RegistroBitacora.objects.filter(modulo="Roles y permisos", objeto="recepcion").exists()


# --- Acceso ---

def test_sin_rol_no_accede(client, db):
    c = _entrar(client, _usuario("nadie"))
    assert c.get(reverse("usuarios:lista")).status_code == 403
    assert c.get(reverse("usuarios:nuevo")).status_code == 403


def test_sin_sesion_redirige_al_login(client, db):
    assert client.get(reverse("usuarios:lista")).status_code == 302


def test_usuarios_en_el_menu(dra, soporte):
    for u in (dra, soporte):
        assert {m["nombre"]: m for m in menu_para(u)}["Usuarios"]["url"] == reverse("usuarios:lista")

# --- Mensajes de error específicos (pedido del usuario 2026-12-15) ---

def test_administrador_que_intenta_dar_el_rol_odontologa_ve_por_que_no(client, soporte):
    r = _entrar(client, soporte).post(reverse("usuarios:nuevo"), _datos(rol=ODONTOLOGA))
    assert "Solo la odontóloga puede asignar el rol Odontóloga." in r.content.decode()


def test_administrador_ve_que_permisos_no_puede_dar(client, soporte):
    html = _entrar(client, soporte).get(reverse("usuarios:nuevo")).content.decode()
    assert "El rol Odontóloga y el permiso de ver la bitácora solo los concede la odontóloga" in html


def test_cuenta_protegida_explica_por_que(client, soporte, dra):
    html = _entrar(client, soporte).get(reverse("usuarios:editar", args=[dra.pk])).content.decode()
    assert "La cuenta de la odontóloga solo la modifica ella." in html


def test_usuario_repetido_dice_cual(client, dra):
    r = _entrar(client, dra).post(reverse("usuarios:nuevo"), _datos(username="DRA"))
    assert "Ya existe el usuario «dra» (no se distinguen mayúsculas)." in r.content.decode()