from django import forms
from django.utils import timezone

from . import telefonos
from .models import Paciente
from .services import edad, es_menor

REPRESENTANTE = ("representante_nombres", "representante_parentesco", "representante_telefono")
TELEFONOS = ("telefono", "representante_telefono")


class PacienteForm(forms.ModelForm):
    consentimiento = forms.BooleanField(
        label="El paciente (o su representante) autoriza el tratamiento de sus datos personales y clínicos.",
        required=False,
    )
    enviar_acceso = forms.BooleanField(label="Enviarle por correo un usuario y una contraseña temporal para el portal de pacientes (ver sus citas).",
                                       required=False)
    telefono_pais = forms.ChoiceField(label="País", choices=telefonos.OPCIONES, initial="EC", required=False)
    representante_telefono_pais = forms.ChoiceField(label="País", choices=telefonos.OPCIONES, initial="EC", required=False)

    class Meta:
        model = Paciente
        fields = ["nombres", "fecha_nacimiento", "telefono", "correo", *REPRESENTANTE]
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "telefono": forms.TextInput(attrs={"inputmode": "tel", "autocomplete": "off", "placeholder": "0991234567"}),
            "representante_telefono": forms.TextInput(attrs={"inputmode": "tel", "autocomplete": "off", "placeholder": "0991234567"}),
            "correo": forms.EmailInput(attrs={"placeholder": "Opcional"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._originales = {c: getattr(self.instance, c) for c in TELEFONOS}
        for campo in TELEFONOS:
            self.fields[campo].validators = []  # se valida según el país en clean()
            self.fields[campo].max_length = None
            self.fields[campo].widget.attrs.pop("maxlength", None)
            if self.instance.pk:  # se muestra como se escribe: 0991234567 y el país aparte
                pais, nacional = telefonos.separar(getattr(self.instance, campo))
                self.initial[campo], self.initial[f"{campo}_pais"] = nacional, pais
        for nombre in ("telefono_pais", "representante_telefono_pais"):
            self.fields[nombre].widget.attrs.update({"class": "form-select dg-pais", "aria-label": "País del teléfono"})

    @property
    def changed_data(self):
        """Un teléfono cambió si cambió el número guardado, no si se escribió distinto (099… o +593 99…)."""
        datos = getattr(self, "cleaned_data", {})
        cambios = [c for c in super().changed_data if c not in TELEFONOS and not c.endswith("_pais")]
        return cambios + [c for c in TELEFONOS if datos.get(c, self._originales[c]) != self._originales[c]]

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        if fecha > timezone.localdate():
            raise forms.ValidationError(f"La fecha de nacimiento no puede ser posterior a hoy ({timezone.localdate():%d/%m/%Y}).")
        return fecha

    def _telefono(self, datos, campo):
        texto = datos.get(campo, "")
        if not texto or campo in self.errors:
            return texto
        try:
            return telefonos.normalizar(datos.get(f"{campo}_pais") or "EC", texto)
        except forms.ValidationError as e:
            self.add_error(campo, e)
            return texto

    def clean(self):
        datos = super().clean()
        nacimiento = datos.get("fecha_nacimiento")
        menor = bool(nacimiento) and es_menor(nacimiento)
        if menor:
            datos["telefono"], datos["correo"] = "", ""  # el menor no lleva contacto propio: solo el de su representante
            self.errors.pop("telefono", None)
            self.errors.pop("correo", None)
            datos["representante_telefono"] = self._telefono(datos, "representante_telefono")
            faltan = [c for c in REPRESENTANTE if not datos.get(c) and c not in self.errors]
            for campo in faltan:
                self.add_error(campo, "Obligatorio: el paciente es menor de 18 años.")
            if faltan:
                self.add_error(None, f"El paciente tiene {edad(nacimiento)} años: registra a su representante (nombre, parentesco y teléfono).")
        elif nacimiento:
            for campo in REPRESENTANTE:
                datos[campo] = ""  # un adulto no lleva representante
                self.errors.pop(campo, None)
            datos["telefono"] = self._telefono(datos, "telefono")
            if not datos.get("telefono") and "telefono" not in self.errors:
                self.add_error("telefono", "Escribe el teléfono del paciente (es mayor de edad).")
        if self.instance.pk is None and not datos.get("consentimiento"):
            self.add_error("consentimiento", "Sin el consentimiento no se pueden registrar los datos del paciente.")
        return datos