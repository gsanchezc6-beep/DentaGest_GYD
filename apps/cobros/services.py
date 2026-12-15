"""Reglas de cobro (RF-06), descuento (RF-11) y registro en la bitácora (RF-10)."""
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.agenda.models import Cita
from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar

from .models import Cobro, CobroLinea

MODULO = "Cobros"
PORCENTAJE_DESCUENTO = Decimal("0.05")
MINIMO_PARA_DESCUENTO = Decimal("50")
CENTAVO = Decimal("0.01")


class CobroNoValido(Exception):
    pass


def puede_cobrar(usuario):
    """RF-01: los ingresos son solo de la odontóloga."""
    from apps.cuentas.roles import es_odontologa

    return usuario.is_authenticated and es_odontologa(usuario)


def dinero(valor):
    return f"${valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def calcular(lineas):
    """lineas: (servicio, cantidad, precio_unitario). Todo cobro se paga completo en la visita (no hay abonos),
    así que el descuento aplica siempre que el subtotal elegible llegue al mínimo."""
    subtotal = sum((precio * cantidad for _, cantidad, precio in lineas), Decimal(0)).quantize(CENTAVO)
    elegible = sum((precio * cantidad for s, cantidad, precio in lineas if s.elegible_descuento), Decimal(0)).quantize(CENTAVO)
    descuento = (elegible * PORCENTAJE_DESCUENTO).quantize(CENTAVO, ROUND_HALF_UP) if elegible >= MINIMO_PARA_DESCUENTO else Decimal("0.00")
    return {"subtotal": subtotal, "elegible": elegible, "descuento": descuento, "total": subtotal - descuento}


def cobrable(cita):
    return cita.estado == Cita.PROGRAMADA and cita.cobro_id is None


def motivo_no_cobrable(cita, quien="Esta cita"):
    """Por qué no se puede cobrar, con el cuándo y el cuánto si ya se cobró."""
    if cita.cobro_id:
        cuando = timezone.localtime(cita.cobro.fecha)
        return f"{quien} ya se cobró el {cuando:%d/%m/%Y} a las {cuando:%H:%M} por {dinero(cita.cobro.total)}."
    return f"{quien} está {cita.get_estado_display().lower()}; solo se cobran citas programadas."


def sesiones_posibles(cita):
    """Otras citas programadas y sin cobrar del mismo paciente, desde hoy: las sesiones del mismo tratamiento."""
    return (Cita.objects.filter(paciente_id=cita.paciente_id, estado=Cita.PROGRAMADA, cobro__isnull=True, inicio__gte=cita.inicio)
            .exclude(pk=cita.pk).select_related("servicio").order_by("inicio"))


@transaction.atomic
def cobrar(cita, lineas, usuario, sesiones=()):
    ids = [cita.pk, *(s.pk for s in sesiones)]
    citas = list(Cita.objects.select_for_update().filter(pk__in=ids))  # bloquea: dos cobros a la vez no pasan
    if len(citas) != len(set(ids)):
        raise CobroNoValido("Alguna de las citas ya no existe.")
    for c in citas:
        if c.paciente_id != cita.paciente_id:
            raise CobroNoValido("Las sesiones deben ser del mismo paciente.")
        if not cobrable(c):
            raise CobroNoValido(motivo_no_cobrable(c, f"La cita del {timezone.localtime(c.inicio):%d/%m/%Y %H:%M}"))
    if not lineas:
        raise CobroNoValido("Agrega al menos un servicio.")
    r = calcular(lineas)
    if r["total"] <= 0:
        raise CobroNoValido("El monto debe ser mayor a cero.")
    cobro = Cobro.objects.create(paciente_id=cita.paciente_id, subtotal=r["subtotal"], subtotal_elegible=r["elegible"],
                                 descuento=r["descuento"], total=r["total"])
    CobroLinea.objects.bulk_create([CobroLinea(cobro=cobro, servicio=s, cantidad=n, precio_unitario=p, elegible=s.elegible_descuento)
                                    for s, n, p in lineas])
    Cita.objects.filter(pk__in=ids).update(cobro=cobro)
    detalle = f"Cobro en efectivo de {dinero(r['total'])} (subtotal {dinero(r['subtotal'])}"
    if r["descuento"]:
        detalle += f", descuento 5 % {dinero(r['descuento'])}"
    detalle += f"); {len(ids)} cita(s)"
    registrar(usuario, MODULO, RegistroBitacora.CREAR, cobro, detalle)
    return cobro