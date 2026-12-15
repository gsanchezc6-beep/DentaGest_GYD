from django import forms
from django.db.models.functions import Lower

from .models import Servicio


class ServicioForm(forms.ModelForm):
    class Meta:
        model = Servicio
        fields = ["nombre", "tipo_precio", "precio", "duracion_minutos", "elegible_descuento"]
        widgets = {
            "tipo_precio": forms.RadioSelect(attrs={"class": "form-check-input"}),
            "precio": forms.NumberInput(attrs={"step": "0.01", "min": "0.01", "inputmode": "decimal"}),
            "duracion_minutos": forms.NumberInput(attrs={"min": "5", "max": "480", "step": "5"}),
        }

    def clean_nombre(self):
        nombre = " ".join(self.cleaned_data["nombre"].split())
        repetido = Servicio.objects.annotate(n=Lower("nombre")).filter(n=nombre.lower()).exclude(pk=self.instance.pk).first()
        if repetido and not repetido.activo:
            raise forms.ValidationError(f"«{repetido.nombre}» está desactivado: reactívalo desde la pestaña Inactivos.")
        if repetido:
            raise forms.ValidationError(f"Ya existe el servicio «{repetido.nombre}».")
        return nombre

    def clean(self):
        datos = super().clean()
        tipo, precio = datos.get("tipo_precio"), datos.get("precio")
        if tipo == Servicio.VALORACION:
            datos["precio"] = None
            self.errors.pop("precio", None)  # el precio no aplica
        elif tipo and "precio" not in self.errors and (precio is None or precio <= 0):
            self.add_error("precio", "Escribe un precio mayor a 0." if tipo == Servicio.FIJO else "Escribe el precio mínimo desde el que se cobra (mayor a 0).")
        if tipo == Servicio.DESDE and datos.get("elegible_descuento"):
            self.add_error("elegible_descuento", "Un servicio con precio «desde» no es elegible para el descuento (RF-11).")
        return datos