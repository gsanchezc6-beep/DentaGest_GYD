"""Portal del paciente (requisito nuevo RF-12, pedido del usuario 2026-12-15, opción 1 «portal mínimo»):
el paciente adulto con correo recibe un usuario y una contraseña temporal (vence en 24 h y se cambia al entrar),
acepta los términos LOPDP, ve sus próximas citas y puede volver a leer los términos que aceptó. Nada más."""
import datetime
import re

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Cita
from apps.bitacora.models import RegistroBitacora
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA
from apps.pacientes.models import Paciente
from apps.portal import services
from apps.portal.models import AccesoPaciente
from apps.servicios.models import Servicio

CLAVE_NUEVA = "Mi-Clave-Nueva-2027"


def _usuario(nombre, rol=None):
    u = get_user_model().objects.create_user(nombre, password="Clave-Segura-2026")
    if rol:
        u.groups.add(Group.objects.get(name=rol))
    return u


@pytest.fixture
def dra(db):
    return _usuario("dra", ODONTOLOGA)


@pytest.fixture
def paciente(db):
    hoy = timezone.localdate()
    return Paciente.objects.create(nombres="María Vera", telefono="+593991234567", correo="Maria.Vera@Ejemplo.com",
                                   fecha_nacimiento=hoy.replace(year=hoy.year - 30), consentimiento_fecha=timezone.now())


def _clave_del_correo():
    return re.search(r"Contraseña temporal: (\S+)", mail.outbox[-1].body).group(1)


def _entrar(client, usuario, clave):
    return client.post(reverse("login"), {"username": usuario, "password": clave})


def _cita(paciente, dias, hora="10:00", estado=Cita.PROGRAMADA):
    fecha = timezone.localdate() + datetime.timedelta(days=dias)
    inicio = timezone.make_aware(datetime.datetime.combine(fecha, datetime.time.fromisoformat(hora)))
    s = Servicio.objects.get(nombre="Resina simple")
    return Cita.objects.create(paciente=paciente, servicio=s, inicio=inicio, fin=inicio + datetime.timedelta(minutes=30),
                               duracion_minutos=30, estado=estado)


def _listo(client, paciente, dra):
    """Acceso enviado, primera entrada, contraseña cambiada y términos aceptados."""
    services.enviar_acceso(paciente, dra)
    _entrar(client, "maria.vera@ejemplo.com", _clave_del_correo())
    client.post(reverse("portal:clave"), {"new_password1": CLAVE_NUEVA, "new_password2": CLAVE_NUEVA})
    client.post(reverse("portal:terminos"), {"acepto": "on"})
    return client


# --- Enviar el acceso ---

def test_enviar_acceso_crea_usuario_y_manda_correo_con_clave_temporal(paciente, dra):
    acceso = services.enviar_acceso(paciente, dra)
    u = acceso.usuario
    assert u.username == "maria.vera@ejemplo.com" and u.email == "maria.vera@ejemplo.com"
    assert acceso.debe_cambiar_clave and acceso.activo
    assert acceso.clave_temporal_vence - timezone.now() > datetime.timedelta(hours=23, minutes=59)
    correo = mail.outbox[-1]
    assert correo.to == ["maria.vera@ejemplo.com"] and "Usuario: maria.vera@ejemplo.com" in correo.body
    assert "vence en 24 horas" in correo.body and u.check_password(_clave_del_correo())


def test_el_usuario_del_paciente_no_tiene_rol_del_consultorio(paciente, dra, client):
    services.enviar_acceso(paciente, dra)
    _entrar(client, "maria.vera@ejemplo.com", _clave_del_correo())
    for url in ("agenda:dia", "pacientes:lista", "cobros:lista", "reportes:caja", "bitacora:lista", "usuarios:lista"):
        assert client.get(reverse(url)).status_code == 403


def test_menor_o_sin_correo_no_recibe_acceso(db, dra):
    hoy = timezone.localdate()
    menor = Paciente.objects.create(nombres="Niño", fecha_nacimiento=hoy.replace(year=hoy.year - 10), consentimiento_fecha=timezone.now(),
                                    representante_nombres="Ana", representante_parentesco="Madre", representante_telefono="+593998887776")
    sin_correo = Paciente.objects.create(nombres="Sin Correo", telefono="+593991112233", fecha_nacimiento=hoy.replace(year=hoy.year - 40),
                                         consentimiento_fecha=timezone.now())
    with pytest.raises(services.AccesoNoValido, match="menor de edad"):
        services.enviar_acceso(menor, dra)
    with pytest.raises(services.AccesoNoValido, match="no tiene correo"):
        services.enviar_acceso(sin_correo, dra)
    assert not mail.outbox


