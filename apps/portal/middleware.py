from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect

from . import services


class PortalMiddleware:
    """Un paciente con la contraseña temporal vencida o con el acceso quitado sale de la sesión."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if services.es_paciente(request.user):
            acceso = request.user.acceso_paciente
            if not acceso.activo or services.clave_vencida(acceso):
                logout(request)
                messages.error(request, "Tu contraseña temporal venció (dura 24 horas). Pide al consultorio que te envíe otra."
                               if acceso.activo else "Tu acceso al portal está desactivado. Consulta con el consultorio.")
                return redirect("login")
        return self.get_response(request)
