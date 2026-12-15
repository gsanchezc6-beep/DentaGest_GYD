from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.cuentas.views import contexto_app

from . import services
from .forms import PacienteForm
from .models import Paciente


def _solo_odontologa(request):
    if not services.puede_gestionar(request.user):
        raise PermissionDenied


@login_required
def lista(request):
    """Búsqueda por nombre (sin importar tildes ni mayúsculas) o por teléfono."""
    _solo_odontologa(request)
    q = request.GET.get("q", "").strip()
    pacientes = Paciente.objects.all()
    if q:
        digitos = "".join(q.split())
        filtro = Q(nombres__unaccent__icontains=q)
        if digitos.isdigit():
            filtro |= Q(telefono__startswith=digitos)
        pacientes = pacientes.filter(filtro)
    pagina = Paginator(pacientes, 20).get_page(request.GET.get("pagina"))
    return render(request, "pacientes/lista.html", {**contexto_app(request), "pagina": pagina, "q": q})


@login_required
def formulario(request, pk=None):
    _solo_odontologa(request)
    paciente = get_object_or_404(Paciente, pk=pk) if pk else None
    form = PacienteForm(request.POST or None, instance=paciente)
    if request.method == "POST" and form.is_valid():
        guardado = services.guardar(form, request.user)
        messages.success(request, f"Paciente «{guardado}» {'actualizado' if paciente else 'registrado'}.")
        return redirect("pacientes:lista")
    return render(request, "pacientes/formulario.html", {**contexto_app(request), "form": form, "paciente": paciente})