def test_correo_que_ya_usa_otra_cuenta_se_rechaza(paciente, dra):
    _usuario("maria.vera@ejemplo.com")
    with pytest.raises(services.AccesoNoValido, match="ya lo usa otra cuenta"):
        services.enviar_acceso(paciente, dra)


def test_reenviar_cambia_la_clave_y_renueva_el_plazo(paciente, dra):
    services.enviar_acceso(paciente, dra)
    primera = _clave_del_correo()
    acceso = services.enviar_acceso(paciente, dra)
    assert len(mail.outbox) == 2 and not acceso.usuario.check_password(primera)
    assert AccesoPaciente.objects.count() == 1


def test_bitacora_registra_el_envio_sin_la_clave(paciente, dra):
    services.enviar_acceso(paciente, dra)
    r = RegistroBitacora.objects.get(modulo="Portal del paciente")
    assert r.accion == RegistroBitacora.CREAR and "Acceso enviado" in r.detalle
    assert _clave_del_correo() not in r.detalle


def test_si_el_correo_falla_no_queda_nada_a_medias(paciente, dra, settings):
    settings.EMAIL_BACKEND = "apps.portal.tests.test_portal.CorreoQueFalla"
    with pytest.raises(services.AccesoNoValido, match="No se pudo enviar el correo"):
        services.enviar_acceso(paciente, dra)
    assert not AccesoPaciente.objects.exists() and not get_user_model().objects.filter(username="maria.vera@ejemplo.com").exists()


class CorreoQueFalla:
    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, mensajes):
        raise OSError("SMTP caído")


# --- Desde la ficha del paciente ---

def test_al_registrar_un_adulto_con_correo_se_puede_enviar_el_acceso(client, dra):
    client.force_login(dra)
    hoy = timezone.localdate()
    client.post(reverse("pacientes:nuevo"), {
        "nombres": "Luis Mora", "fecha_nacimiento": hoy.replace(year=hoy.year - 40).isoformat(), "telefono_pais": "EC",
        "telefono": "0991234567", "correo": "luis@ejemplo.com", "consentimiento": "on", "enviar_acceso": "on"})
    assert AccesoPaciente.objects.get().usuario.username == "luis@ejemplo.com" and len(mail.outbox) == 1


def test_boton_enviar_y_quitar_acceso_en_la_ficha(client, dra, paciente):
    client.force_login(dra)
    html = client.get(reverse("pacientes:editar", args=[paciente.pk])).content.decode()
    assert "Enviar acceso al portal" in html
    client.post(reverse("portal:enviar", args=[paciente.pk]))
    assert AccesoPaciente.objects.get().activo
    assert "Reenviar contraseña temporal" in client.get(reverse("pacientes:editar", args=[paciente.pk])).content.decode()
    client.post(reverse("portal:quitar", args=[paciente.pk]))
    acceso = AccesoPaciente.objects.get()
    assert not acceso.activo and not acceso.usuario.is_active


def test_solo_la_odontologa_envia_accesos(client, paciente):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    assert client.post(reverse("portal:enviar", args=[paciente.pk])).status_code == 403
    assert not mail.outbox


def test_la_cuenta_del_paciente_no_aparece_en_usuarios(client, paciente, dra):
    services.enviar_acceso(paciente, dra)
    client.force_login(dra)
    assert "maria.vera@ejemplo.com" not in client.get(reverse("usuarios:lista")).content.decode()
    u = AccesoPaciente.objects.get().usuario
    assert client.get(reverse("usuarios:editar", args=[u.pk])).status_code == 403


# --- Primera entrada: cambiar la clave y aceptar los términos ---

def test_primera_entrada_obliga_a_cambiar_la_clave(client, paciente, dra):
    services.enviar_acceso(paciente, dra)
    r = _entrar(client, "maria.vera@ejemplo.com", _clave_del_correo())
    assert r.status_code == 302
    r = client.get(reverse("inicio"), follow=True)
    assert r.redirect_chain[-1][0] == reverse("portal:clave")
    assert client.get(reverse("portal:inicio")).url == reverse("portal:clave")


