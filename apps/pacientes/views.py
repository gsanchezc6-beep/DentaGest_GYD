from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.cuentas.paginacion import paginar
from apps.cuentas.views import contexto_app

from apps.portal import services as portal

from . import services, telefonos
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
        if digitos.lstrip("+").isdigit():
            for variante in telefonos.variantes_de_busqueda(digitos.lstrip("+")):
                filtro |= Q(telefono__startswith=variante) | Q(representante_telefono__startswith=variante)
        pacientes = pacientes.filter(filtro)
    return render(request, "pacientes/lista.html", {**contexto_app(request), "p": paginar(request, pacientes, 20, ("paciente", "pacientes")), "q": q})


@login_required
def formulario(request, pk=None):
    _solo_odontologa(request)
    paciente = get_object_or_404(Paciente, pk=pk) if pk else None
    form = PacienteForm(request.POST or None, instance=paciente)
    if request.method == "POST" and form.is_valid():
        guardado = services.guardar(form, request.user)
        messages.success(request, f"Paciente «{guardado}» {'actualizado' if paciente else 'registrado'}.")
        if form.cleaned_data.get("enviar_acceso"):
            try:
                portal.enviar_acceso(guardado, request.user)
                messages.success(request, f"Se envió el acceso al portal a {guardado.correo}.")
            except portal.AccesoNoValido as e:
                messages.error(request, f"El paciente quedó guardado, pero no se envió el acceso: {e}")
        return redirect("pacientes:lista")
    return render(request, "pacientes/formulario.html", {**contexto_app(request), "form": form, "paciente": paciente})