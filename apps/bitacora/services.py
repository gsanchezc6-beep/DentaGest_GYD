"""Única puerta para escribir en la bitácora (RF-10). Los demás módulos llaman a registrar()."""
from .models import RegistroBitacora

ACCIONES_VALIDAS = {clave for clave, _ in RegistroBitacora.ACCIONES}


def registrar(usuario, modulo, accion, objeto, detalle=""):
    if accion not in ACCIONES_VALIDAS:
        raise ValueError(f"Acción de bitácora no válida: {accion}")
    autenticado = usuario is not None and usuario.is_authenticated
    return RegistroBitacora.objects.create(
        usuario=usuario if autenticado else None,
        usuario_nombre=usuario.get_username() if autenticado else "sistema",
        modulo=modulo,
        accion=accion,
        objeto=str(objeto)[:200],
        detalle=detalle,
    )


def puede_ver(usuario):
    from apps.cuentas.roles import es_odontologa

    return usuario.is_authenticated and (es_odontologa(usuario) or usuario.has_perm("bitacora.ver_bitacora"))
