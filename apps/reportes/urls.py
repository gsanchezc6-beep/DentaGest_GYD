from django.urls import path

from . import views

app_name = "reportes"
urlpatterns = [
    path("", views.caja, name="caja"),
    path("anual/", views.anual, name="anual"),
    path("pacientes/", views.pacientes, name="pacientes"),
]
