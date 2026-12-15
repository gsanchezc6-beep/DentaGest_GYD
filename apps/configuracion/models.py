from django.db import models

# Paletas fijas (el usuario elige, no escribe colores): cada una cumple contraste AA (ver pruebas).
# marino: texto; azul y menta-oscuro: botones y enlaces con texto blanco; menta: acentos; turquesa: brillos; menta-claro: fondo.
PALETAS = {
    "menta": {"nombre": "Menta", "marino": "#1e405b", "azul": "#0a6aa8", "menta": "#2ab097", "menta-oscuro": "#17806d",
              "turquesa": "#4bf5db", "menta-claro": "#e8f8f6"},
    "azul": {"nombre": "Azul clínico", "marino": "#1b3a5c", "azul": "#1d4f91", "menta": "#3b8fd9", "menta-oscuro": "#1f66b0",
             "turquesa": "#8fd0ff", "menta-claro": "#eaf2fb"},
    "lavanda": {"nombre": "Lavanda", "marino": "#352a55", "azul": "#4b3a8f", "menta": "#8a6fd1", "menta-oscuro": "#6347b3",
                "turquesa": "#d4c6ff", "menta-claro": "#f3f0fb"},
    "coral": {"nombre": "Coral", "marino": "#4a2c2a", "azul": "#9a3b28", "menta": "#e0795b", "menta-oscuro": "#b2482f",
              "turquesa": "#ffc6ad", "menta-claro": "#fcf2ed"},
    "grafito": {"nombre": "Grafito", "marino": "#1f2b36", "azul": "#2e4153", "menta": "#5d7b93", "menta-oscuro": "#3e5a72",
                "turquesa": "#b4cadb", "menta-claro": "#eef2f5"},
}


def _rgb(hexa):
    return ", ".join(str(int(hexa[i:i + 2], 16)) for i in (1, 3, 5))


def colores_de(clave):
    """Colores de una paleta con nombres usables en plantillas (guion bajo) y sus versiones RGB."""
    p = PALETAS.get(clave, PALETAS["menta"])
    return {**{k.replace("-", "_"): v for k, v in p.items()}, "clave": clave,
            "menta_rgb": _rgb(p["menta"]), "azul_rgb": _rgb(p["azul"]), "primario_rgb": _rgb(p["menta-oscuro"])}


class Configuracion(models.Model):
    """Datos maestros de la marca: una sola fila (pk=1)."""

    nombre = models.CharField("nombre de la aplicación", max_length=40, default="DentaGest")
    paleta = models.CharField("paleta de colores", max_length=20, default="menta",
                              choices=[(k, v["nombre"]) for k, v in PALETAS.items()])
    logo = models.BinaryField("logo", null=True, blank=True)  # en la base: entra en los respaldos y no exige Pillow ni MEDIA
    logo_tipo = models.CharField(max_length=20, blank=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "configuración"
        verbose_name_plural = "configuración"
        default_permissions = ()
        permissions = [("cambiar_configuracion", "Puede cambiar nombre, logo y colores")]

    @classmethod
    def obtener(cls):
        return cls.objects.get_or_create(pk=1)[0]

    @property
    def colores(self):
        return colores_de(self.paleta)