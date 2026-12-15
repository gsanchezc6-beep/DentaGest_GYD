import datetime

from django.conf import settings
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.utils import timezone

from .roles import ADMINISTRADOR, ODONTOLOGA, menu_para, rol_de

VENTANA_SEGUNDOS = 3600


def contexto_app(request):
    """Lo que necesita app_base.html (menú y rol) en cualquier pantalla con barra lateral."""
    return {"rol": rol_de(request.user), "menu": menu_para(request.user), "ODONTOLOGA": ODONTOLOGA, "ADMINISTRADOR": ADMINISTRADOR}


@login_required
def inicio(request):
    """P-02. Citas y cobros aún no existen: la vista muestra estados vacíos hasta esos incrementos."""
    hoy = timezone.localdate()
    contexto = {
        **contexto_app(request),
        "hoy": hoy,
        "manana": hoy + datetime.timedelta(days=1),
        "citas_hoy": [],
        "citas_manana": [],
    }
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
