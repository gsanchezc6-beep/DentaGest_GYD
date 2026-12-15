from django.db import transaction

from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar

from .models import PALETAS

MODULO = "Configuración"


def puede_configurar(usuario):
    """Solo la administración: rol Administrador (aunque también sea odontóloga) o superusuario."""
    return usuario.is_authenticated and usuario.has_perm("configuracion.cambiar_configuracion")


@transaction.atomic
def guardar(form, usuario):
    antes = form.instance.__class__.objects.select_for_update().get(pk=form.instance.pk)
    config = form.save(commit=False)
    cambios = []
    if antes.nombre != config.nombre:
        cambios.append(f"Nombre: {antes.nombre} → {config.nombre}")
    if antes.paleta != config.paleta:
        cambios.append(f"Paleta: {PALETAS[antes.paleta]['nombre']} → {PALETAS[config.paleta]['nombre']}")
    nuevo_logo = form.cleaned_data.get("logo")
    if nuevo_logo:
        config.logo, config.logo_tipo = nuevo_logo
        cambios.append("Logo cambiado")
    elif form.cleaned_data.get("quitar_logo") and antes.logo:
        config.logo, config.logo_tipo = None, ""
        cambios.append("Logo original restaurado")
    config.save()
    if cambios:
        registrar(usuario, MODULO, RegistroBitacora.MODIFICAR, "Marca de la aplicación", "; ".join(cambios))
    return config