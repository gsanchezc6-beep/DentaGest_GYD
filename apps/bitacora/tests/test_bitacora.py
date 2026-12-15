"""RF-10 Bitácora: solo inserción; registra cambios de roles y permisos; la ven la odontóloga y quien tenga "ver bitácora"."""
import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, InternalError, ProgrammingError, connection, transaction
from django.urls import reverse

from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA

CLAVE = "Clave-Segura-2026"


def _usuario(nombre, rol=None, **extra):
    u = get_user_model().objects.create_user(nombre, password=CLAVE, **extra)
    if rol:
        u.groups.add(Group.objects.get(name=rol))
    return u


@pytest.fixture
def odontologa(db):
    return _usuario("dra", ODONTOLOGA)


@pytest.fixture
def administrador(db):
    return _usuario("soporte", ADMINISTRADOR)


@pytest.fixture
def registro(odontologa):
    return registrar(odontologa, "Pacientes", RegistroBitacora.CREAR, "Paciente 1")


# --- Registro ---

def test_registrar_guarda_usuario_fecha_modulo_y_accion(odontologa):
    r = registrar(odontologa, "Servicios", RegistroBitacora.MODIFICAR, "Resina simple", "precio 15 → 16")
    r.refresh_from_db()
    assert r.usuario == odontologa and r.usuario_nombre == "dra"
    assert r.fecha is not None
    assert (r.modulo, r.accion, r.objeto, r.detalle) == ("Servicios", "modificar", "Resina simple", "precio 15 → 16")


def test_accion_invalida_se_rechaza(odontologa):
    with pytest.raises(ValueError):
        registrar(odontologa, "Pacientes", "borrar_todo", "x")


def test_borrar_usuario_no_toca_la_bitacora(registro, odontologa):
    odontologa.delete()
    registro.refresh_from_db()
    assert registro.usuario_nombre == "dra" and registro.objeto == "Paciente 1"


# --- Solo inserción (modelo y base de datos) ---

def test_no_se_puede_modificar(registro):
    registro.detalle = "cambiado"
    with pytest.raises(PermissionDenied):
        registro.save()


def test_no_se_puede_eliminar(registro):
    with pytest.raises(PermissionDenied):
        registro.delete()


def test_no_se_puede_modificar_ni_borrar_en_lote(registro):
    with pytest.raises(PermissionDenied):
        RegistroBitacora.objects.all().update(detalle="x")
    with pytest.raises(PermissionDenied):
        RegistroBitacora.objects.all().delete()


@pytest.mark.django_db  # sin transaction=True: el vaciado entre pruebas usa TRUNCATE, que el trigger también bloquea
def test_la_base_rechaza_update_y_delete_directos():
    u = _usuario("dra2", ODONTOLOGA)
    r = registrar(u, "Pacientes", RegistroBitacora.CREAR, "x")
    tabla = RegistroBitacora._meta.db_table
    for sql in (f"UPDATE {tabla} SET detalle = 'x' WHERE id = %s", f"DELETE FROM {tabla} WHERE id = %s", f"TRUNCATE {tabla}"):
        with pytest.raises((InternalError, IntegrityError, ProgrammingError)):
            with transaction.atomic(), connection.cursor() as c:
                c.execute(sql, [r.pk] if "%s" in sql else None)
    assert RegistroBitacora.objects.filter(pk=r.pk, detalle="").exists()


@pytest.mark.django_db
def test_sin_permisos_de_agregar_cambiar_o_borrar():
    codigos = set(Permission.objects.filter(content_type__app_label="bitacora").values_list("codename", flat=True))
    assert codigos == {"ver_bitacora"}


# --- Cambios de roles y permisos se registran solos ---

def test_registra_asignacion_y_retiro_de_rol(odontologa):
    u = _usuario("nuevo")
    grupo = Group.objects.get(name=ADMINISTRADOR)
    u.groups.add(grupo)
    u.groups.remove(grupo)
    acciones = list(RegistroBitacora.objects.filter(modulo="Roles y permisos", objeto="nuevo").values_list("accion", "detalle"))
    assert ("modificar", "Rol asignado: Administrador") in acciones
    assert ("modificar", "Rol retirado: Administrador") in acciones


def test_registra_permiso_directo(odontologa):
    u = _usuario("auditor")
    u.user_permissions.add(Permission.objects.get(codename="ver_bitacora"))
    assert RegistroBitacora.objects.filter(modulo="Roles y permisos", objeto="auditor", detalle__contains="ver_bitacora").exists()


def test_registra_permisos_de_un_rol(db):
    Group.objects.get(name=ADMINISTRADOR).permissions.add(Permission.objects.get(codename="ver_bitacora"))
    assert RegistroBitacora.objects.filter(modulo="Roles y permisos", objeto="Administrador", detalle__contains="ver_bitacora").exists()


