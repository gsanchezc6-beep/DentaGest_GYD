from django.urls import path

from . import views

app_name = "portal"
urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("contrasena/", views.clave, name="clave"),
    path("terminos/", views.terminos, name="terminos"),
    path("enviar/<int:pk>/", views.enviar, name="enviar"),
    path("quitar/<int:pk>/", views.quitar, name="quitar"),
]
