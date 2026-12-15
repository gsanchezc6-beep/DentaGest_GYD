import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar
from apps.cuentas.views import contexto_app

from . import services
from .forms import CitaForm, HorarioDiaForm, SinCitaForm
from .models import DIAS, Cita, HorarioDia


def _solo_odontologa(request):
    if not services.puede_gestionar(request.user):
        raise PermissionDenied


def _fecha(request):
    try:
        return datetime.date.fromisoformat(request.GET.get("fecha", ""))
    except ValueError:
        return timezone.localdate()  # sin fecha o mal escrita: hoy


def _citas_del_dia(fecha):
    inicio = timezone.make_aware(datetime.datetime.combine(fecha, datetime.time.min))
    return Cita.objects.filter(inicio__gte=inicio, inicio__lt=inicio + datetime.timedelta(days=1)).select_related("paciente", "servicio", "cobro")


def _url_dia(fecha):
    return f"{reverse('agenda:dia')}?fecha={fecha.isoformat()}"


@login_required
def dia(request):
    _solo_odontologa(request)
    fecha = _fecha(request)
    horario = HorarioDia.objects.filter(dia=fecha.weekday()).first()
    return render(request, "agenda/dia.html", {
        **contexto_app(request), "fecha": fecha, "nombre_dia": DIAS[fecha.weekday()], "citas": _citas_del_dia(fecha),
        "anterior": fecha - datetime.timedelta(days=1), "siguiente": fecha + datetime.timedelta(days=1),
        "es_hoy": fecha == timezone.localdate(), "horario": horario.intervalos() if horario else [],
        "form_sin_cita": SinCitaForm(), "transiciones": services.TRANSICIONES,
    })


@login_required
def semana(request):
    _solo_odontologa(request)
    fecha = _fecha(request)
    lunes = fecha - datetime.timedelta(days=fecha.weekday())
    abiertos = set(HorarioDia.objects.filter(abierto=True).values_list("dia", flat=True))
    dias = [{"fecha": lunes + datetime.timedelta(days=i), "nombre": DIAS[i], "citas": _citas_del_dia(lunes + datetime.timedelta(days=i))}
            for i in range(7) if i < 6 or i in abiertos]  # el domingo solo si se configuró abierto
    return render(request, "agenda/semana.html", {
        **contexto_app(request), "dias": dias, "lunes": lunes, "hoy": timezone.localdate(),
        "anterior": lunes - datetime.timedelta(days=7), "siguiente": lunes + datetime.timedelta(days=7),
    })


MINUTOS_PROPUESTOS = 30


def _propuesto(fecha_texto=None):
    """Primer horario libre: desde ahora (redondeado al siguiente cuarto de hora) o desde el inicio del día elegido."""
    fecha = parse_date(fecha_texto) if fecha_texto else None
    if fecha:
        desde = timezone.make_aware(datetime.datetime.combine(fecha, datetime.time.min))
    else:
        ahora = services.ahora()
        desde = ahora.replace(second=0, microsecond=0) + datetime.timedelta(minutes=-ahora.minute % 15)
    return services.proximo_libre(desde, MINUTOS_PROPUESTOS)


@login_required
def formulario(request, pk=None):
    _solo_odontologa(request)
    cita = get_object_or_404(Cita.objects.select_related("paciente", "servicio", "cobro"), pk=pk) if pk else None
    if cita and not cita.reprogramable:
        messages.error(request, services.MENSAJE_NO_REPROGRAMABLE.format(estado=cita.get_estado_display().lower()))
        return redirect(_url_dia(timezone.localtime(cita.inicio).date()))
    if cita:
        local = timezone.localtime(cita.inicio)
        inicial = {"paciente": cita.paciente_id, "servicio": cita.servicio_id, "fecha": local.date(), "hora": local.time(),
                   "duracion_minutos": cita.duracion_minutos}
    propuesto = None
    if not cita:
        inicial = {k: request.GET[k] for k in ("paciente", "fecha", "hora") if request.GET.get(k)}
        if "hora" not in inicial and request.method == "GET":
            propuesto = _propuesto(inicial.get("fecha"))
            if propuesto:
                local = timezone.localtime(propuesto)
                inicial.update(fecha=local.date(), hora=local.time())
    form = CitaForm(request.POST or None, initial=inicial)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            if cita:
                guardada = services.reprogramar(cita, d["paciente"], d["servicio"], d["inicio"], d["duracion_minutos"], request.user)
            else:
                guardada = services.crear(d["paciente"], d["servicio"], d["inicio"], d["duracion_minutos"], request.user)
        except services.CitaNoValida as e:
            form.add_error(None, str(e))
        else:
            messages.success(request, f"{'Cita reprogramada' if cita else 'Cita agendada'}: {guardada.paciente}, {timezone.localtime(guardada.inicio):%d/%m %H:%M}.")
            return redirect(_url_dia(d["fecha"]))
    return render(request, "agenda/formulario.html", {**contexto_app(request), "form": form, "cita": cita, "propuesto": propuesto})


@login_required
@require_POST
def estado(request, pk):
    _solo_odontologa(request)
    cita = get_object_or_404(Cita, pk=pk)
    try:
        services.cambiar_estado(cita, request.POST.get("estado", ""), request.user)
        messages.success(request, f"Cita de {cita.paciente} marcada como {cita.get_estado_display().lower()}.")
    except services.CitaNoValida as e:
        messages.error(request, str(e))
    return redirect(_url_dia(timezone.localtime(cita.inicio).date()))


@login_required
@require_POST
def sin_cita(request):
    _solo_odontologa(request)
    form = SinCitaForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Elige el paciente y el servicio.")
    else:
        try:
            c = services.atender_sin_cita(form.cleaned_data["paciente"], form.cleaned_data["servicio"], request.user)
            messages.success(request, f"Atención sin cita registrada: {c.paciente}, {timezone.localtime(c.inicio):%H:%M}.")
        except services.CitaNoValida as e:
            messages.error(request, f"No se pudo registrar la atención sin cita. {e}")
    return redirect("agenda:dia")


@login_required
def horario(request):
    """Un formulario por día con prefijo = número de día (0 = lunes)."""
    if not services.puede_configurar_horario(request.user):
        raise PermissionDenied
    forms = [HorarioDiaForm(request.POST or None, instance=h, prefix=str(h.dia)) for h in HorarioDia.objects.all()]
    if request.method == "POST" and all(f.is_valid() for f in forms):
        with transaction.atomic():
            for f in forms:
                if f.has_changed():
                    f.save()
                    registrar(request.user, "Horarios", RegistroBitacora.MODIFICAR, f.instance,
                              "Horario de atención: " + ", ".join(str(f.fields[c].label) for c in f.changed_data))
        messages.success(request, "Horario de atención guardado.")
        return redirect("agenda:horario")
    return render(request, "agenda/horario.html", {**contexto_app(request), "forms": forms})