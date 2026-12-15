from django import forms
from django.contrib.auth import get_user_model, password_validation

from apps.cuentas.roles import rol_de

from . import services


class UsuarioForm(forms.ModelForm):
    rol = forms.ChoiceField(label="Rol", required=False)
    ver_bitacora = forms.BooleanField(label="Puede ver la bitácora", required=False,
                                      help_text="Muestra datos de pacientes: solo lo concede la odontóloga.")
    password1 = forms.CharField(label="Contraseña", required=False, strip=False,
                                widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "class": "form-control"}))
    password2 = forms.CharField(label="Repite la contraseña", required=False, strip=False,
                                widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "class": "form-control"}))

    class Meta:
        model = get_user_model()
        fields = ["username", "first_name", "last_name", "email", "is_active"]
        labels = {"username": "Usuario", "first_name": "Nombres", "last_name": "Apellidos", "email": "Correo", "is_active": "Cuenta activa"}
        help_texts = {"username": "Con este nombre inicia sesión. Letras, números y @ . + - _"}

    def __init__(self, *args, actor, **kwargs):
        super().__init__(*args, **kwargs)
        self.actor = actor
        self.fields["email"].required = True  # para recuperar la contraseña
        for nombre, campo in self.fields.items():
            if not isinstance(campo.widget, (forms.CheckboxInput, forms.PasswordInput)):
                campo.widget.attrs.setdefault("class", "form-select" if nombre == "rol" else "form-control")
        self.fields["is_active"].widget.attrs["class"] = "form-check-input"
        self.fields["ver_bitacora"].widget.attrs["class"] = "form-check-input"
        self.fields["rol"].choices = [("", "Sin rol (no ve ningún módulo)")] + [(r, r) for r in services.roles_asignables(actor)]
        self.fields["rol"].error_messages["invalid_choice"] = "Solo la odontóloga puede asignar el rol Odontóloga."
        editando = self.instance.pk is not None
        if editando:
            self.fields["rol"].initial = rol_de(self.instance) or ""
            self.fields["ver_bitacora"].initial = self.instance.user_permissions.filter(codename="ver_bitacora").exists()
            self.fields["password1"].help_text = "Déjala vacía para conservar la actual."
        else:
            self.fields["password1"].required = self.fields["password2"].required = True
        if editando and self.instance.pk == actor.pk:  # nadie se desactiva ni se cambia el rol a sí mismo
            del self.fields["rol"], self.fields["is_active"]
        if not services.puede_conceder_permisos_clinicos(actor):
            del self.fields["ver_bitacora"]

    def clean_username(self):
        nombre = self.cleaned_data["username"]
        otro = get_user_model().objects.filter(username__iexact=nombre).exclude(pk=self.instance.pk).first()
        if otro:
            raise forms.ValidationError(f"Ya existe el usuario «{otro.username}» (no se distinguen mayúsculas).")
        return nombre

    def clean(self):
        datos = super().clean()
        p1, p2 = datos.get("password1"), datos.get("password2")
        if p1 or p2:
            if p1 != p2:
                self.add_error("password2", "Las contraseñas no coinciden.")
            else:
                try:
                    password_validation.validate_password(p1, self.instance)
                except forms.ValidationError as e:
                    self.add_error("password1", e)
        return datos

    def resumen_de_cambios(self):
        cambios = []
        for campo in self.changed_data:
            if campo in ("password1", "password2", "rol", "ver_bitacora"):
                continue  # la contraseña nunca se muestra; rol y permiso los registra la señal de roles y permisos
            if campo == "is_active":
                cambios.append("Reactivado" if self.cleaned_data["is_active"] else "Desactivado")
            else:
                cambios.append(f"{self.fields[campo].label} cambiado")
        return cambios