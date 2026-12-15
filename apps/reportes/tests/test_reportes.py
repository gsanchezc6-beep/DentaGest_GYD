"""RF-08 Reportes: cierre de caja diario, ingresos por mes, número de inasistencias y servicios más solicitados.
Solo la odontóloga ve ingresos (RF-01); como todo el módulo muestra ingresos o citas, es solo suyo."""
import datetime
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from apps.agenda.models import Cita
from apps.cobros.models import Cobro, CobroLinea
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA, menu_para
from apps.pacientes.models import Paciente
from apps.reportes import services
from apps.servicios.models import Servicio

ANIO = 2025  # año pasado fijo: los datos no dependen de la fecha en que corran las pruebas


def _usuario(nombre, rol=None):
    u = get_user_model().objects.create_user(nombre, password="Clave-Segura-2026")
    if rol:
        u.groups.add(Group.objects.get(name=rol))
    return u


@pytest.fixture
def dra(db):
    return _usuario("dra", ODONTOLOGA)


@pytest.fixture
def cliente(client, dra):
    client.force_login(dra)
    return client


@pytest.fixture
def paciente(db):
    return Paciente.objects.create(nombres="José Cedeño", telefono="0991112233", fecha_nacimiento=datetime.date(1990, 1, 1),
                                   consentimiento_fecha=timezone.now())


def _en(fecha, hora="10:00"):
    return timezone.make_aware(datetime.datetime.combine(fecha, datetime.time.fromisoformat(hora)))


def _cita(paciente, servicio, inicio, estado=Cita.ATENDIDA):
    return Cita.objects.create(paciente=paciente, servicio=servicio, inicio=inicio, fin=inicio + datetime.timedelta(minutes=30),
                               duracion_minutos=30, estado=estado)


def _cobro(paciente, fecha, lineas, descuento="0"):
    subtotal = sum(Decimal(p) * n for _, n, p in lineas)
    c = Cobro.objects.create(paciente=paciente, subtotal=subtotal, subtotal_elegible=0, descuento=Decimal(descuento),
                             total=subtotal - Decimal(descuento))
    Cobro.objects.filter(pk=c.pk).update(fecha=fecha)
    for s, n, p in lineas:
        CobroLinea.objects.create(cobro=c, servicio=s, cantidad=n, precio_unitario=Decimal(p), elegible=s.elegible_descuento)
    return c


def _s(nombre):
    return Servicio.objects.get(nombre=nombre)


# --- Cierre de caja diario ---

def test_cierre_de_caja_del_dia(paciente):
    dia = datetime.date(ANIO, 3, 10)
    _cobro(paciente, _en(dia, "09:00"), [(_s("Consulta odontológica"), 1, "5"), (_s("Resina extensa"), 2, "25")], descuento="2.50")
    _cobro(paciente, _en(dia, "15:00"), [(_s("Resina simple"), 1, "15")])
    _cobro(paciente, _en(dia + datetime.timedelta(days=1)), [(_s("Resina simple"), 1, "15")])  # otro día: no cuenta
    caja = services.cierre_de_caja(dia)
    assert caja["cantidad"] == 2
    assert (caja["subtotal"], caja["descuentos"], caja["total"]) == (Decimal("70.00"), Decimal("2.50"), Decimal("67.50"))
    por_servicio = {fila["servicio"]: (fila["cantidad"], fila["importe"]) for fila in caja["por_servicio"]}
    assert por_servicio["Resina extensa"] == (2, Decimal("50.00")) and por_servicio["Resina simple"] == (1, Decimal("15.00"))


def test_cierre_de_caja_sin_cobros(db):
    caja = services.cierre_de_caja(datetime.date(ANIO, 3, 10))
    assert caja["cantidad"] == 0 and caja["total"] == Decimal("0.00")


def test_pantalla_de_cierre_de_caja(cliente, paciente):
    dia = datetime.date(ANIO, 3, 10)
    _cobro(paciente, _en(dia), [(_s("Resina simple"), 1, "15")])
    html = cliente.get(reverse("reportes:caja"), {"fecha": dia.isoformat()}).content.decode()
    assert "$15,00" in html and "José Cedeño" in html and "Imprimir" in html


def test_cierre_de_caja_con_fecha_mal_escrita_usa_hoy(cliente):
    r = cliente.get(reverse("reportes:caja"), {"fecha": "ayer"})
    assert r.status_code == 200 and r.context["fecha"] == timezone.localdate()


# --- Ingresos por mes ---

