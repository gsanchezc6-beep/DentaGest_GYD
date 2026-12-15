from .models import Configuracion


def marca(request):
    """Nombre, logo y colores en todas las plantillas, incluido el inicio de sesión."""
    return {"marca": Configuracion.obtener()}