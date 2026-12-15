from django.contrib import messages
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.cuentas.paginacion import paginar
from apps.cuentas.roles import rol_de
from apps.cuentas.views import contexto_app

from . import services
from .forms import UsuarioForm


def _verificar(request):
    if not services.puede_gestionar(request.user):
        raise PermissionDenied


@login_required
def lista(request):
    _verificar(request)
    q = request.GET.get("q", "").strip()
    usuarios = get_user_model().objects.filter(acceso_paciente__isnull=True).prefetch_related("groups").order_by("username")  # los pacientes se gestionan desde su ficha
    if q:
        usuarios = usuarios.filter(Q(username__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q))
    p = paginar(request, usuarios, 25, ("usuario", "usuarios"))
    for u in p["pagina"]:
        u.rol = rol_de(u)
        u.motivo = services.motivo_protegida(request.user, u)
    return render(request, "usuarios/lista.html", {**contexto_app(request), "p": p, "q": q})


@login_required
def formulario(request, pk=None):
    _verificar(request)
    usuario = get_object_or_404(get_user_model(), pk=pk) if pk else None
    motivo = usuario and services.motivo_protegida(request.user, usuario)
    if motivo:
        raise PermissionDenied(motivo)
    form = UsuarioForm(request.POST or None, instance=usuario, actor=request.user)
    if request.method == "POST" and form.is_valid():
        guardado = services.guardar(form, request.user)
        if guardado.pk == request.user.pk and form.cleaned_data.get("password1"):
            update_session_auth_hash(request, guardado)  # cambiar la propia contraseña no cierra la sesión
        messages.success(request, f"Usuario «{guardado.get_username()}» {'actualizado' if usuario else 'creado'}.")
        return redirect("usuarios:lista")
    return render(request, "usuarios/formulario.html", {**contexto_app(request), "form": form, "usuario": usuario})