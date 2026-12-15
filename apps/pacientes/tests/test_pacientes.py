"""RF-02 Pacientes: registrar, editar y buscar. RNF-03: consentimiento. RF-10: queda en la bitácora. RF-01: solo la odontóloga."""
import datetime
import re

from django.core.exceptions import ValidationError

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from apps.bitacora.models import RegistroBitacora
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA
from apps.pacientes.models import Paciente
from apps.pacientes.services import edad, es_menor

HOY = datetime.date(2026, 12, 15)


def _usuario(nombre, rol=None, **extra):
    u = get_user_model().objects.create_user(nombre, password="Clave-Segura-2026", **extra)
    if rol:
        u.groups.add(Group.objects.get(name=rol))
    return u


@pytest.fixture
def odontologa(db):
    return _usuario("dra", ODONTOLOGA)


@pytest.fixture
def cliente(client, odontologa):
    client.force_login(odontologa)
    return client


def _hace(anios, dias=0):
    hoy = timezone.localdate()
    return hoy.replace(year=hoy.year - anios) - datetime.timedelta(days=dias)


def _datos(**cambios):
    datos = {
        "nombres": "María José Vera Alava",
        "telefono": "0991234567",
        "fecha_nacimiento": _hace(30).isoformat(),
        "correo": "",
        "representante_nombres": "",
        "representante_parentesco": "",
        "representante_telefono": "",
        "consentimiento": "on",
    }
    datos.update(cambios)
    return {k: v for k, v in datos.items() if v is not None}


def _paciente(**cambios):
    valores = {"nombres": "Carlos Mendoza", "telefono": "+593987654321", "fecha_nacimiento": _hace(40),
               "consentimiento_fecha": timezone.now()}
    valores.update(cambios)
    return Paciente.objects.create(**valores)


# --- Reglas de edad (services.py) ---

@pytest.mark.parametrize("nacimiento, esperado", [
    (datetime.date(2008, 12, 15), 18),   # cumple 18 hoy
    (datetime.date(2008, 12, 16), 17),   # cumple 18 mañana
    (datetime.date(2000, 2, 29), 26),    # nacido en año bisiesto
    (datetime.date(2026, 12, 15), 0),
])
def test_edad_en_anios_cumplidos(nacimiento, esperado):
    assert edad(nacimiento, HOY) == esperado


def test_menor_de_edad_es_quien_no_cumple_18():
    assert es_menor(datetime.date(2008, 12, 16), HOY)
    assert not es_menor(datetime.date(2008, 12, 15), HOY)


# --- Registrar ---

def test_registrar_paciente_adulto(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos())
    assert r.status_code == 302
    p = Paciente.objects.get()
    assert p.nombres == "María José Vera Alava" and p.telefono == "+593991234567"  # formato internacional (pedido 2026-12-15)
    assert p.consentimiento_fecha is not None


@pytest.mark.parametrize("campo", ["nombres", "telefono", "fecha_nacimiento"])
def test_campos_obligatorios(cliente, campo):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(**{campo: ""}))
    assert r.status_code == 200 and campo in r.context["form"].errors
    assert not Paciente.objects.exists()


def test_correo_es_opcional_pero_valido(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(correo="no-es-correo"))
    assert "correo" in r.context["form"].errors
    cliente.post(reverse("pacientes:nuevo"), _datos(correo="maria@example.com"))
    assert Paciente.objects.get().correo == "maria@example.com"


@pytest.mark.parametrize("telefono", ["0891234567", "099123456", "09912345678", "09912a4567", "+51912345678"])
def test_telefono_debe_ser_09_y_10_digitos(cliente, telefono):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(telefono=telefono))
    assert "telefono" in r.context["form"].errors


def test_telefono_acepta_espacios_y_los_quita(cliente):
    cliente.post(reverse("pacientes:nuevo"), _datos(telefono="099 123 4567"))
    assert Paciente.objects.get().telefono == "+593991234567"


def test_fecha_de_nacimiento_no_puede_ser_futura(cliente):
    manana = timezone.localdate() + datetime.timedelta(days=1)
    r = cliente.post(reverse("pacientes:nuevo"), _datos(fecha_nacimiento=manana.isoformat()))
    assert "fecha_nacimiento" in r.context["form"].errors


# --- Representante (menor de 18) ---

def test_menor_sin_representante_se_rechaza(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(fecha_nacimiento=_hace(10).isoformat()))
    errores = r.context["form"].errors
    assert {"representante_nombres", "representante_parentesco", "representante_telefono"} <= set(errores)
    assert not Paciente.objects.exists()


