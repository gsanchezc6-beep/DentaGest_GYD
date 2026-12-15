from django.conf import settings
from django.db import models


class AccesoPaciente(models.Model):
    """RF-12. Cuenta del paciente adulto en el portal: solo ve sus próximas citas y los términos que aceptó."""

    paciente = models.OneToOneField("pacientes.Paciente", on_delete=models.PROTECT, related_name="acceso")
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="acceso_paciente")
    activo = models.BooleanField(default=True)
    debe_cambiar_clave = models.BooleanField(default=True)
    clave_temporal_vence = models.DateTimeField(null=True, blank=True)
    terminos_version = models.CharField(max_length=10, blank=True)
    terminos_aceptados = models.DateTimeField(null=True, blank=True)
    enviado = models.DateTimeField("último envío")

    class Meta:
        verbose_name = "acceso al portal"
        verbose_name_plural = "accesos al portal"

    def __str__(self):
        return f"Acceso de {self.paciente}"