# --- Consulta ---

def test_odontologa_ve_la_bitacora(client, odontologa, registro):
    client.force_login(odontologa)
    r = client.get(reverse("bitacora:lista"))
    assert r.status_code == 200 and "Paciente 1" in r.content.decode()


def test_administrador_sin_permiso_no_la_ve(client, administrador):
    client.force_login(administrador)
    assert client.get(reverse("bitacora:lista")).status_code == 403


def test_administrador_con_permiso_la_ve(client, administrador, registro):
    administrador.user_permissions.add(Permission.objects.get(codename="ver_bitacora"))
    client.force_login(administrador)
    assert client.get(reverse("bitacora:lista")).status_code == 200


@pytest.mark.django_db
def test_sin_sesion_redirige_al_login(client):
    r = client.get(reverse("bitacora:lista"))
    assert r.status_code == 302 and r.url.startswith(reverse("login"))


def test_filtra_por_modulo(client, odontologa, registro):
    registrar(odontologa, "Servicios", RegistroBitacora.CREAR, "Limpieza")
    client.force_login(odontologa)
    html = client.get(reverse("bitacora:lista"), {"modulo": "Servicios"}).content.decode()
    assert "Limpieza" in html and "Paciente 1" not in html


def test_fecha_mal_escrita_no_rompe_la_consulta(client, odontologa, registro):
    client.force_login(odontologa)
    assert client.get(reverse("bitacora:lista"), {"desde": "ayer", "hasta": "2026-13-40"}).status_code == 200


def test_bitacora_en_menu_solo_con_permiso(client, administrador):
    client.force_login(administrador)
    assert reverse("bitacora:lista") not in client.get(reverse("inicio")).content.decode()
    administrador.user_permissions.add(Permission.objects.get(codename="ver_bitacora"))
    administrador = get_user_model().objects.get(pk=administrador.pk)  # limpia la caché de permisos
    client.force_login(administrador)
    assert reverse("bitacora:lista") in client.get(reverse("inicio")).content.decode()


# --- Admin ---

def test_admin_bitacora_solo_lectura(rf, odontologa):
    modelo_admin = admin.site._registry[RegistroBitacora]
    req = rf.get("/")
    req.user = get_user_model().objects.create_superuser("root", password=CLAVE)
    assert not modelo_admin.has_add_permission(req)
    assert not modelo_admin.has_change_permission(req)
    assert not modelo_admin.has_delete_permission(req)
    assert modelo_admin.has_view_permission(req)


def test_admin_sin_modelos_clinicos():
    # RF-01 / LOPDP: el admin (incluido el superusuario) no expone pacientes, citas, cobros ni historia clínica.
    prohibidas = {"pacientes", "clinica", "agenda", "cobros"}
    assert not {m._meta.app_label for m in admin.site._registry} & prohibidas


# --- Tabla tipo «gridview»: contador, páginas numeradas y tarjetas en móvil (pedido del usuario, 2026-12-15) ---

def test_paginacion_con_contador_y_paginas_numeradas(client, odontologa):
    for i in range(60):
        registrar(odontologa, "Pacientes", RegistroBitacora.CREAR, f"Paciente {i}")
    client.force_login(odontologa)
    html = client.get(reverse("bitacora:lista"), {"modulo": "Pacientes"}).content.decode()
    assert "Mostrando 1–25 de 60 registros" in html
    assert "modulo=Pacientes&amp;pagina=3" in html  # conserva el filtro y llega a la última página
    html = client.get(reverse("bitacora:lista"), {"modulo": "Pacientes", "pagina": "3"}).content.decode()
    assert "Mostrando 51–60 de 60 registros" in html and 'aria-current="page"' in html


def test_pagina_fuera_de_rango_muestra_la_ultima(client, odontologa):
    for i in range(30):
        registrar(odontologa, "Pacientes", RegistroBitacora.CREAR, f"Paciente {i}")
    client.force_login(odontologa)
    assert "Mostrando 26–30 de 30 registros" in client.get(reverse("bitacora:lista"), {"modulo": "Pacientes", "pagina": "999"}).content.decode()


def test_tabla_con_estilo_de_grilla_y_etiquetas_para_movil(client, odontologa, registro):
    client.force_login(odontologa)
    html = client.get(reverse("bitacora:lista"), {"modulo": "Pacientes"}).content.decode()  # sin el registro del rol asignado
    assert "dg-grid" in html and 'data-label="Fecha y hora"' in html and 'data-label="Objeto y detalle"' in html
    assert "Mostrando 1–1 de 1 registro" in html