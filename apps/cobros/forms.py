from decimal import Decimal

from django import forms

from apps.servicios.models import Servicio


class ServicioPrecioSelect(forms.Select):
    """Cada opción lleva tipo, precio y elegibilidad para calcular el total en pantalla (el servidor recalcula)."""

    def create_option(self, name, value, *args, **kwargs):
        opcion = super().create_option(name, value, *args, **kwargs)
        if value:
            s = value.instance
            opcion["attrs"].update({"data-tipo": s.tipo_precio, "data-precio": f"{s.precio:.2f}" if s.precio else "",
                                    "data-elegible": "1" if s.elegible_descuento else "0"})
        return opcion


class LineaForm(forms.Form):
    servicio = forms.ModelChoiceField(Servicio.objects.filter(activo=True), label="Servicio", empty_label="Elige un servicio",
                                      widget=ServicioPrecioSelect(attrs={"class": "form-select", "data-buscable": "",
                                                                         "data-placeholder": "Escribe el servicio"}))
    cantidad = forms.IntegerField(label="Cantidad", min_value=1, max_value=50, initial=1,
                                  widget=forms.NumberInput(attrs={"class": "form-control", "inputmode": "numeric"}))
    precio = forms.DecimalField(label="Precio unitario (USD)", required=False, max_digits=8, decimal_places=2,
                                widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "inputmode": "decimal"}))

    def clean(self):
        d = super().clean()
        s, precio = d.get("servicio"), d.get("precio")
        if not s:
            return d
        if s.tipo_precio == Servicio.FIJO:
            d["precio"] = s.precio  # precio de catálogo: no se cambia al cobrar
        elif precio is None or precio <= 0:
            self.add_error("precio", "Escribe el monto cobrado; debe ser mayor a cero.")
        elif s.tipo_precio == Servicio.DESDE and precio < s.precio:
            self.add_error("precio", f"El precio mínimo de «{s.nombre}» es ${s.precio:.2f}".replace(".", ","))
        return d


class BaseLineas(forms.BaseFormSet):
    def lineas(self):
        return [(f.cleaned_data["servicio"], f.cleaned_data["cantidad"], Decimal(f.cleaned_data["precio"]))
                for f in self.forms if f.cleaned_data and not f.cleaned_data.get("DELETE")]


LineasFormSet = forms.formset_factory(LineaForm, formset=BaseLineas, extra=0, min_num=1, validate_min=True, max_num=20,
                                      validate_max=True, can_delete=True)


class SesionesForm(forms.Form):
    sesiones = forms.ModelMultipleChoiceField(queryset=None, required=False, widget=forms.CheckboxSelectMultiple,
                                              label="Otras sesiones del mismo tratamiento que cubre este pago")

    def __init__(self, *args, posibles, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["sesiones"].queryset = posibles