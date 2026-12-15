from django.urls import path

from . import views

app_name = "agenda"
urlpatterns = [
    path("", views.dia, name="dia"),
    path("semana/", views.semana, name="semana"),
    path("nueva/", views.formulario, name="nueva"),
    path("sin-cita/", views.sin_cita, name="sin_cita"),
    path("<int:pk>/editar/", views.formulario, name="editar"),
    path("<int:pk>/estado/", views.estado, name="estado"),
    path("horario/", views.horario, name="horario"),
]