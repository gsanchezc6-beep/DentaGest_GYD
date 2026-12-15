"""Paginación común de las tablas (gridview): página, rango numerado con «…» y consulta sin el número de página."""
from django.core.paginator import Paginator


def paginar(request, objetos, por_pagina, nombre):
    """nombre: (singular, plural) para el contador, p. ej. ("registro", "registros")."""
    pagina = Paginator(objetos, por_pagina).get_page(request.GET.get("pagina"))  # fuera de rango o mal escrita: la más cercana
    consulta = request.GET.copy()
    consulta.pop("pagina", None)
    return {
        "pagina": pagina,
        "rango": pagina.paginator.get_elided_page_range(pagina.number, on_each_side=1, on_ends=1),
        "consulta": consulta.urlencode() + ("&" if consulta else ""),
        "nombre": nombre[0] if pagina.paginator.count == 1 else nombre[1],
    }