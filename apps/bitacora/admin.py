from django.contrib import admin

from .models import RegistroBitacora
from .services import puede_ver


@admin.register(RegistroBitacora)
class RegistroBitacoraAdmin(admin.ModelAdmin):
    """Solo lectura (RF-10): nadie agrega, cambia ni borra registros, tampoco el superusuario."""

    list_display = ("fecha", "usuario_nombre", "modulo", "accion", "objeto")
    list_filter = ("modulo", "accion")
    search_fields = ("usuario_nombre", "objeto", "detalle")
    date_hierarchy = "fecha"
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return puede_ver(request.user)

    def has_module_permission(self, request):
        return puede_ver(request.user)
