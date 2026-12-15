import datetime

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.utils import timezone

from apps.cuentas.roles import es_odontologa
from apps.cuentas.views import contexto_app

from . import services


def _verificar(request):
    if not es_odontologa(request.user):  # RF-01: los ingresos solo los ve la odontóloga
        raise PermissionDenied


@login_required
def caja(request):
    _verificar(request)
    try:
        fecha = datetime.date.fromisoformat(request.GET.get("fecha", ""))
    except ValueError:
        fecha = timezone.localdate()
    return render(request, "reportes/caja.html", {
        **contexto_app(request), "fecha": fecha, "caja": services.cierre_de_caja(fecha),
        "anterior": fecha - datetime.timedelta(days=1), "siguiente": fecha + datetime.timedelta(days=1),
    })


@login_required
def anual(request):
    _verificar(request)
    try:
        anio = int(request.GET.get("anio", ""))
        if not 2000 <= anio <= 2100:
            raise ValueError
    except ValueError:
        anio = timezone.localdate().year
    ingresos = services.ingresos_por_mes(anio)
    maximo = max((m["total"] for m in ingresos), default=0) or 1
    for m in ingresos:
        m["alto"] = round(m["total"] * 100 / maximo)  # alto de la barra en %
    inasistencias = services.inasistencias_por_mes(anio)
    servicios = services.servicios_mas_solicitados(anio)
    tope = servicios[0]["citas"] if servicios else 1
    for s in servicios:
        s["ancho"] = round(s["citas"] * 100 / tope)
    return render(request, "reportes/anual.html", {
        **contexto_app(request), "anio": anio, "ingresos": ingresos, "total_anio": sum(m["total"] for m in ingresos),
        "inasistencias": inasistencias, "total_inasistencias": sum(m["inasistencias"] for m in inasistencias),
        "servicios": servicios,
    })