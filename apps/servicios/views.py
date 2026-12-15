from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.cuentas.paginacion import paginar
from apps.cuentas.views import contexto_app

from . import services
from .forms import ServicioForm
from .models import Servicio


def _verificar(request):
    if not services.puede_gestionar(request.user):
        raise PermissionDenied


@login_required
def lista(request):
    _verificar(request)
    inactivos = request.GET.get("estado") == "inactivos"
    servicios = Servicio.objects.filter(activo=not inactivos)
    return render(request, "servicios/lista.html", {
        **contexto_app(request), "p": paginar(request, servicios, 25, ("servicio", "servicios")), "inactivos": inactivos,
        "total_inactivos": Servicio.objects.filter(activo=False).count(),
    })


@login_required
def formulario(request, pk=None):
    _verificar(request)
    servicio = get_object_or_404(Servicio, pk=pk) if pk else None
    form = ServicioForm(request.POST or None, instance=servicio)
    if request.method == "POST" and form.is_valid():
        guardado = services.guardar(form, request.user)
        messages.success(request, f"Servicio «{guardado}» {'actualizado' if servicio else 'creado'}.")
        return redirect("servicios:lista")
    return render(request, "servicios/formulario.html", {**contexto_app(request), "form": form, "servicio": servicio,
                                                         "todos": Servicio.objects.all() if servicio else []})


@login_required
@require_POST
def estado(request, pk):
    _verificar(request)
    servicio = services.cambiar_estado(get_object_or_404(Servicio, pk=pk), request.user)
    messages.success(request, f"Servicio «{servicio}» {'reactivado' if servicio.activo else 'desactivado'}.")
    # vuelve a la lista donde estaba el servicio antes del cambio
    return redirect(reverse("servicios:lista") + ("?estado=inactivos" if servicio.activo else ""))