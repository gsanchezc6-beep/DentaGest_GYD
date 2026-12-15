"""RF-06 Cobros en efectivo, antes de la atención. El sistema no factura: esto es solo el registro del pago."""
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Cobro(models.Model):
    paciente = models.ForeignKey("pacientes.Paciente", on_delete=models.PROTECT, related_name="cobros")
    fecha = models.DateTimeField("fecha", auto_now_add=True, db_index=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal_elegible = models.DecimalField("subtotal elegible para descuento", max_digits=10, decimal_places=2)
    descuento = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["-fecha"]
        constraints = [
            models.CheckConstraint(condition=Q(total__gt=0), name="cobro_total_mayor_a_cero"),
            models.CheckConstraint(condition=Q(descuento__gte=0, total=F("subtotal") - F("descuento")), name="cobro_total_cuadra"),
        ]

    def __str__(self):
        return f"Cobro de {self.paciente} por ${self.total}"


class CobroLinea(models.Model):
    cobro = models.ForeignKey(Cobro, on_delete=models.CASCADE, related_name="lineas")
    servicio = models.ForeignKey("servicios.Servicio", on_delete=models.PROTECT, related_name="+")
    cantidad = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(max_digits=8, decimal_places=2)
    elegible = models.BooleanField("elegible para descuento")  # copia del servicio al cobrar: no cambia si luego se edita

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(cantidad__gte=1), name="linea_cantidad_minima"),
            models.CheckConstraint(condition=Q(precio_unitario__gt=0), name="linea_precio_mayor_a_cero"),
        ]

    @property
    def importe(self):
        return self.precio_unitario * self.cantidad