def test_menor_con_representante_se_registra(cliente):
    cliente.post(reverse("pacientes:nuevo"), _datos(
        fecha_nacimiento=_hace(10).isoformat(), representante_nombres="Ana Vera",
        representante_parentesco="Madre", representante_telefono="0998887776"))
    p = Paciente.objects.get()
    assert p.es_menor and p.representante_nombres == "Ana Vera"


def test_telefono_del_representante_con_formato_valido(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(
        fecha_nacimiento=_hace(10).isoformat(), representante_nombres="Ana Vera",
        representante_parentesco="Madre", representante_telefono="12345"))
    assert "representante_telefono" in r.context["form"].errors


def test_quien_cumple_18_hoy_no_necesita_representante(cliente):
    cliente.post(reverse("pacientes:nuevo"), _datos(fecha_nacimiento=_hace(18).isoformat()))
    assert Paciente.objects.count() == 1


def test_un_dia_antes_de_cumplir_18_si_necesita_representante(cliente):
    un_dia_antes = timezone.localdate().replace(year=timezone.localdate().year - 18) + datetime.timedelta(days=1)
    r = cliente.post(reverse("pacientes:nuevo"), _datos(fecha_nacimiento=un_dia_antes.isoformat()))
    assert "representante_nombres" in r.context["form"].errors


def test_adulto_no_guarda_datos_de_representante(cliente):
    cliente.post(reverse("pacientes:nuevo"), _datos(representante_nombres="Alguien", representante_parentesco="Tío"))
    p = Paciente.objects.get()
    assert p.representante_nombres == "" and p.representante_parentesco == ""


# --- Consentimiento (RNF-03, LOPDP) ---

def test_sin_consentimiento_no_se_registra(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(consentimiento=None))
    assert "consentimiento" in r.context["form"].errors
    assert not Paciente.objects.exists()


def test_editar_conserva_la_fecha_del_consentimiento(cliente):
    p = _paciente()
    fecha = p.consentimiento_fecha
    cliente.post(reverse("pacientes:editar", args=[p.pk]), _datos(nombres="Carlos Mendoza Cedeño", consentimiento=None))
    p.refresh_from_db()
    assert p.nombres == "Carlos Mendoza Cedeño" and p.consentimiento_fecha == fecha


# --- Editar ---

def test_editar_paciente(cliente):
    p = _paciente()
    r = cliente.post(reverse("pacientes:editar", args=[p.pk]), _datos(telefono="0970000000"))
    assert r.status_code == 302
    p.refresh_from_db()
    assert p.telefono == "+593970000000"


def test_editar_paciente_inexistente_da_404(cliente):
    assert cliente.get(reverse("pacientes:editar", args=[999999])).status_code == 404


# --- Buscar ---

def test_buscar_por_nombre_sin_tildes_ni_mayusculas(cliente):
    _paciente(nombres="José Cedeño")
    _paciente(nombres="Lucía Zambrano", telefono="0911111111")
    html = cliente.get(reverse("pacientes:lista"), {"q": "jose cedeno"}).content.decode()
    assert "José Cedeño" in html and "Lucía Zambrano" not in html


def test_buscar_por_telefono(cliente):
    _paciente(nombres="José Cedeño", telefono="0991112233")
    _paciente(nombres="Lucía Zambrano", telefono="0911111111")
    html = cliente.get(reverse("pacientes:lista"), {"q": "0991112"}).content.decode()
    assert "José Cedeño" in html and "Lucía Zambrano" not in html


def test_lista_sin_resultados_muestra_mensaje(cliente):
    html = cliente.get(reverse("pacientes:lista"), {"q": "nadie"}).content.decode()
    assert "No hay pacientes" in html


def test_nombre_se_escapa_en_la_lista(cliente):
    _paciente(nombres="<script>alert(1)</script>")
    html = cliente.get(reverse("pacientes:lista")).content.decode()
    assert "<script>alert(1)</script>" not in html


# --- Bitácora (RF-10) ---

def test_registrar_y_editar_quedan_en_la_bitacora(cliente):
    cliente.post(reverse("pacientes:nuevo"), _datos())
    p = Paciente.objects.get()
    cliente.post(reverse("pacientes:editar", args=[p.pk]), _datos(telefono="0970000000", consentimiento=None))
    registros = RegistroBitacora.objects.filter(modulo="Pacientes").order_by("id")
    assert [r.accion for r in registros] == [RegistroBitacora.CREAR, RegistroBitacora.MODIFICAR]
    assert all(r.usuario_nombre == "dra" for r in registros)
    assert "Teléfono" in registros[1].detalle


