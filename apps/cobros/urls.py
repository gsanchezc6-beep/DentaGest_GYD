from django.urls import path

from . import views

app_name = "cobros"
urlpatterns = [
    path("", views.lista, name="lista"),
    path("cita/<int:pk>/", views.nuevo, name="nuevo"),
]