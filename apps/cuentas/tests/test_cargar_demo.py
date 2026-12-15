"""Datos de demostración: `python manage.py cargar_demo`. Comando aparte (nunca migración) y solo con DEBUG, para no ensuciar producción."""
import pytest
from django.core.management import CommandError, call_command
from django.test import override_settings
from django.utils import timezone

from apps.agenda.models import Cita
from apps.bitacora.models import RegistroBitacora
from apps.cobros.models import Cobro
from apps.pacientes.models import Paciente

pytestmark = pytest.mark.django_db


@override_settings(DEBUG=False)
def test_no_se_ejecuta_en_produccion():
    with pytest.raises(CommandError, match="DEBUG"):
        call_command("cargar_demo")
    assert not Paciente.objects.exists()


@pytest.fixture
def demo():
    with override_settings(DEBUG=True):
        call_command("cargar_demo")


def test_crea_50_pacientes_claramente_ficticios(demo):
    pacientes = Paciente.objects.all()
    assert pacientes.count() == 50
    assert all(p.nombres.startswith("Demo ") for p in pacientes)
    assert all((p.telefono == "" and not p.correo) if p.es_menor else p.telefono.startswith("+593900") for p in pacientes)  # el menor no lleva contacto propio
    for p in pacientes:
        p.full_clean()  # datos válidos: teléfono 09XXXXXXXX, representante si es menor
        if p.es_menor:
            assert p.representante_nombres and p.representante_telefono


def test_cada_paciente_tiene_historial(demo):
    ahora = timezone.now()
    for p in Paciente.objects.all():
        assert p.citas.filter(inicio__lt=ahora).exists()
    pasadas = Cita.objects.filter(inicio__lt=ahora)
    assert pasadas.filter(estado=Cita.ATENDIDA).count() > pasadas.filter(estado=Cita.INASISTENCIA).count() > 0
    assert pasadas.filter(estado=Cita.CANCELADA).exists()
    assert Cita.objects.filter(inicio__gte=ahora, estado=Cita.PROGRAMADA).exists()


def test_atendidas_pagadas_antes_de_la_atencion(demo):
    for c in Cita.objects.filter(estado=Cita.ATENDIDA).select_related("cobro"):
        assert c.cobro is not None and c.cobro.fecha <= c.inicio
    assert Cobro.objects.filter(descuento__gt=0).exists()  # hay visitas que llegan a los 50 USD elegibles
    assert not Cita.objects.filter(estado__in=[Cita.INASISTENCIA, Cita.CANCELADA], cobro__isnull=False).exists()


def test_queda_en_la_bitacora_como_demostracion(demo):
    registros = RegistroBitacora.objects.filter(usuario_nombre="sistema", detalle__contains="demostración")
    assert registros.filter(modulo="Pacientes").count() == 50
    assert registros.filter(modulo="Cobros").exists()


def test_volver_a_ejecutar_no_duplica(demo):
    with override_settings(DEBUG=True):
        call_command("cargar_demo")
    assert Paciente.objects.count() == 50