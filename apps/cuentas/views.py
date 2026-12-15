import datetime

from django.conf import settings
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone

from .roles import ADMINISTRADOR, ODONTOLOGA, menu_para, rol_de

VENTANA_SEGUNDOS = 3600


def contexto_app(request):
    """Lo que necesita app_base.html (menú y rol) en cualquier pantalla con barra lateral."""
    return {"rol": rol_de(request.user), "menu": menu_para(request.user), "ODONTOLOGA": ODONTOLOGA, "ADMINISTRADOR": ADMINISTRADOR}


@login_required
def inicio(request):
    """P-02. Las citas solo se consultan para la odontóloga (RF-01). El paciente va a su portal (RF-12)."""
    if hasattr(request.user, "acceso_paciente"):
        return HttpResponseRedirect(reverse("portal:inicio"))
    hoy = timezone.localdate()
    contexto = {**contexto_app(request), "hoy": hoy, "manana": hoy + datetime.timedelta(days=1), "citas_hoy": [], "citas_manana": []}
    if contexto["rol"] == ODONTOLOGA:
        from apps.agenda.models import Cita

        def del_dia(fecha):
            inicio = timezone.make_aware(datetime.datetime.combine(fecha, datetime.time.min))
            return list(Cita.objects.filter(inicio__gte=inicio, inicio__lt=inicio + datetime.timedelta(days=1))
                        .exclude(estado=Cita.CANCELADA).select_related("paciente", "servicio"))

        from apps.cobros.views import total_del_dia

        contexto["ingresos_hoy"] = total_del_dia(hoy)
        contexto["citas_hoy"], contexto["citas_manana"] = del_dia(hoy), del_dia(hoy + datetime.timedelta(days=1))
        contexto["atendidas_hoy"] = sum(c.estado == Cita.ATENDIDA for c in contexto["citas_hoy"])
        contexto["pendientes_hoy"] = sum(c.estado == Cita.PROGRAMADA for c in contexto["citas_hoy"])
        contexto["inasistencias_mes"] = Cita.objects.filter(
            estado=Cita.INASISTENCIA, inicio__gte=timezone.make_aware(datetime.datetime.combine(hoy.replace(day=1), datetime.time.min)),
            inicio__lt=timezone.make_aware(datetime.datetime.combine(hoy + datetime.timedelta(days=1), datetime.time.min))).count()
    return render(request, "cuentas/inicio.html", contexto)


def _supera_limite(clave, maximo):
    cache.add(clave, 0, VENTANA_SEGUNDOS)
    return cache.incr(clave) > maximo


class RecuperarClaveView(auth_views.PasswordResetView):
    """Pide el enlace de recuperación. Responde igual exista o no el correo, y limita envíos por correo e IP."""

    template_name = "cuentas/recuperar_clave.html"
    email_template_name = "cuentas/recuperar_clave_correo.txt"
    subject_template_name = "cuentas/recuperar_clave_asunto.txt"

    def form_valid(self, form):
        correo = form.cleaned_data["email"].strip().lower()
        # shortcut: REMOTE_ADDR directo; detrás de un proxy en la nube habrá que leer X-Forwarded-For de forma confiable.
        ip = self.request.META.get("REMOTE_ADDR", "")
        bloqueado_correo = _supera_limite(f"recuperar:correo:{correo}", settings.RECUPERACION_MAX_POR_CORREO)
        bloqueado_ip = _supera_limite(f"recuperar:ip:{ip}", settings.RECUPERACION_MAX_POR_IP)
        if bloqueado_correo or bloqueado_ip:
            return HttpResponseRedirect(self.get_success_url())  # misma respuesta, sin envío
        return super().form_valid(form)
