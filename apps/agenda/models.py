from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import RangeOperators
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Func, Q

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


class HorarioDia(models.Model):
    """RF-04: horario de atención configurable por día (jornada de mañana y, opcionalmente, de tarde)."""

    dia = models.PositiveSmallIntegerField("día", unique=True, choices=list(enumerate(DIAS)))
    abierto = models.BooleanField("abierto", default=True)
    manana_inicio = models.TimeField("abre", null=True, blank=True)
    manana_fin = models.TimeField("cierra para almorzar", null=True, blank=True)
    tarde_inicio = models.TimeField("vuelve a abrir", null=True, blank=True)
    tarde_fin = models.TimeField("cierra", null=True, blank=True)

    class Meta:
        ordering = ["dia"]
        verbose_name = "horario del día"
        verbose_name_plural = "horario de atención"

    def __str__(self):
        return DIAS[self.dia]

    def intervalos(self):
        if not self.abierto:
            return []
        pares = [(self.manana_inicio, self.manana_fin), (self.tarde_inicio, self.tarde_fin)]
        return [(i, f) for i, f in pares if i and f]


class RangoCita(Func):
    function = "TSTZRANGE"
    output_field = models.DateTimeField()  # solo se usa dentro de la restricción


class Cita(models.Model):
    PROGRAMADA, ATENDIDA, CANCELADA, INASISTENCIA = "programada", "atendida", "cancelada", "inasistencia"
    ESTADOS = [(PROGRAMADA, "Programada"), (ATENDIDA, "Atendida"), (CANCELADA, "Cancelada"), (INASISTENCIA, "Inasistencia")]
    OCUPAN_HORARIO = (PROGRAMADA, ATENDIDA)  # una cancelación o inasistencia libera el horario

    paciente = models.ForeignKey("pacientes.Paciente", on_delete=models.PROTECT, related_name="citas")
    servicio = models.ForeignKey("servicios.Servicio", on_delete=models.PROTECT, related_name="citas")
    inicio = models.DateTimeField("inicio", db_index=True)
    fin = models.DateTimeField("fin")
    duracion_minutos = models.PositiveSmallIntegerField("duración (min)", validators=[MinValueValidator(5), MaxValueValidator(480)])
    estado = models.CharField("estado", max_length=12, choices=ESTADOS, default=PROGRAMADA)
    sin_cita = models.BooleanField("atención sin cita", default=False)
    # RF-06: un cobro cubre una o varias citas (sesiones); con una sola FK, una cita no puede cobrarse dos veces.
    cobro = models.ForeignKey("cobros.Cobro", null=True, blank=True, on_delete=models.PROTECT, related_name="citas")
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["inicio"]
        verbose_name = "cita"
        verbose_name_plural = "citas"
        constraints = [
            models.CheckConstraint(condition=Q(fin__gt=models.F("inicio")), name="cita_fin_despues_de_inicio"),
            # RF-04: dos citas activas no pueden cruzarse ni aunque se guarden al mismo tiempo.
            ExclusionConstraint(
                name="cita_sin_superposicion",
                expressions=[(RangoCita("inicio", "fin", models.Value("[)")), RangeOperators.OVERLAPS)],
                condition=Q(estado__in=["programada", "atendida"]),
            ),
        ]

    def __str__(self):
        from django.utils import timezone

        return f"Cita de {self.paciente} el {timezone.localtime(self.inicio):%d/%m/%Y %H:%M}"

    @property
    def reprogramable(self):
        return self.estado in (self.PROGRAMADA, self.INASISTENCIA)