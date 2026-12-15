from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.pacientes.models import Paciente
from apps.pacientes.services import puede_gestionar

from . import services


def _acceso(request):
    if not services.es_paciente(request.user):
        raise PermissionDenied("El portal es solo para pacientes.")
    return request.user.acceso_paciente


def _pendiente(acceso):
    """A dónde debe ir primero el paciente: cambiar la clave temporal y luego aceptar los términos."""
    if acceso.debe_cambiar_clave:
        return "portal:clave"
    if not services.terminos_al_dia(acceso):
        return "portal:terminos"
    return None


@login_required
def inicio(request):
    acceso = _acceso(request)
    pendiente = _pendiente(acceso)
    if pendiente:
        return redirect(pendiente)
    return render(request, "portal/inicio.html", {"acceso": acceso, "citas": services.proximas_citas(acceso.paciente)})


@login_required
def clave(request):
    acceso = _acceso(request)
    form = SetPasswordForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        update_session_auth_hash(request, request.user)
        services.clave_cambiada(acceso)
        messages.success(request, "Listo: tu contraseña quedó cambiada.")
        return redirect("portal:inicio")
    return render(request, "portal/clave.html", {"acceso": acceso, "form": form})


@login_required
def terminos(request):
    acceso = _acceso(request)
    if acceso.debe_cambiar_clave:
        return redirect("portal:clave")
    error = None
    if request.method == "POST" and not services.terminos_al_dia(acceso):
        if request.POST.get("acepto"):
            services.aceptar_terminos(acceso)
            return redirect("portal:inicio")
        error = "Marca la casilla para aceptar los términos; sin aceptarlos no puedes usar el portal."
    return render(request, "portal/terminos.html", {"acceso": acceso, "al_dia": services.terminos_al_dia(acceso),
                                                    "version": services.TERMINOS_VERSION, "error": error})


def _paciente_de_la_ficha(request, pk):
    if not puede_gestionar(request.user):
        raise PermissionDenied
    return get_object_or_404(Paciente, pk=pk)


@login_required
@require_POST
def enviar(request, pk):
    paciente = _paciente_de_la_ficha(request, pk)
    try:
        services.enviar_acceso(paciente, request.user)
        messages.success(request, f"Se envió el acceso al portal a {paciente.correo}. La contraseña temporal vence en 24 horas.")
    except services.AccesoNoValido as e:
        messages.error(request, str(e))
    return redirect("pacientes:editar", pk)


@login_required
@require_POST
def quitar(request, pk):
    paciente = _paciente_de_la_ficha(request, pk)
    if hasattr(paciente, "acceso"):
        services.quitar_acceso(paciente, request.user)
        messages.success(request, f"{paciente} ya no puede entrar al portal.")
    return redirect("pacientes:editar", pk)