def test_bitacora_no_guarda_los_datos_personales(cliente):
    """LOPDP: la bitácora dice qué campo cambió, no su valor."""
    p = _paciente()
    cliente.post(reverse("pacientes:editar", args=[p.pk]), _datos(telefono="0970000000", consentimiento=None))
    r = RegistroBitacora.objects.get(modulo="Pacientes")
    assert "0970000000" not in r.detalle and "0987654321" not in r.detalle


def test_guardar_sin_cambios_no_llena_la_bitacora(cliente):
    p = _paciente()
    datos = _datos(nombres=p.nombres, telefono="0987654321", fecha_nacimiento=p.fecha_nacimiento.isoformat(), consentimiento=None)
    cliente.post(reverse("pacientes:editar", args=[p.pk]), datos)
    assert not RegistroBitacora.objects.filter(modulo="Pacientes").exists()


# --- Acceso (RF-01, RNF-03) ---

def test_sin_sesion_redirige_al_login(client, db):
    for url in (reverse("pacientes:lista"), reverse("pacientes:nuevo")):
        r = client.get(url)
        assert r.status_code == 302 and reverse("login") in r.url


def test_administrador_no_accede_a_pacientes(client, db):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    assert client.get(reverse("pacientes:lista")).status_code == 403
    assert client.post(reverse("pacientes:nuevo"), _datos()).status_code == 403
    assert not Paciente.objects.exists()


def test_superusuario_administrador_tampoco_accede(client, db):
    client.force_login(_usuario("vodruk", ADMINISTRADOR, is_superuser=True, is_staff=True))
    assert client.get(reverse("pacientes:lista")).status_code == 403


def test_pacientes_en_el_menu_solo_de_la_odontologa(client, cliente):
    assert reverse("pacientes:lista") in cliente.get(reverse("inicio")).content.decode()
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    assert reverse("pacientes:lista") not in client.get(reverse("inicio")).content.decode()


def test_boton_nuevo_paciente_en_inicio(cliente):
    assert reverse("pacientes:nuevo") in cliente.get(reverse("inicio")).content.decode()


def test_paciente_no_se_registra_en_el_admin():
    from django.contrib import admin
    assert Paciente not in admin.site._registry


def test_pagina_403_en_espanol(client, db):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    r = client.get(reverse("pacientes:lista"))
    assert r.status_code == 403 and "No tienes acceso" in r.content.decode()


def test_lista_de_pacientes_en_grilla_con_contador(cliente):
    hoy = timezone.localdate()
    for i in range(23):
        Paciente.objects.create(nombres=f"Paciente {i:02d}", telefono=f"09900000{i:02d}", fecha_nacimiento=hoy.replace(year=hoy.year - 30),
                                consentimiento_fecha=timezone.now())
    html = cliente.get(reverse("pacientes:lista")).content.decode()
    assert "dg-grid" in html and 'data-label="Teléfono"' in html and "Mostrando 1–20 de 23 pacientes" in html

# --- Mensajes de error específicos (pedido del usuario 2026-12-15) ---

def test_telefono_invalido_muestra_el_formato_esperado(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(telefono="12345"))
    assert "10 dígitos que empiece con 09, por ejemplo 0991234567" in r.content.decode()


def test_menor_sin_representante_dice_su_edad_y_que_falta(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(fecha_nacimiento=_hace(12).isoformat()))
    assert "El paciente tiene 12 años: registra a su representante (nombre, parentesco y teléfono)." in r.content.decode()


def test_fecha_futura_dice_la_fecha_de_hoy(cliente):
    manana = timezone.localdate() + datetime.timedelta(days=1)
    r = cliente.post(reverse("pacientes:nuevo"), _datos(fecha_nacimiento=manana.isoformat()))
    assert f"no puede ser posterior a hoy ({timezone.localdate():%d/%m/%Y})" in r.content.decode()

# --- Teléfono con código de país, menor sin contacto propio y formulario por pasos (pedido 2026-12-15) ---

from apps.pacientes import telefonos  # noqa: E402


