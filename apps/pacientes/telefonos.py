"""Teléfonos con código de país. Se guardan en formato internacional E.164 (+593991234567) y se muestran legibles.
Ecuador va primero y por omisión; el celular ecuatoriano se escribe como siempre: 0991234567."""
import re

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

# código: (bandera, país, prefijo, patrón del número nacional sin el 0 inicial, ejemplo como se escribe).
# La bandera se dibuja con static/img/banderas/<código>.svg: Windows no muestra los emojis de bandera.
PAISES = {
    "EC": ("🇪🇨", "Ecuador", "593", r"9\d{8}", "0991234567"),
    "PE": ("🇵🇪", "Perú", "51", r"9\d{8}", "912345678"),
    "CO": ("🇨🇴", "Colombia", "57", r"3\d{9}", "3001234567"),
    "VE": ("🇻🇪", "Venezuela", "58", r"4\d{9}", "04121234567"),
    "US": ("🇺🇸", "Estados Unidos", "1", r"[2-9]\d{9}", "2025550123"),
    "ES": ("🇪🇸", "España", "34", r"[67]\d{8}", "612345678"),
}
OPCIONES = [(c, f"{n} +{p}") for c, (b, n, p, _, _) in PAISES.items()]
e164 = RegexValidator(r"^\+\d{8,15}$", "Teléfono en formato internacional no válido.")


def normalizar(pais, texto):
    """«099 123 4567» con EC → «+593991234567». Acepta también el número con su prefijo (+593…, 593…)."""
    bandera, nombre, prefijo, patron, ejemplo = PAISES[pais]
    digitos = re.sub(r"[\s\-().]", "", texto or "")
    if digitos.startswith("+"):
        digitos = digitos[1:]
        if not digitos.startswith(prefijo):
            raise ValidationError(f"Ese número no es de {nombre} (+{prefijo}). Elige su país en la lista.")
        digitos = digitos[len(prefijo):]
    elif digitos.startswith(prefijo) and len(digitos) > len(prefijo) + 8:
        digitos = digitos[len(prefijo):]
    nacional = digitos[1:] if digitos.startswith("0") else digitos
    if not digitos.isdigit() or not re.fullmatch(patron, nacional):
        if pais == "EC":
            raise ValidationError("Para Ecuador escribe un celular de 10 dígitos que empiece con 09, por ejemplo 0991234567.")
        raise ValidationError(f"Ese número no es un celular válido de {nombre}; por ejemplo {ejemplo}.")
    return f"+{prefijo}{nacional}"


def separar(numero):
    """«+593991234567» → («EC», «0991234567»): para mostrarlo en el formulario como se escribe."""
    if not numero:
        return "EC", ""
    if not numero.startswith("+"):
        return "EC", numero  # dato antiguo sin código
    for codigo, (_, _, prefijo, patron, _) in sorted(PAISES.items(), key=lambda x: -len(x[1][2])):
        resto = numero[1 + len(prefijo):]
        if numero[1:].startswith(prefijo) and re.fullmatch(patron, resto):
            return codigo, ("0" + resto if codigo in ("EC", "VE") else resto)
    return "EC", numero


def legible(numero):
    """«+593991234567» → «099 123 4567» (Ecuador, como se marca aquí); «+51912345678» → «+51 912 345 678»."""
    if not numero or not numero.startswith("+"):
        return numero or ""
    pais, nacional = separar(numero)
    if pais == "EC":
        return f"{nacional[:3]} {nacional[3:6]} {nacional[6:]}"
    grupos = " ".join(nacional[i:i + 3] for i in range(0, len(nacional), 3))
    return f"+{PAISES[pais][2]} {grupos}"


def pais_de(numero):
    """Código del país del número («ec», «pe»…), para su bandera; vacío si no hay número."""
    return separar(numero)[0].lower() if numero else ""


def variantes_de_busqueda(digitos):
    """Lo que escribe la odontóloga (0991…, 593991…, 991…) → prefijos guardados que pueden coincidir."""
    variantes = {digitos}
    if digitos.startswith("0"):
        variantes.add("+593" + digitos[1:])
    variantes.add("+" + digitos)
    return variantes