from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from apps.cuentas.views import RecuperarClaveView, inicio

urlpatterns = [
    path("", inicio, name="inicio"),
    path("ingresar/", auth_views.LoginView.as_view(template_name="cuentas/login.html", redirect_authenticated_user=True), name="login"),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
    # Sin registro público (RF-01): las cuentas las crea el Administrador.
    path("recuperar-clave/", RecuperarClaveView.as_view(), name="password_reset"),
    path("recuperar-clave/enviado/", auth_views.PasswordResetDoneView.as_view(template_name="cuentas/recuperar_clave_enviado.html"), name="password_reset_done"),
    path("recuperar-clave/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(template_name="cuentas/recuperar_clave_nueva.html"), name="password_reset_confirm"),
    path("recuperar-clave/listo/", auth_views.PasswordResetCompleteView.as_view(template_name="cuentas/recuperar_clave_listo.html"), name="password_reset_complete"),
    path("bitacora/", include("apps.bitacora.urls")),
    path("pacientes/", include("apps.pacientes.urls")),
    path("servicios/", include("apps.servicios.urls")),
    path("agenda/", include("apps.agenda.urls")),
    path("cobros/", include("apps.cobros.urls")),
    path("reportes/", include("apps.reportes.urls")),
    path("usuarios/", include("apps.usuarios.urls")),
    path("configuracion/", include("apps.configuracion.urls")),
    path("portal/", include("apps.portal.urls")),
    path("admin/", admin.site.urls),
]