@pytest.mark.parametrize("pais, escrito, guardado", [
    ("EC", "099 123 4567", "+593991234567"), ("EC", "+593 99 123 4567", "+593991234567"), ("EC", "593991234567", "+593991234567"),
    ("PE", "912 345 678", "+51912345678"), ("CO", "300 123 4567", "+573001234567"), ("VE", "0412-1234567", "+584121234567"),
    ("US", "(202) 555-0123", "+12025550123"), ("ES", "612 34 56 78", "+34612345678"),
])
def test_telefono_se_guarda_con_codigo_de_pais(pais, escrito, guardado):
    assert telefonos.normalizar(pais, escrito) == guardado


@pytest.mark.parametrize("pais, escrito, mensaje", [
    ("EC", "12345", "Para Ecuador escribe un celular de 10 dígitos"),
    ("PE", "812345678", "no es un celular válido de Perú; por ejemplo 912345678"),
    ("EC", "+51912345678", "Ese número no es de Ecuador (+593). Elige su país en la lista."),
])
def test_telefono_invalido_explica_segun_el_pais(pais, escrito, mensaje):
    with pytest.raises(ValidationError, match=re.escape(mensaje)):
        telefonos.normalizar(pais, escrito)


def test_telefono_legible_con_bandera():
    assert telefonos.legible("+593991234567") == "099 123 4567"
    assert telefonos.legible("+51912345678") == "+51 912 345 678"
    assert telefonos.pais_de("+51912345678") == "pe" and telefonos.pais_de("") == ""
    assert telefonos.separar("+51912345678") == ("PE", "912345678")


def test_registrar_paciente_de_peru(cliente):
    cliente.post(reverse("pacientes:nuevo"), _datos(telefono_pais="PE", telefono="912345678"))
    assert Paciente.objects.get().telefono == "+51912345678"


def test_la_lista_muestra_el_telefono_con_bandera(cliente):
    _paciente(telefono="+51912345678")
    html = cliente.get(reverse("pacientes:lista")).content.decode()
    assert "+51 912 345 678" in html and "img/banderas/pe.svg" in html


def test_buscar_por_telefono_como_se_escribe_aunque_se_guarde_con_codigo(cliente):
    _paciente(nombres="José Cedeño", telefono="+593991112233")
    _paciente(nombres="Lucía Zambrano", telefono="+593911111111")
    html = cliente.get(reverse("pacientes:lista"), {"q": "0991112"}).content.decode()
    assert "José Cedeño" in html and "Lucía Zambrano" not in html


def test_editar_muestra_el_numero_como_se_escribe(cliente):
    p = _paciente(telefono="+51912345678")
    form = cliente.get(reverse("pacientes:editar", args=[p.pk])).context["form"]
    assert form["telefono"].value() == "912345678" and form["telefono_pais"].value() == "PE"


def test_menor_no_lleva_telefono_ni_correo_propios(cliente):
    cliente.post(reverse("pacientes:nuevo"), _datos(
        fecha_nacimiento=_hace(10).isoformat(), telefono="0991234567", correo="nino@example.com",
        representante_nombres="Ana Vera", representante_parentesco="Madre", representante_telefono="0998887776"))
    p = Paciente.objects.get()
    assert p.telefono == "" and p.correo == "" and p.representante_telefono == "+593998887776"


def test_menor_se_registra_sin_telefono_propio(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(
        fecha_nacimiento=_hace(10).isoformat(), telefono="", representante_nombres="Ana Vera",
        representante_parentesco="Madre", representante_telefono="0998887776"))
    assert r.status_code == 302


def test_adulto_sin_telefono_se_rechaza_con_motivo(cliente):
    r = cliente.post(reverse("pacientes:nuevo"), _datos(telefono=""))
    assert "Escribe el teléfono del paciente (es mayor de edad)." in r.content.decode()


def test_formulario_nuevo_va_por_pasos(cliente):
    html = cliente.get(reverse("pacientes:nuevo")).content.decode()
    assert 'data-paso="1"' in html and 'data-paso="adulto"' in html and 'data-paso="menor"' in html
    assert "Escribe el nombre y la fecha de nacimiento para continuar" in html
    assert "Ecuador +593" in html and "Perú +51" in html and "img/banderas/ec.svg" in html


def test_migracion_pasa_los_telefonos_antiguos_a_formato_internacional():
    import importlib

    migracion = importlib.import_module("apps.pacientes.migrations.0002_telefono_internacional")
    assert migracion.a_internacional("0991234567") == "+593991234567"
    assert migracion.a_internacional("") == ""
    assert migracion.a_internacional("+51912345678") == "+51912345678"