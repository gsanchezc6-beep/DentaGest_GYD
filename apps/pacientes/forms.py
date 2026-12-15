from django import forms
from django.utils import timezone

from .models import Paciente
from .services import edad, es_menor

REPRESENTANTE = ("representante_nombres", "representante_parentesco", "representante_telefono")


class PacienteForm(forms.ModelForm):
    consentimiento = forms.BooleanField(
        label="El paciente (o su representante) autoriza el tratamiento de sus datos personales y clínicos.",
        required=False,
    )

    class Meta:
        model = Paciente
        fields = ["nombres", "telefono", "fecha_nacimiento", "correo", *REPRESENTANTE]
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "telefono": forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off", "placeholder": "09XXXXXXXX"}),
            "representante_telefono": forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off", "placeholder": "09XXXXXXXX"}),
            "correo": forms.EmailInput(attrs={"placeholder": "Opcional"}),
        }

    def _telefono(self, campo):
        return "".join(self.data.get(campo, "").split())  # "099 123 4567" → "0991234567"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound:
            self.data = self.data.copy()
            for campo in ("telefono", "representante_telefono"):
                self.data[campo] = self._telefono(campo)

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        if fecha > timezone.localdate():
            raise forms.ValidationError(f"La fecha de nacimiento no puede ser posterior a hoy ({timezone.localdate():%d/%m/%Y}).")
        return fecha

    def clean(self):
        datos = super().clean()
        nacimiento = datos.get("fecha_nacimiento")
        if nacimiento and es_menor(nacimiento):
            faltan = [c for c in REPRESENTANTE if not datos.get(c) and c not in self.errors]
            for campo in faltan:
                self.add_error(campo, "Obligatorio: el paciente es menor de 18 años.")
            if faltan:
                self.add_error(None, f"El paciente tiene {edad(nacimiento)} años: registra a su representante (nombre, parentesco y teléfono).")
        elif nacimiento:
            for campo in REPRESENTANTE:
                datos[campo] = ""  # un adulto no lleva representante
        if self.instance.pk is None and not datos.get("consentimiento"):
            self.add_error("consentimiento", "Sin el consentimiento no se pueden registrar los datos del paciente.")
        return datos