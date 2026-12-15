from django.contrib.auth.models import AbstractUser


class Usuario(AbstractUser):
    """Usuario del sistema (RF-01). Personalizado desde la primera migración para poder extenderlo."""

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
