"""RF-08 Reportes. Solo consultas: no guardan nada. Los meses se cuentan en la hora de Guayaquil (TIME_ZONE)."""
import datetime
from decimal import Decimal

from django.db.models import Count, F, Q, Sum
from django.db.models.functions import ExtractMonth
from django.utils import timezone

from apps.agenda.models import Cita
from apps.cobros.models import Cobro, CobroLinea

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
CERO = Decimal("0.00")


def _rango_dia(fecha):
    inicio = timezone.make_aware(datetime.datetime.combine(fecha, datetime.time.min))
    return inicio, inicio + datetime.timedelta(days=1)


def _rango_anio(anio):
    return (timezone.make_aware(datetime.datetime(anio, 1, 1)), timezone.make_aware(datetime.datetime(anio + 1, 1, 1)))


def cierre_de_caja(fecha):
    desde, hasta = _rango_dia(fecha)
    cobros = (Cobro.objects.filter(fecha__gte=desde, fecha__lt=hasta).select_related("paciente")
              .prefetch_related("lineas__servicio").order_by("fecha"))
    sumas = cobros.aggregate(subtotal=Sum("subtotal"), descuentos=Sum("descuento"), total=Sum("total"))
    por_servicio = (CobroLinea.objects.filter(cobro__fecha__gte=desde, cobro__fecha__lt=hasta)
                    .values("servicio__nombre").annotate(cantidad_total=Sum("cantidad"), importe=Sum(F("precio_unitario") * F("cantidad")))
                    .order_by("-importe", "servicio__nombre"))
    por_servicio = [{"servicio": f["servicio__nombre"], "cantidad": f["cantidad_total"], "importe": f["importe"]} for f in por_servicio]
    return {"cobros": cobros, "cantidad": len(cobros), "por_servicio": por_servicio,
            **{k: (v or CERO) for k, v in sumas.items()}}


def ingresos_por_mes(anio):
    desde, hasta = _rango_anio(anio)
    datos = {f["mes"]: f for f in Cobro.objects.filter(fecha__gte=desde, fecha__lt=hasta)
             .annotate(mes=ExtractMonth("fecha")).values("mes").annotate(total=Sum("total"), cobros=Count("id"))}
    return [{"mes": m, "nombre": MESES[m - 1], "total": datos.get(m, {}).get("total", 0), "cobros": datos.get(m, {}).get("cobros", 0)}
            for m in range(1, 13)]


def inasistencias_por_mes(anio):
    """Porcentaje = inasistencias / (atendidas + inasistencias): las citas que debían ocurrir. Las canceladas no cuentan."""
    desde, hasta = _rango_anio(anio)
    datos = {f["mes"]: f for f in Cita.objects.filter(inicio__gte=desde, inicio__lt=hasta).annotate(mes=ExtractMonth("inicio"))
             .values("mes").annotate(inasistencias=Count("id", filter=Q(estado=Cita.INASISTENCIA)),
                                     atendidas=Count("id", filter=Q(estado=Cita.ATENDIDA)))}
    filas = []
    for m in range(1, 13):
        ina, ate = datos.get(m, {}).get("inasistencias", 0), datos.get(m, {}).get("atendidas", 0)
        filas.append({"mes": m, "nombre": MESES[m - 1], "inasistencias": ina, "atendidas": ate,
                      "porcentaje": round(ina * 100 / (ina + ate)) if ina + ate else None})
    return filas


def servicios_mas_solicitados(anio, limite=10):
    """Citas agendadas por servicio en el año, sin las canceladas."""
    desde, hasta = _rango_anio(anio)
    filas = (Cita.objects.filter(inicio__gte=desde, inicio__lt=hasta).exclude(estado=Cita.CANCELADA)
             .values("servicio__nombre").annotate(citas=Count("id")).order_by("-citas", "servicio__nombre")[:limite])
    return [{"servicio": f["servicio__nombre"], "citas": f["citas"]} for f in filas]