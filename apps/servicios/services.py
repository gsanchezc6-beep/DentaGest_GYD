"""Reglas de servicios (RF-03) y su registro en la bitácora (RF-10)."""
from decimal import Decimal

from django.db import transaction

from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar

MODULO = "Servicios"


def puede_gestionar(usuario):
    """RF-01: configuración para la odontóloga y el administrador."""
    from apps.cuentas.roles import rol_de

    return usuario.is_authenticated and rol_de(usuario) is not None


def _valor(form, campo, valor):
    if isinstance(valor, Decimal):
        return f"{valor:.2f}"
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if campo == "tipo_precio":
        return dict(form.fields[campo].choices).get(valor, valor)
    return "—" if valor in (None, "") else str(valor)


@transaction.atomic
def guardar(form, usuario):
    nuevo = form.instance.pk is None
    # el formulario ya copió los datos nuevos a form.instance: los valores anteriores se leen de la base
    guardado = None if nuevo else type(form.instance).objects.get(pk=form.instance.pk)
    antes = {c: getattr(guardado, c) for c in form.fields} if guardado else {}
    servicio = form.save()
    if nuevo:
        registrar(usuario, MODULO, RegistroBitacora.CREAR, servicio, "Servicio creado")
        return servicio
    cambios = [f"{form.fields[c].label}: {_valor(form, c, antes[c])} → {_valor(form, c, getattr(servicio, c))}"
               for c in form.fields if antes[c] != getattr(servicio, c)]
    if cambios:
        registrar(usuario, MODULO, RegistroBitacora.MODIFICAR, servicio, "; ".join(cambios))
    return servicio


@transaction.atomic
def cambiar_estado(servicio, usuario):
    servicio.activo = not servicio.activo
    servicio.save(update_fields=["activo"])
    registrar(usuario, MODULO, RegistroBitacora.MODIFICAR, servicio, "Reactivado" if servicio.activo else "Desactivado")
    return servicio