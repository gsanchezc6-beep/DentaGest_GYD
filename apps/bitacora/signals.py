"""RF-10: cada cambio de roles o permisos queda en la bitácora, se haga desde el admin, la shell o el código."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from .middleware import usuario_actual
from .models import RegistroBitacora
from .services import registrar

MODULO = "Roles y permisos"


def _nombres(modelo, pk_set):
    if modelo is Group:
        return sorted(Group.objects.filter(pk__in=pk_set).values_list("name", flat=True))
    return sorted(f"{p.content_type.app_label}.{p.codename}" for p in modelo.objects.filter(pk__in=pk_set).select_related("content_type"))


def _registrar_cambio(instancia, action, model, pk_set, que):
    if action not in ("post_add", "post_remove", "pre_clear") or (action != "pre_clear" and not pk_set):
        return
    if action == "pre_clear":
        detalle = f"Se quitaron todos los {que.lower()}s"
    else:
        verbo = "asignado" if action == "post_add" else "retirado"
        detalle = f"{que} {verbo}: {', '.join(_nombres(model, pk_set))}"
    objeto = instancia.name if isinstance(instancia, Group) else instancia.get_username()
    registrar(usuario_actual(), MODULO, RegistroBitacora.MODIFICAR, objeto, detalle)


@receiver(m2m_changed, sender=get_user_model().groups.through)
def roles_de_usuario(sender, instance, action, model, pk_set, reverse, **kwargs):
    if not reverse:  # usuario.groups.add(...); el caso grupo.user_set.add(...) es raro y se omite
        _registrar_cambio(instance, action, model, pk_set, "Rol")


@receiver(m2m_changed, sender=get_user_model().user_permissions.through)
def permisos_de_usuario(sender, instance, action, model, pk_set, reverse, **kwargs):
    if not reverse:
        _registrar_cambio(instance, action, model, pk_set, "Permiso")


@receiver(m2m_changed, sender=Group.permissions.through)
def permisos_de_rol(sender, instance, action, model, pk_set, reverse, **kwargs):
    if not reverse:
        _registrar_cambio(instance, action, model, pk_set, "Permiso")
