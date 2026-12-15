import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Cita
from apps.cuentas.views import contexto_app

from . import services
from .forms import LineasFormSet, SesionesForm
from .models import Cobro


def _verificar(request):
    if not services.puede_cobrar(request.user):
        raise PermissionDenied


def _dia(fecha):
    inicio = timezone.make_aware(datetime.datetime.combine(fecha, datetime.time.min))
    return Cobro.objects.filter(fecha__gte=inicio, fecha__lt=inicio + datetime.timedelta(days=1))


def total_del_dia(fecha):
    return _dia(fecha).aggregate(t=Sum("total"))["t"] or 0


@login_required
def lista(request):
    _verificar(request)
    try:
        fecha = datetime.date.fromisoformat(request.GET.get("fecha", ""))
    except ValueError:
        fecha = timezone.localdate()
    cobros = _dia(fecha).select_related("paciente").prefetch_related("lineas__servicio", "citas").order_by("fecha")
    return render(request, "cobros/lista.html", {
        **contexto_app(request), "fecha": fecha, "cobros": cobros, "total": sum((c.total for c in cobros), 0),
        "anterior": fecha - datetime.timedelta(days=1), "siguiente": fecha + datetime.timedelta(days=1),
        "es_hoy": fecha == timezone.localdate(),
    })


@login_required
def nuevo(request, pk):
    _verificar(request)
    cita = get_object_or_404(Cita.objects.select_related("paciente", "servicio"), pk=pk)
    volver = f"{reverse('agenda:dia')}?fecha={timezone.localtime(cita.inicio).date().isoformat()}"
    if not services.cobrable(cita):
        messages.error(request, "Esta cita ya está pagada o no está programada; solo se cobran citas programadas sin pagar.")
        return redirect(volver)
    s = cita.servicio
    inicial = [{"servicio": s.pk, "cantidad": 1, "precio": s.precio}] if s.activo else []
    lineas = LineasFormSet(request.POST or None, initial=inicial, prefix="lineas")
    sesiones = SesionesForm(request.POST or None, posibles=services.sesiones_posibles(cita))
    if request.method == "POST" and lineas.is_valid() and sesiones.is_valid():
        try:
            cobro = services.cobrar(cita, lineas.lineas(), request.user, sesiones.cleaned_data["sesiones"])
        except services.CobroNoValido as e:
            messages.error(request, str(e))
        else:
            messages.success(request, f"Cobro registrado: {services.dinero(cobro.total)} en efectivo de {cita.paciente}.")
            return redirect(volver)
    return render(request, "cobros/formulario.html", {
        **contexto_app(request), "cita": cita, "lineas": lineas, "sesiones": sesiones, "volver": volver,
        "minimo": services.MINIMO_PARA_DESCUENTO,
    })