from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import condition

from apps.cuentas.views import contexto_app

from . import services
from .forms import ConfiguracionForm
from .models import Configuracion


@login_required
def editar(request):
    if not services.puede_configurar(request.user):
        raise PermissionDenied("La configuración de la marca es solo para la administración.")
    config = Configuracion.obtener()
    guardada = config.paleta  # el formulario inválido también cambia config.paleta en memoria
    form = ConfiguracionForm(request.POST or None, request.FILES or None, instance=config)
    if request.method == "POST" and form.is_valid():
        services.guardar(form, request.user)
        messages.success(request, "Configuración guardada.")
        return redirect("configuracion:editar")
    return render(request, "configuracion/editar.html", {**contexto_app(request), "form": form, "config": config, "guardada": guardada})


@condition(last_modified_func=lambda request: Configuracion.obtener().actualizado)
def logo(request):
    """Público: el logo también se ve en el inicio de sesión."""
    config = Configuracion.obtener()
    if not config.logo:
        raise Http404
    respuesta = HttpResponse(bytes(config.logo), content_type=config.logo_tipo)
    respuesta["X-Content-Type-Options"] = "nosniff"
    respuesta["Content-Security-Policy"] = "default-src 'none'"
    return respuesta