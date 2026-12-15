"""Reglas de negocio de pacientes (RF-02, RNF-03, RF-10)."""
from django.db import transaction
from django.utils import timezone

from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar

MAYORIA_DE_EDAD = 18
MODULO = "Pacientes"


def edad(nacimiento, hoy=None):
    """Años cumplidos a la fecha (America/Guayaquil por defecto)."""
    hoy = hoy or timezone.localdate()
    return hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))


def es_menor(nacimiento, hoy=None):
    return edad(nacimiento, hoy) < MAYORIA_DE_EDAD


def puede_gestionar(usuario):
    """RF-01: pacientes solo para la odontóloga. Ni el Administrador ni un superusuario sin ese rol."""
    from apps.cuentas.roles import es_odontologa

    return usuario.is_authenticated and es_odontologa(usuario)


@transaction.atomic
def guardar(form, usuario):
    """Guarda el paciente del formulario y deja constancia en la bitácora (sin valores personales, LOPDP)."""
    nuevo = form.instance.pk is None
    if nuevo:
        form.instance.consentimiento_fecha = timezone.now()
    elif not form.has_changed():
        return form.instance
    paciente = form.save()
    if nuevo:
        registrar(usuario, MODULO, RegistroBitacora.CREAR, paciente, "Paciente registrado con consentimiento de datos")
    else:
        campos = [str(form.fields[c].label) for c in form.changed_data if c in form.fields and c != "consentimiento"]
        if campos:
            registrar(usuario, MODULO, RegistroBitacora.MODIFICAR, paciente, "Campos modificados: " + ", ".join(campos))
    return paciente