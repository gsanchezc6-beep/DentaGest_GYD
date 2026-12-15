from django import forms

from .models import PALETAS, Configuracion, colores_de

TIPOS = {b"\x89PNG\r\n\x1a\n": "image/png", b"\xff\xd8\xff": "image/jpeg"}
MAXIMO = 512 * 1024


def tipo_de_imagen(cabecera):
    """Por los primeros bytes, no por el nombre: un .png que no es PNG no pasa. SVG no se acepta (puede llevar código)."""
    for firma, tipo in TIPOS.items():
        if cabecera.startswith(firma):
            return tipo
    if cabecera[:4] == b"RIFF" and cabecera[8:12] == b"WEBP":
        return "image/webp"
    return None


class ConfiguracionForm(forms.ModelForm):
    logo = forms.FileField(label="Logo", required=False,
                                   widget=forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg,image/webp", "class": "form-control"}),
                                   help_text="PNG, JPG o WebP, de preferencia cuadrado, de 512 KB como máximo.")
    quitar_logo = forms.BooleanField(label="Volver al logo original", required=False,
                                     widget=forms.CheckboxInput(attrs={"class": "form-check-input"}))

    class Meta:
        model = Configuracion
        fields = ["nombre", "paleta"]
        widgets = {"paleta": forms.RadioSelect, "nombre": forms.TextInput(attrs={"class": "form-control"})}
        error_messages = {"nombre": {"required": "Escribe el nombre de la aplicación.",
                                     "max_length": "Máximo 40 caracteres (tiene %(show_value)d)."},
                          "paleta": {"invalid_choice": "Elige una de las paletas de la lista."}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["paleta"].widget.attrs["class"] = "form-check-input"
        self.paletas = [colores_de(k) for k in PALETAS]

    def clean_nombre(self):
        return " ".join(self.cleaned_data["nombre"].split())

    def clean_logo(self):
        archivo = self.cleaned_data.get("logo")
        if not archivo:
            return None
        if archivo.size > MAXIMO:
            raise forms.ValidationError(f"El logo pesa {-(-archivo.size // 1024)} KB y el máximo es 512 KB. Reduce la imagen e inténtalo de nuevo.")
        contenido = archivo.read()
        tipo = tipo_de_imagen(contenido[:12])
        if not tipo:
            raise forms.ValidationError("Ese archivo no es una imagen válida. Usa una imagen PNG, JPG o WebP (SVG no se acepta por seguridad).")
        return contenido, tipo