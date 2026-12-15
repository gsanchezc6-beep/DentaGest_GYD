from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import models

MENSAJE = "La bitácora es de solo inserción: no se puede modificar ni eliminar (RF-10)."


class BitacoraQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise PermissionDenied(MENSAJE)

    def delete(self):
        raise PermissionDenied(MENSAJE)


class RegistroBitacora(models.Model):
    """RF-10: quién hizo qué, cuándo y en qué módulo. Solo inserción, protegido también por un trigger en la base."""

    CREAR, MODIFICAR, ELIMINAR, ACCESO_TEMPORAL = "crear", "modificar", "eliminar", "acceso_temporal"
    ACCIONES = [(CREAR, "Creación"), (MODIFICAR, "Modificación"), (ELIMINAR, "Eliminación"), (ACCESO_TEMPORAL, "Acceso temporal")]

    fecha = models.DateTimeField("fecha y hora", auto_now_add=True, db_index=True)
    # Sin restricción en la base ni SET_NULL: borrar un usuario no debe tocar la bitácora (sería un UPDATE prohibido).
    # El nombre queda en usuario_nombre; usuario_id puede apuntar a un usuario ya eliminado.
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.DO_NOTHING, db_constraint=False,
        null=True, blank=True, related_name="+",
    )
    usuario_nombre = models.CharField("usuario", max_length=150)  # se conserva aunque se borre el usuario
    modulo = models.CharField("módulo", max_length=40, db_index=True)
    accion = models.CharField("acción", max_length=20, choices=ACCIONES)
    objeto = models.CharField(max_length=200)
    detalle = models.TextField(blank=True)

    objects = BitacoraQuerySet.as_manager()

    class Meta:
        verbose_name = "registro de bitácora"
        verbose_name_plural = "bitácora"
        ordering = ["-fecha", "-id"]
        default_permissions = ()
        permissions = [("ver_bitacora", "Puede ver la bitácora")]

    def __str__(self):
        return f"{self.fecha:%Y-%m-%d %H:%M} {self.usuario_nombre} {self.accion} {self.modulo}: {self.objeto}"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise PermissionDenied(MENSAJE)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied(MENSAJE)
