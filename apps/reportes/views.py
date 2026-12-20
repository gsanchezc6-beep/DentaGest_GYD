import csv
import datetime

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.cuentas.roles import es_odontologa
from apps.cuentas.views import contexto_app
from apps.servicios.models import Servicio

from . import services


def _verificar(request):
    if not es_odontologa(request.user):  # RF-01: los ingresos solo los ve la odontóloga
        raise PermissionDenied


def _celda(valor):
    """Un texto que empieza con = + - @ se abriría como fórmula en Excel: se antepone un apóstrofo."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@") else texto


def _csv(nombre, cabecera, filas):
    """CSV con BOM y punto y coma: Excel en español lo abre con tildes y columnas bien."""
    r = HttpResponse(content_type="text/csv; charset=utf-8")
    r["Content-Disposition"] = f'attachment; filename="{nombre}.csv"'
    r.write("﻿")
    w = csv.writer(r, delimiter=";")
    w.writerow(cabecera)
    w.writerows([_celda(v) for v in fila] for fila in filas)
    return r


def _fecha(texto, defecto):
    try:
        return datetime.date.fromisoformat(texto or "")
    except ValueError:
        return defecto


@login_required
def caja(request):
    _verificar(request)
    fecha = _fecha(request.GET.get("fecha"), timezone.localdate())
    datos = services.cierre_de_caja(fecha)
    if request.GET.get("formato") == "csv":
        return _csv(f"cierre-de-caja-{fecha:%Y-%m-%d}", ["Hora", "Paciente", "Servicios", "Subtotal", "Descuento", "Total"], [
            [timezone.localtime(c.fecha).strftime("%H:%M"), c.paciente.nombres,
             ", ".join(f"{linea.servicio.nombre} x{linea.cantidad}" for linea in c.lineas.all()), c.subtotal, c.descuento, c.total]
            for c in datos["cobros"]])
    return render(request, "reportes/caja.html", {
        **contexto_app(request), "fecha": fecha, "caja": datos, "periodo": f"{fecha:%d/%m/%Y}",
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
    inasistencias = services.inasistencias_por_mes(anio)
    if request.GET.get("formato") == "csv":
        return _csv(f"resumen-{anio}", ["Mes", "Cobros", "Ingresos", "Atendidas", "Inasistencias", "% no asistió"], [
            [i["nombre"], i["cobros"], i["total"], n["atendidas"], n["inasistencias"], "" if n["porcentaje"] is None else n["porcentaje"]]
            for i, n in zip(ingresos, inasistencias)])
    maximo = max((m["total"] for m in ingresos), default=0) or 1
    for m in ingresos:
        m["alto"] = round(m["total"] * 100 / maximo)  # alto de la barra en %
    servicios = services.servicios_mas_solicitados(anio)
    tope = servicios[0]["citas"] if servicios else 1
    for s in servicios:
        s["ancho"] = round(s["citas"] * 100 / tope)
    total = sum(m["total"] for m in ingresos)
    cobros = sum(m["cobros"] for m in ingresos)
    anterior = sum(m["total"] for m in services.ingresos_por_mes(anio - 1))
    atendidas = sum(m["atendidas"] for m in inasistencias)
    faltas = sum(m["inasistencias"] for m in inasistencias)
    return render(request, "reportes/anual.html", {
        **contexto_app(request), "anio": anio, "periodo": str(anio), "ingresos": ingresos, "total_anio": total,
        "inasistencias": inasistencias, "total_inasistencias": faltas, "servicios": servicios,
        "ticket": (total / cobros).quantize(services.CERO) if cobros else None,
        "variacion": round((total - anterior) * 100 / anterior) if anterior else None,
        "atendidas": atendidas, "pct_faltas": round(faltas * 100 / (faltas + atendidas)) if faltas + atendidas else None,
    })


@login_required
def pacientes(request):
    _verificar(request)
    hoy = timezone.localdate()
    hasta = _fecha(request.GET.get("hasta"), hoy)
    desde = _fecha(request.GET.get("desde"), hasta.replace(day=1) - datetime.timedelta(days=334))  # ~ últimos 12 meses
    error = None
    if desde > hasta:
        error = "La fecha «desde» es posterior a «hasta»: se muestra el año hasta «hasta». Corrige las fechas para otro período."
        desde = hasta - datetime.timedelta(days=365)
    texto_servicio = request.GET.get("servicio", "")
    servicio = Servicio.objects.filter(pk=texto_servicio).first() if texto_servicio.isdigit() else None
    try:
        minimo = max(1, int(request.GET.get("minimo", "1")))
    except ValueError:
        minimo = 1
    datos = services.pacientes_frecuentes(desde, hasta, servicio, minimo)
    if request.GET.get("formato") == "csv":
        return _csv(f"pacientes-{desde:%Y-%m-%d}-a-{hasta:%Y-%m-%d}",
                    ["Paciente", "Teléfono", "Visitas", "Inasistencias", "Última visita", "Tipo", "Nuevo", "Pagado"], [
                        [f["paciente"].nombres, f["paciente"].contacto, f["visitas"], f["inasistencias"],
                         timezone.localtime(f["ultima"]).strftime("%d/%m/%Y"), f["segmento"], "Sí" if f["nuevo"] else "No", f["pagado"]]
                        for f in datos["filas"]])
    tope = datos["filas"][0]["visitas"] if datos["filas"] else 1
    for f in datos["filas"]:
        f["ancho"] = round(f["visitas"] * 100 / tope)
    return render(request, "reportes/pacientes.html", {
        **contexto_app(request), "r": datos, "desde": desde, "hasta": hasta, "servicio": servicio, "minimo": minimo,
        "servicios": Servicio.objects.order_by("nombre"), "error": error,
        "periodo": f"{desde:%d/%m/%Y} al {hasta:%d/%m/%Y}" + (f" · {servicio.nombre}" if servicio else ""),
    })
