from django.core.validators import RegexValidator
from django.db import models

from . import services

telefono_ec = RegexValidator(r"^09\d{8}$", "Escribe un celular de 10 dígitos que empiece con 09, por ejemplo 0991234567.")


class Paciente(models.Model):
    """RF-02. No hay eliminación: el registro clínico se conserva (LOPDP)."""

    nombres = models.CharField("nombres y apellidos", max_length=150)
    telefono = models.CharField("teléfono", max_length=10, validators=[telefono_ec])
    fecha_nacimiento = models.DateField("fecha de nacimiento")
    correo = models.EmailField("correo", blank=True)
    representante_nombres = models.CharField("nombres del representante", max_length=150, blank=True)
    representante_parentesco = models.CharField("parentesco", max_length=50, blank=True)
    representante_telefono = models.CharField("teléfono del representante", max_length=10, blank=True, validators=[telefono_ec])
    consentimiento_fecha = models.DateTimeField("consentimiento registrado el")  # RNF-03
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombres"]
        verbose_name = "paciente"
        verbose_name_plural = "pacientes"
        indexes = [models.Index(fields=["telefono"])]

    def __str__(self):
        return self.nombres

    @property
    def edad(self):
        return services.edad(self.fecha_nacimiento)

    @property
    def es_menor(self):
        return services.es_menor(self.fecha_nacimiento)