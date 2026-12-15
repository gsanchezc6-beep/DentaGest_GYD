import datetime

from django import forms
from django.db.models import Max
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.pacientes.models import Paciente
from apps.servicios.models import Servicio

from .models import HorarioDia


class ServicioSelect(forms.Select):
    """Cada opción lleva su duración para proponerla al elegir el servicio."""

    def create_option(self, name, value, *args, **kwargs):
        opcion = super().create_option(name, value, *args, **kwargs)
        if value:
            opcion["attrs"]["data-duracion"] = value.instance.duracion_minutos
        return opcion


RECIENTES = 8


class PacienteSelect(forms.Select):
    """Cada opción lleva el teléfono (para distinguir homónimos) y, si es reciente, su orden: el buscador muestra
    solo los recientes hasta que se escribe."""

    recientes = {}

    def create_option(self, name, value, *args, **kwargs):
        opcion = super().create_option(name, value, *args, **kwargs)
        if value:
            p = value.instance
            opcion["attrs"]["data-detalle"] = p.contacto
            if p.pk in self.recientes:
                opcion["attrs"]["data-reciente"] = self.recientes[p.pk]
        return opcion


def pacientes_recientes(limite=RECIENTES):
    """Los que tuvieron o tienen cita más reciente; si no tienen citas, cuenta cuándo se registraron."""
    ids = (Paciente.objects.annotate(ultima=Coalesce(Max("citas__inicio"), "creado")).order_by("-ultima")
           .values_list("pk", flat=True)[:limite])
    return {pk: i for i, pk in enumerate(ids)}


class CitaForm(forms.Form):
    paciente = forms.ModelChoiceField(Paciente.objects.all(), label="Paciente", empty_label="Elige un paciente",
                                      widget=PacienteSelect(attrs={"data-buscable": "", "data-placeholder": "Escribe el nombre o el teléfono",
                                                                   "data-recientes": "Pacientes recientes"}))
    servicio = forms.ModelChoiceField(Servicio.objects.filter(activo=True), label="Servicio", empty_label="Elige un servicio",
                                      widget=ServicioSelect(attrs={"data-buscable": "", "data-placeholder": "Escribe el servicio"}))
    fecha = forms.DateField(label="Fecha", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    hora = forms.TimeField(label="Hora", widget=forms.TimeInput(attrs={"type": "time", "step": 300}, format="%H:%M"))
    duracion_minutos = forms.IntegerField(label="Duración (min)", min_value=5, max_value=480,
                                          widget=forms.NumberInput(attrs={"step": 5}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "form-select" if isinstance(campo.widget, forms.Select) else "form-control")
        self.fields["paciente"].widget.recientes = pacientes_recientes()

    def clean(self):
        datos = super().clean()
        if datos.get("fecha") and datos.get("hora"):
            datos["inicio"] = timezone.make_aware(datetime.datetime.combine(datos["fecha"], datos["hora"]))
        return datos


class SinCitaForm(forms.Form):
    paciente = forms.ModelChoiceField(Paciente.objects.all(), label="Paciente", empty_label="Elige un paciente",
                                      widget=PacienteSelect(attrs={"id": "sc-paciente", "class": "form-select", "required": True,
                                                                   "data-buscable": "", "data-placeholder": "Escribe el nombre o el teléfono",
                                                                   "data-recientes": "Pacientes recientes"}))
    servicio = forms.ModelChoiceField(Servicio.objects.filter(activo=True), label="Servicio")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["paciente"].widget.recientes = pacientes_recientes()


class HorarioDiaForm(forms.ModelForm):
    class Meta:
        model = HorarioDia
        fields = ["abierto", "manana_inicio", "manana_fin", "tarde_inicio", "tarde_fin"]
        widgets = {c: forms.TimeInput(attrs={"type": "time"}, format="%H:%M")
                   for c in ("manana_inicio", "manana_fin", "tarde_inicio", "tarde_fin")}

    def clean(self):
        d = super().clean()
        if not d.get("abierto"):
            return d
        mi, mf, ti, tf = (d.get(c) for c in ("manana_inicio", "manana_fin", "tarde_inicio", "tarde_fin"))
        if not (mi and mf):
            raise forms.ValidationError("Indica a qué hora abre y cierra en la mañana.")
        if mi >= mf:
            raise forms.ValidationError("La hora de cierre debe ser posterior a la de apertura.")
        if bool(ti) != bool(tf):
            raise forms.ValidationError("Completa las dos horas de la tarde o deja ambas vacías.")
        if ti and (ti < mf or ti >= tf):
            raise forms.ValidationError("La tarde debe empezar después del almuerzo y terminar después de empezar.")
        return d