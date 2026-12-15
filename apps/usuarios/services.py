"""Reglas de RF-01 para gestionar cuentas desde la aplicación y su registro en la bitácora (RF-10)."""
from django.contrib.auth.models import Group, Permission
from django.db import transaction

from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA, es_odontologa, rol_de

MODULO = "Usuarios"


def puede_gestionar(actor):
    return actor.is_authenticated and rol_de(actor) in (ODONTOLOGA, ADMINISTRADOR)


def roles_asignables(actor):
    """El rol Odontóloga da acceso clínico y de ingresos: solo lo concede la odontóloga."""
    return [ODONTOLOGA, ADMINISTRADOR] if es_odontologa(actor) else [ADMINISTRADOR]


def puede_conceder_permisos_clinicos(actor):
    return es_odontologa(actor)


def motivo_protegida(actor, objetivo):
    """Por qué el actor no puede modificar esa cuenta, o None si puede."""
    if hasattr(objetivo, "acceso_paciente"):
        return "Es la cuenta de un paciente en el portal: se gestiona desde la ficha del paciente."
    if objetivo.is_superuser and not actor.is_superuser:
        return "Esta cuenta es de superusuario: solo otro superusuario la modifica."
    if es_odontologa(objetivo) and not es_odontologa(actor):
        return "La cuenta de la odontóloga solo la modifica ella."
    return None


def puede_editar(actor, objetivo):
    return motivo_protegida(actor, objetivo) is None


def _permiso_bitacora():
    return Permission.objects.get(content_type__app_label="bitacora", codename="ver_bitacora")


@transaction.atomic
def guardar(form, actor):
    nuevo = form.instance.pk is None
    usuario = form.save(commit=False)
    clave = form.cleaned_data.get("password1")
    if clave:
        usuario.set_password(clave)
    usuario.save()
    cambios = [] if nuevo else form.resumen_de_cambios()
    if "rol" in form.cleaned_data:
        rol = form.cleaned_data["rol"]
        actual = rol_de(usuario)
        if rol != (actual or ""):
            usuario.groups.remove(*Group.objects.filter(name__in=[ODONTOLOGA, ADMINISTRADOR]))  # la señal deja el retiro en la bitácora
            if rol:
                usuario.groups.add(Group.objects.get(name=rol))
    if "ver_bitacora" in form.cleaned_data:
        permiso = _permiso_bitacora()
        tiene = usuario.user_permissions.filter(pk=permiso.pk).exists()
        if form.cleaned_data["ver_bitacora"] and not tiene:
            usuario.user_permissions.add(permiso)
        elif not form.cleaned_data["ver_bitacora"] and tiene:
            usuario.user_permissions.remove(permiso)
    if nuevo:
        registrar(actor, MODULO, RegistroBitacora.CREAR, usuario.get_username(), "Cuenta creada")
    elif cambios or clave:
        registrar(actor, MODULO, RegistroBitacora.MODIFICAR, usuario.get_username(),
                  "; ".join(cambios + (["Contraseña cambiada"] if clave else [])))
    return usuario