from django.urls import path

from . import views

app_name = "servicios"
urlpatterns = [
    path("", views.lista, name="lista"),
    path("nuevo/", views.formulario, name="nuevo"),
    path("<int:pk>/editar/", views.formulario, name="editar"),
    path("<int:pk>/estado/", views.estado, name="estado"),
]