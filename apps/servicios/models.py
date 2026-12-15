from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.functions import Lower


class Servicio(models.Model):
    """RF-03. No se borra: se desactiva, para no romper citas y cobros que lo usan."""

    FIJO, DESDE, VALORACION = "fijo", "desde", "valoracion"
    TIPOS_PRECIO = [(FIJO, "Fijo"), (DESDE, "Desde (mínimo editable al cobrar)"), (VALORACION, "Por valoración")]

    nombre = models.CharField("nombre", max_length=120)
    tipo_precio = models.CharField("tipo de precio", max_length=10, choices=TIPOS_PRECIO, default=FIJO)
    precio = models.DecimalField("precio (USD)", max_digits=8, decimal_places=2, null=True, blank=True,
                                 help_text="En «desde» es el mínimo. Vacío si es por valoración.")
    duracion_minutos = models.PositiveSmallIntegerField(
        "duración referencial (min)", default=30, validators=[MinValueValidator(5), MaxValueValidator(480)],
        help_text="Se propone al agendar y puede cambiarse en cada cita.")
    elegible_descuento = models.BooleanField("elegible para el descuento del 5 %", default=False)
    activo = models.BooleanField("activo", default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "servicio"
        verbose_name_plural = "servicios"
        constraints = [
            models.UniqueConstraint(Lower("nombre"), name="servicio_nombre_unico"),
            models.CheckConstraint(
                condition=(models.Q(tipo_precio="valoracion", precio__isnull=True)
                           | (~models.Q(tipo_precio="valoracion") & models.Q(precio__gt=0))),
                name="servicio_precio_segun_tipo"),
            models.CheckConstraint(condition=~models.Q(tipo_precio="desde", elegible_descuento=True),
                                   name="servicio_desde_no_elegible"),
        ]

    def __str__(self):
        return self.nombre