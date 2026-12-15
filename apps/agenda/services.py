"""Reglas de la agenda (RF-04) y su registro en la bitácora (RF-10)."""
import datetime

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar

from .models import Cita, HorarioDia

MODULO = "Agenda"
TRANSICIONES = {
    Cita.PROGRAMADA: {Cita.ATENDIDA, Cita.CANCELADA, Cita.INASISTENCIA},
    Cita.INASISTENCIA: {Cita.CANCELADA},  # además puede reprogramarse
}
MENSAJE_CRUCE = "Ese horario se cruza con otra cita. Elige otra hora."


class CitaNoValida(Exception):
    pass


def ahora():
    return timezone.now()


def puede_gestionar(usuario):
    """RF-01: citas solo para la odontóloga."""
    from apps.cuentas.roles import es_odontologa

    return usuario.is_authenticated and es_odontologa(usuario)


def puede_configurar_horario(usuario):
    """El horario es configuración: odontóloga y administrador."""
    from apps.cuentas.roles import rol_de

    return usuario.is_authenticated and rol_de(usuario) is not None


def dentro_del_horario(inicio, fin):
    """La cita entera debe caber en una jornada del día (no cruza el almuerzo ni pasa de medianoche)."""
    inicio_l, fin_l = timezone.localtime(inicio), timezone.localtime(fin)
    if inicio_l.date() != fin_l.date():
        return False
    horario = HorarioDia.objects.filter(dia=inicio_l.weekday()).first()
    if not horario:
        return False
    return any(i <= inicio_l.time() and fin_l.time() <= f for i, f in horario.intervalos())


def hay_cruce(inicio, fin, excluir_pk=None):
    return Cita.objects.filter(estado__in=Cita.OCUPAN_HORARIO, inicio__lt=fin, fin__gt=inicio).exclude(pk=excluir_pk).exists()


def validar(inicio, fin, excluir_pk=None, permitir_pasado=False):
    if not permitir_pasado and inicio < ahora():
        raise CitaNoValida("No se puede agendar en una fecha u hora que ya pasó.")
    if not dentro_del_horario(inicio, fin):
        raise CitaNoValida("Esa hora queda fuera del horario de atención (o cruza el almuerzo).")
    if hay_cruce(inicio, fin, excluir_pk):
        raise CitaNoValida(MENSAJE_CRUCE)


def _hora(dt):
    return f"{timezone.localtime(dt):%d/%m/%Y %H:%M}"


def _guardar(cita):
    try:
        with transaction.atomic():
            cita.save()
    except IntegrityError:  # otra persona tomó el horario entre la validación y el guardado
        raise CitaNoValida(MENSAJE_CRUCE)


@transaction.atomic
def crear(paciente, servicio, inicio, duracion, usuario, sin_cita=False):
    fin = inicio + datetime.timedelta(minutes=duracion)
    validar(inicio, fin, permitir_pasado=sin_cita)
    cita = Cita(paciente=paciente, servicio=servicio, inicio=inicio, fin=fin, duracion_minutos=duracion, sin_cita=sin_cita)
    _guardar(cita)
    registrar(usuario, MODULO, RegistroBitacora.CREAR, cita,
              f"{'Atención sin cita' if sin_cita else 'Cita agendada'}: {servicio}, {duracion} min")
    return cita


@transaction.atomic
def reprogramar(cita, paciente, servicio, inicio, duracion, usuario):
    if not cita.reprogramable:
        raise CitaNoValida("Solo se reprograman citas programadas o con inasistencia.")
    fin = inicio + datetime.timedelta(minutes=duracion)
    validar(inicio, fin, excluir_pk=cita.pk)
    cambios = []
    if cita.inicio != inicio or cita.duracion_minutos != duracion:
        cambios.append(f"Horario: {_hora(cita.inicio)} → {_hora(inicio)} ({duracion} min)")
    if cita.servicio_id != servicio.pk:
        cambios.append(f"Servicio: {cita.servicio} → {servicio}")
    if cita.paciente_id != paciente.pk:
        cambios.append("Paciente cambiado")
    if cita.estado == Cita.INASISTENCIA:
        cambios.append("Inasistencia reprogramada")
    cita.paciente, cita.servicio, cita.inicio, cita.fin, cita.duracion_minutos = paciente, servicio, inicio, fin, duracion
    cita.estado = Cita.PROGRAMADA
    _guardar(cita)
    if cambios:
        registrar(usuario, MODULO, RegistroBitacora.MODIFICAR, cita, "; ".join(cambios))
    return cita


@transaction.atomic
def cambiar_estado(cita, estado, usuario):
    if estado not in TRANSICIONES.get(cita.estado, set()):
        raise CitaNoValida(f"Una cita {cita.get_estado_display().lower()} no puede pasar a ese estado.")
    anterior = cita.get_estado_display()
    cita.estado = estado
    cita.save(update_fields=["estado"])
    registrar(usuario, MODULO, RegistroBitacora.MODIFICAR, cita, f"Estado: {anterior} → {cita.get_estado_display()}")
    return cita


def atender_sin_cita(paciente, servicio, usuario, ahora=None):
    """Atención sin cita: empieza ahora, en un horario libre, con la duración del servicio."""
    inicio = (ahora or globals()["ahora"]()).replace(second=0, microsecond=0)
    return crear(paciente, servicio, inicio, servicio.duracion_minutos, usuario, sin_cita=True)