import datetime

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import render

from apps.cuentas.views import contexto_app

from .models import RegistroBitacora
from .services import puede_ver


def _fecha(texto):
    try:
        return datetime.date.fromisoformat(texto)
    except ValueError:
        return None  # fecha vacía o mal escrita: se ignora el filtro


@login_required
def lista(request):
    """Consulta de la bitácora con filtros por módulo, usuario y fecha. Solo lectura."""
    if not puede_ver(request.user):
        raise PermissionDenied
    filtros = {k: request.GET.get(k, "").strip() for k in ("modulo", "usuario", "desde", "hasta")}
    registros = RegistroBitacora.objects.all()
    if filtros["modulo"]:
        registros = registros.filter(modulo=filtros["modulo"])
    if filtros["usuario"]:
        registros = registros.filter(usuario_nombre__icontains=filtros["usuario"])
    desde, hasta = _fecha(filtros["desde"]), _fecha(filtros["hasta"])
    if desde:
        registros = registros.filter(fecha__date__gte=desde)
    if hasta:
        registros = registros.filter(fecha__date__lte=hasta)
    pagina = Paginator(registros, 25).get_page(request.GET.get("pagina"))
    modulos = RegistroBitacora.objects.order_by("modulo").values_list("modulo", flat=True).distinct()
    consulta = request.GET.copy()
    consulta.pop("pagina", None)
    return render(request, "bitacora/lista.html", {
        **contexto_app(request), "pagina": pagina, "filtros": filtros, "modulos": modulos, "consulta": consulta.urlencode(),
    })
