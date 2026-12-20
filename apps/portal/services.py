"""Reglas del portal del paciente (RF-12): acceso con contraseña temporal, términos LOPDP y próximas citas."""
import datetime
import secrets

from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone

from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar

MODULO = "Portal del paciente"
HORAS_CLAVE_TEMPORAL = 24
TERMINOS_VERSION = "1.0"  # al cambiar el texto de los términos, subir la versión: el paciente los vuelve a aceptar


class AccesoNoValido(Exception):
    pass


def es_paciente(usuario):
    return usuario.is_authenticated and hasattr(usuario, "acceso_paciente")


def motivo_sin_acceso(paciente):
    """Por qué ese paciente no puede tener portal, o None."""
    if paciente.es_menor:
        return "El paciente es menor de edad: el portal es solo para adultos."
    if not paciente.correo:
        return "El paciente no tiene correo: escríbelo en su ficha para enviarle el acceso."
    return None


@transaction.atomic
def enviar_acceso(paciente, actor):
    """Crea (o renueva) la cuenta del paciente y le envía por correo su usuario y una contraseña temporal de 24 h.
    Si el correo no sale, no queda nada guardado."""
    from apps.configuracion.models import Configuracion

    from .models import AccesoPaciente

    motivo = motivo_sin_acceso(paciente)
    if motivo:
        raise AccesoNoValido(motivo)
    correo = paciente.correo.strip().lower()
    acceso = AccesoPaciente.objects.select_related("usuario").filter(paciente=paciente).first()
    usuario = acceso.usuario if acceso else None
    otro = get_user_model().objects.filter(username__iexact=correo).exclude(pk=getattr(usuario, "pk", None)).exists()
    if otro:
        raise AccesoNoValido(f"El correo {correo} ya lo usa otra cuenta; usa otro correo para el paciente.")
    usuario = usuario or get_user_model()(username=correo)
    usuario.username = usuario.email = correo
    usuario.is_active = True
    clave = secrets.token_urlsafe(9)
    usuario.set_password(clave)
    usuario.save()
    vence = timezone.now() + datetime.timedelta(hours=HORAS_CLAVE_TEMPORAL)
    nuevo = acceso is None
    acceso = acceso or AccesoPaciente(paciente=paciente, usuario=usuario)
    acceso.activo, acceso.debe_cambiar_clave, acceso.clave_temporal_vence, acceso.enviado = True, True, vence, timezone.now()
    acceso.save()
    nombre = Configuracion.obtener().nombre
    contexto = {"paciente": paciente, "usuario": correo, "clave": clave, "horas": HORAS_CLAVE_TEMPORAL, "consultorio": nombre}
    try:
        send_mail(f"Tu acceso al portal de pacientes de {nombre}", render_to_string("portal/correo_acceso.txt", contexto),
                  None, [correo], fail_silently=False)
    except Exception as e:  # el SMTP puede fallar de muchas formas; se deshace todo
        raise AccesoNoValido("No se pudo enviar el correo con el acceso. Revisa la conexión o la configuración del correo "
                             f"del consultorio e inténtalo de nuevo. ({e.__class__.__name__})") from e
    registrar(actor, MODULO, RegistroBitacora.CREAR if nuevo else RegistroBitacora.MODIFICAR, paciente,
              "Acceso enviado al correo del paciente (contraseña temporal de 24 h)")
    return acceso


@transaction.atomic
def quitar_acceso(paciente, actor):
    acceso = paciente.acceso
    acceso.activo = False
    acceso.save(update_fields=["activo"])
    acceso.usuario.is_active = False
    acceso.usuario.save(update_fields=["is_active"])
    registrar(actor, MODULO, RegistroBitacora.MODIFICAR, paciente, "Acceso al portal desactivado")


def clave_vencida(acceso):
    return acceso.debe_cambiar_clave and acceso.clave_temporal_vence is not None and acceso.clave_temporal_vence < timezone.now()


@transaction.atomic
def clave_cambiada(acceso):
    acceso.debe_cambiar_clave, acceso.clave_temporal_vence = False, None
    acceso.save(update_fields=["debe_cambiar_clave", "clave_temporal_vence"])
    registrar(acceso.usuario, MODULO, RegistroBitacora.MODIFICAR, acceso.paciente, "El paciente cambió su contraseña")


def terminos_al_dia(acceso):
    return acceso.terminos_version == TERMINOS_VERSION and acceso.terminos_aceptados is not None


@transaction.atomic
def aceptar_terminos(acceso):
    acceso.terminos_version, acceso.terminos_aceptados = TERMINOS_VERSION, timezone.now()
    acceso.save(update_fields=["terminos_version", "terminos_aceptados"])
    registrar(acceso.usuario, MODULO, RegistroBitacora.MODIFICAR, acceso.paciente, f"Términos aceptados (versión {TERMINOS_VERSION})")


def proximas_citas(paciente):
    from apps.agenda.models import Cita

    return (paciente.citas.filter(inicio__gte=timezone.now(), estado=Cita.PROGRAMADA)
            .select_related("servicio").order_by("inicio"))
