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
MENSAJE_CRUCE = "Otra persona acaba de ocupar ese horario. Elige otra hora."  # carrera entre validar y guardar
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
DIAS_BUSQUEDA = 14
MENSAJE_NO_REPROGRAMABLE = "Esta cita está {estado}; solo se reprograman citas programadas o con inasistencia."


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


def _cruces(inicio, fin, excluir_pk=None):
    return Cita.objects.filter(estado__in=Cita.OCUPAN_HORARIO, inicio__lt=fin, fin__gt=inicio).exclude(pk=excluir_pk)


def hay_cruce(inicio, fin, excluir_pk=None):
    return _cruces(inicio, fin, excluir_pk).exists()


def _dia(dt):
    local = timezone.localtime(dt)
    return f"{DIAS[local.weekday()]} {local:%d/%m}"


def _aware(fecha, hora):
    return timezone.make_aware(datetime.datetime.combine(fecha, hora))


def proximo_libre(inicio, minutos, excluir_pk=None, dias=DIAS_BUSQUEDA):
    """Primer inicio desde `inicio` en que caben `minutos` dentro de una jornada y sin cruzar otra cita; None si no hay."""
    duracion = datetime.timedelta(minutes=minutos)
    horarios = {h.dia: h.intervalos() for h in HorarioDia.objects.all()}
    candidato = max(inicio, ahora()).replace(second=0, microsecond=0)
    fecha = timezone.localtime(candidato).date()
    for _ in range(dias + 1):
        for abre, cierra in horarios.get(fecha.weekday(), []):
            candidato = max(candidato, _aware(fecha, abre))
            while candidato + duracion <= _aware(fecha, cierra):
                choque = _cruces(candidato, candidato + duracion, excluir_pk).order_by("-fin").first()
                if not choque:
                    return candidato
                candidato = choque.fin
        fecha += datetime.timedelta(days=1)
        candidato = _aware(fecha, datetime.time.min)
    return None


def _horario_del_dia(inicio, minutos):
    local = timezone.localtime(inicio)
    horario = HorarioDia.objects.filter(dia=local.weekday()).first()
    tramos = horario.intervalos() if horario else []
    if not tramos:
        return f"Ese día queda fuera del horario de atención: el {_dia(inicio)} no se atiende. Elige otro día."
    texto = " y ".join(f"de {i:%H:%M} a {f:%H:%M}" for i, f in tramos)
    return (f"Esa hora queda fuera del horario de atención: el {_dia(inicio)} se atiende {texto}, "
            f"y una cita de {minutos} min debe caber completa en uno de esos tramos.")


def _mensaje_cruce(inicio, fin, excluir_pk):
    otra = _cruces(inicio, fin, excluir_pk).select_related("paciente", "servicio").order_by("inicio").first()
    minutos = int((fin - inicio).total_seconds() // 60)
    texto = (f"Ese horario se cruza con la cita de {otra.paciente} el {_dia(otra.inicio)} "
             f"de {timezone.localtime(otra.inicio):%H:%M} a {timezone.localtime(otra.fin):%H:%M} ({otra.servicio}).")
    libre = proximo_libre(inicio, minutos, excluir_pk)
    if libre:
        return f"{texto} El próximo horario libre de {minutos} min es el {_dia(libre)} a las {timezone.localtime(libre):%H:%M}."
    return f"{texto} No hay un horario libre de {minutos} min en los próximos {DIAS_BUSQUEDA} días."


def validar(inicio, fin, excluir_pk=None, permitir_pasado=False):
    minutos = int((fin - inicio).total_seconds() // 60)
    if not permitir_pasado and inicio < ahora():
        raise CitaNoValida(f"No se puede agendar en una fecha u hora que ya pasó (hoy es {timezone.localtime(ahora()):%d/%m/%Y, %H:%M}).")
    if not dentro_del_horario(inicio, fin):
        raise CitaNoValida(_horario_del_dia(inicio, minutos))
    if hay_cruce(inicio, fin, excluir_pk):
        raise CitaNoValida(_mensaje_cruce(inicio, fin, excluir_pk))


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
        raise CitaNoValida(MENSAJE_NO_REPROGRAMABLE.format(estado=cita.get_estado_display().lower()))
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
        nuevo = dict(Cita.ESTADOS).get(estado, estado)
        raise CitaNoValida(f"Una cita {cita.get_estado_display().lower()} no puede pasar a «{str(nuevo).lower()}».")
    anterior = cita.get_estado_display()
    cita.estado = estado
    cita.save(update_fields=["estado"])
    registrar(usuario, MODULO, RegistroBitacora.MODIFICAR, cita, f"Estado: {anterior} → {cita.get_estado_display()}")
    return cita


def atender_sin_cita(paciente, servicio, usuario, ahora=None):
    """Atención sin cita: empieza ahora, en un horario libre, con la duración del servicio."""
    inicio = (ahora or globals()["ahora"]()).replace(second=0, microsecond=0)
    return crear(paciente, servicio, inicio, servicio.duracion_minutos, usuario, sin_cita=True)