def test_clave_temporal_vencida_no_deja_entrar(client, paciente, dra):
    acceso = services.enviar_acceso(paciente, dra)
    clave = _clave_del_correo()
    AccesoPaciente.objects.filter(pk=acceso.pk).update(clave_temporal_vence=timezone.now() - datetime.timedelta(minutes=1))
    _entrar(client, "maria.vera@ejemplo.com", clave)
    r = client.get(reverse("portal:inicio"), follow=True)
    assert "Tu contraseña temporal venció" in r.content.decode()
    assert "_auth_user_id" not in client.session


def test_nueva_clave_se_valida(client, paciente, dra):
    services.enviar_acceso(paciente, dra)
    _entrar(client, "maria.vera@ejemplo.com", _clave_del_correo())
    r = client.post(reverse("portal:clave"), {"new_password1": "corta", "new_password2": "corta"})
    assert r.status_code == 200 and AccesoPaciente.objects.get().debe_cambiar_clave


def test_tras_cambiar_la_clave_pide_aceptar_los_terminos(client, paciente, dra):
    services.enviar_acceso(paciente, dra)
    _entrar(client, "maria.vera@ejemplo.com", _clave_del_correo())
    r = client.post(reverse("portal:clave"), {"new_password1": CLAVE_NUEVA, "new_password2": CLAVE_NUEVA})
    acceso = AccesoPaciente.objects.get()
    assert not acceso.debe_cambiar_clave and acceso.clave_temporal_vence is None
    assert r.url == reverse("portal:inicio")
    assert client.get(reverse("portal:inicio")).url == reverse("portal:terminos")


def test_sin_marcar_acepto_no_avanza(client, paciente, dra):
    services.enviar_acceso(paciente, dra)
    _entrar(client, "maria.vera@ejemplo.com", _clave_del_correo())
    client.post(reverse("portal:clave"), {"new_password1": CLAVE_NUEVA, "new_password2": CLAVE_NUEVA})
    r = client.post(reverse("portal:terminos"), {})
    assert "Marca la casilla para aceptar los términos" in r.content.decode()
    assert AccesoPaciente.objects.get().terminos_aceptados is None


def test_aceptar_terminos_guarda_version_y_fecha_y_se_pueden_releer(client, paciente, dra):
    _listo(client, paciente, dra)
    acceso = AccesoPaciente.objects.get()
    assert acceso.terminos_version == services.TERMINOS_VERSION and acceso.terminos_aceptados
    html = client.get(reverse("portal:terminos")).content.decode()
    assert f"Aceptaste la versión {services.TERMINOS_VERSION} el" in html
    assert "Ley Orgánica de Protección de Datos Personales" in html
    assert RegistroBitacora.objects.filter(modulo="Portal del paciente", detalle__contains="Términos aceptados").exists()


# --- Lo que ve el paciente ---

def test_ve_solo_sus_proximas_citas(client, paciente, dra):
    otro = Paciente.objects.create(nombres="Otra Persona", telefono="+593991112233", fecha_nacimiento=paciente.fecha_nacimiento,
                                   consentimiento_fecha=timezone.now())
    _cita(paciente, 3, "10:00")
    _cita(paciente, 5, "11:00", estado=Cita.CANCELADA)
    _cita(paciente, -3, "09:00", estado=Cita.ATENDIDA)
    _cita(otro, 4, "12:00")
    _listo(client, paciente, dra)
    html = client.get(reverse("portal:inicio")).content.decode()
    cuando = timezone.localdate() + datetime.timedelta(days=3)
    assert f"{cuando:%d/%m/%Y}" in html and "10:00" in html and "Resina simple" in html
    assert "11:00" not in html and "09:00" not in html and "Otra Persona" not in html and "12:00" not in html
    assert "$" not in html  # ni cobros ni precios


def test_sin_citas_lo_dice(client, paciente, dra):
    _listo(client, paciente, dra)
    assert "No tienes citas próximas" in client.get(reverse("portal:inicio")).content.decode()


def test_acceso_quitado_no_entra(client, paciente, dra):
    _listo(client, paciente, dra)
    services.quitar_acceso(paciente, dra)
    client.logout()
    _entrar(client, "maria.vera@ejemplo.com", CLAVE_NUEVA)
    assert "_auth_user_id" not in client.session


def test_personal_del_consultorio_no_usa_el_portal(client, dra):
    client.force_login(dra)
    assert client.get(reverse("portal:inicio")).status_code == 403


def test_portal_sin_sesion_va_al_login(client, db):
    assert client.get(reverse("portal:inicio")).url.startswith(reverse("login"))