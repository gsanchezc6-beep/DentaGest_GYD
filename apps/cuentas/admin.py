from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario

# RF-01 / LOPDP: aquí solo van modelos de configuración. Pacientes, citas, cobros e historia clínica
# NUNCA se registran en el admin, porque el superusuario saltaría los permisos (ver test_admin_sin_modelos_clinicos).
admin.site.site_header = "DentaGest · Administración del sistema"
admin.site.site_title = "DentaGest"
admin.site.index_title = "Configuración del sistema"
admin.site.site_url = "/"

admin.site.register(Usuario, UserAdmin)