def test_ingresos_por_mes(paciente):
    _cobro(paciente, _en(datetime.date(ANIO, 1, 15)), [(_s("Resina simple"), 1, "15")])
    _cobro(paciente, _en(datetime.date(ANIO, 1, 31), "18:30"), [(_s("Resina extensa"), 1, "25")])
    _cobro(paciente, _en(datetime.date(ANIO, 3, 2)), [(_s("Consulta odontológica"), 1, "5")])
    _cobro(paciente, _en(datetime.date(ANIO + 1, 1, 2)), [(_s("Resina simple"), 1, "15")])  # otro año
    meses = services.ingresos_por_mes(ANIO)
    assert len(meses) == 12
    assert [m["total"] for m in meses[:3]] == [Decimal("40.00"), Decimal("0"), Decimal("5.00")]
    assert meses[0]["cobros"] == 2 and meses[0]["nombre"] == "Enero"


def test_ultimo_dia_del_mes_a_la_noche_cuenta_en_ese_mes(paciente):
    # 31/01 23:30 en Guayaquil ya es 01/02 en UTC: debe contar en enero
    _cobro(paciente, _en(datetime.date(ANIO, 1, 31), "23:30"), [(_s("Resina simple"), 1, "15")])
    meses = services.ingresos_por_mes(ANIO)
    assert meses[0]["total"] == Decimal("15.00") and meses[1]["total"] == 0


# --- Inasistencias ---

def test_inasistencias_por_mes_con_porcentaje(paciente):
    resina = _s("Resina simple")
    for dia, estado in [(3, Cita.ATENDIDA), (4, Cita.ATENDIDA), (5, Cita.ATENDIDA), (6, Cita.INASISTENCIA), (7, Cita.CANCELADA)]:
        _cita(paciente, resina, _en(datetime.date(ANIO, 2, dia)), estado)
    febrero = services.inasistencias_por_mes(ANIO)[1]
    assert (febrero["inasistencias"], febrero["atendidas"], febrero["porcentaje"]) == (1, 3, 25)  # 1 de 4 citas que debían ocurrir
    assert services.inasistencias_por_mes(ANIO)[0]["porcentaje"] is None  # sin citas no hay porcentaje


# --- Servicios más solicitados ---

def test_servicios_mas_solicitados(paciente):
    resina, limpieza, consulta = _s("Resina simple"), _s("Limpieza (profilaxis)"), _s("Consulta odontológica")
    hora = iter(range(8, 19))
    for servicio, estado in [(resina, Cita.ATENDIDA), (resina, Cita.INASISTENCIA), (resina, Cita.PROGRAMADA),
                             (limpieza, Cita.ATENDIDA), (limpieza, Cita.ATENDIDA), (consulta, Cita.CANCELADA), (consulta, Cita.CANCELADA)]:
        _cita(paciente, servicio, _en(datetime.date(ANIO, 5, 6), f"{next(hora):02d}:00"), estado)
    top = services.servicios_mas_solicitados(ANIO)
    assert [(f["servicio"], f["citas"]) for f in top] == [("Resina simple", 3), ("Limpieza (profilaxis)", 2)]  # canceladas no cuentan


def test_pantalla_de_resumen_anual(cliente, paciente):
    _cobro(paciente, _en(datetime.date(ANIO, 1, 15)), [(_s("Resina simple"), 1, "15")])
    _cita(paciente, _s("Resina simple"), _en(datetime.date(ANIO, 1, 15)))
    html = cliente.get(reverse("reportes:anual"), {"anio": ANIO}).content.decode()
    assert "Enero" in html and "Diciembre" in html and "$15,00" in html and "Resina simple" in html


def test_anio_mal_escrito_usa_el_actual(cliente):
    r = cliente.get(reverse("reportes:anual"), {"anio": "dos mil"})
    assert r.status_code == 200 and r.context["anio"] == timezone.localdate().year


# --- Acceso (RF-01) ---

@pytest.mark.parametrize("rol", [ADMINISTRADOR, None])
def test_solo_la_odontologa_ve_reportes(client, db, rol):
    client.force_login(_usuario("otro", rol))
    for nombre in ("reportes:caja", "reportes:anual"):
        assert client.get(reverse(nombre)).status_code == 403


def test_sin_sesion_redirige_al_login(client, db):
    assert client.get(reverse("reportes:caja")).status_code == 302


def test_reportes_en_el_menu_solo_de_la_odontologa(dra):
    assert {m["nombre"]: m for m in menu_para(dra)}["Reportes"]["url"] == reverse("reportes:caja")
    assert "Reportes" not in {m["nombre"] for m in menu_para(_usuario("soporte", ADMINISTRADOR))}