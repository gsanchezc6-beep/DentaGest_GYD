from django.db import models

from . import services
from .telefonos import e164, legible, pais_de


class Paciente(models.Model):
    """RF-02. No hay eliminación: el registro clínico se conserva (LOPDP)."""

    nombres = models.CharField("nombres y apellidos", max_length=150)
    telefono = models.CharField("teléfono", max_length=16, blank=True, validators=[e164])  # un menor no lleva el suyo
    fecha_nacimiento = models.DateField("fecha de nacimiento")
    correo = models.EmailField("correo", blank=True)
    representante_nombres = models.CharField("nombres del representante", max_length=150, blank=True)
    representante_parentesco = models.CharField("parentesco", max_length=50, blank=True)
    representante_telefono = models.CharField("teléfono del representante", max_length=16, blank=True, validators=[e164])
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
    def telefono_legible(self):
        return legible(self.telefono)

    @property
    def representante_telefono_legible(self):
        return legible(self.representante_telefono)

    @property
    def contacto(self):
        """Teléfono para llamar: el propio o, si es menor, el del representante."""
        return legible(self.telefono or self.representante_telefono)

    @property
    def bandera(self):
        return pais_de(self.telefono or self.representante_telefono)

    @property
    def edad(self):
        return services.edad(self.fecha_nacimiento)

    @property
    def es_menor(self):
        return services.es_menor(self.fecha_nacimiento)