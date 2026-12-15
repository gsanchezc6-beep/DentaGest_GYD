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

# --- Pacientes frecuentes, filtros y formatos (pedido 2026-12-15) ---

def _otro(nombre, nacimiento=datetime.date(1985, 5, 5)):
    return Paciente.objects.create(nombres=nombre, telefono="+593991112299", fecha_nacimiento=nacimiento, consentimiento_fecha=timezone.now())


@pytest.fixture
def historial(paciente):
    """José: 3 atendidas en el año (frecuente), 1 inasistencia y una atención antigua. Ana: 1 atendida, nueva. Luis: solo faltó."""
    ana, luis = _otro("Ana Vera"), _otro("Luis Mora")
    resina, consulta = _s("Resina simple"), _s("Consulta odontológica")
    _cita(paciente, consulta, _en(datetime.date(ANIO - 1, 6, 1)))  # antes del período: José no es nuevo
    for mes in (2, 5, 9):
        _cita(paciente, resina, _en(datetime.date(ANIO, mes, 10)))
    _cita(paciente, resina, _en(datetime.date(ANIO, 11, 3)), estado=Cita.INASISTENCIA)
    _cita(ana, consulta, _en(datetime.date(ANIO, 7, 7)))
    _cita(luis, consulta, _en(datetime.date(ANIO, 8, 8)), estado=Cita.INASISTENCIA)
    _cobro(paciente, _en(datetime.date(ANIO, 2, 10)), [(resina, 1, "15")])
    _cobro(paciente, _en(datetime.date(ANIO, 5, 10)), [(resina, 2, "15")])
    _cobro(ana, _en(datetime.date(ANIO, 7, 7)), [(consulta, 1, "5")])
    return paciente, ana, luis


PERIODO = (datetime.date(ANIO, 1, 1), datetime.date(ANIO, 12, 31))


def test_pacientes_frecuentes_ordena_por_visitas_y_calcula_lo_pagado(historial):
    jose, ana, _ = historial
    r = services.pacientes_frecuentes(*PERIODO)
    assert [(f["paciente"].nombres, f["visitas"], f["inasistencias"], f["pagado"]) for f in r["filas"]] == [
        ("José Cedeño", 3, 1, Decimal("45.00")), ("Ana Vera", 1, 0, Decimal("5.00"))]
    assert r["filas"][0]["segmento"] == "Frecuente" and not r["filas"][0]["nuevo"]
    assert r["filas"][1]["nuevo"] and r["filas"][1]["ultima"].date() == datetime.date(ANIO, 7, 7)


def test_indicadores_de_pacientes(historial):
    r = services.pacientes_frecuentes(*PERIODO)
    assert (r["atendidos"], r["nuevos"], r["recurrentes"], r["retorno"]) == (2, 1, 1, 50)
    assert r["pagado"] == Decimal("50.00") and r["promedio"] == Decimal("25.00")


def test_filtro_por_servicio_y_minimo_de_visitas(historial):
    assert [f["paciente"].nombres for f in services.pacientes_frecuentes(*PERIODO, servicio=_s("Consulta odontológica"))["filas"]] == ["Ana Vera"]
    assert [f["paciente"].nombres for f in services.pacientes_frecuentes(*PERIODO, minimo=2)["filas"]] == ["José Cedeño"]


def test_filtro_por_fechas(historial):
    r = services.pacientes_frecuentes(datetime.date(ANIO, 5, 1), datetime.date(ANIO, 7, 31))
    assert [(f["paciente"].nombres, f["visitas"]) for f in r["filas"]] == [("José Cedeño", 1), ("Ana Vera", 1)]


def test_vista_pacientes_con_filtros_y_mensajes(cliente, historial):
    url = reverse("reportes:pacientes")
    html = cliente.get(url, {"desde": f"{ANIO}-01-01", "hasta": f"{ANIO}-12-31"}).content.decode()
    assert "José Cedeño" in html and "Frecuente" in html and "Nuevo" in html and "50 %" in html
    r = cliente.get(url, {"desde": f"{ANIO}-12-31", "hasta": f"{ANIO}-01-01"})
    assert "La fecha «desde» es posterior a «hasta»" in r.content.decode()


def test_cada_reporte_se_descarga_en_csv(cliente, historial):
    r = cliente.get(reverse("reportes:pacientes"), {"desde": f"{ANIO}-01-01", "hasta": f"{ANIO}-12-31", "formato": "csv"})
    assert r["Content-Type"].startswith("text/csv") and "pacientes" in r["Content-Disposition"]
    texto = r.content.decode("utf-8-sig")
    assert texto.splitlines()[0].startswith("Paciente;Teléfono;Visitas") and "José Cedeño;" in texto and "45.00" in texto
    caja = cliente.get(reverse("reportes:caja"), {"fecha": f"{ANIO}-02-10", "formato": "csv"}).content.decode("utf-8-sig")
    assert caja.splitlines()[0].startswith("Hora;Paciente;Servicios") and "Resina simple" in caja
    anual = cliente.get(reverse("reportes:anual"), {"anio": ANIO, "formato": "csv"}).content.decode("utf-8-sig")
    assert anual.splitlines()[0] == "Mes;Cobros;Ingresos;Atendidas;Inasistencias;% no asistió" and len(anual.splitlines()) == 13


def test_csv_neutraliza_formulas(cliente, historial):
    _otro("=HYPERLINK(1)")
    _cita(Paciente.objects.get(nombres="=HYPERLINK(1)"), _s("Resina simple"), _en(datetime.date(ANIO, 3, 3)))
    texto = cliente.get(reverse("reportes:pacientes"), {"desde": f"{ANIO}-01-01", "hasta": f"{ANIO}-12-31", "formato": "csv"}).content.decode("utf-8-sig")
    assert "'=HYPERLINK(1)" in texto


def test_formato_de_impresion_lleva_membrete(cliente, historial):
    for url, datos in (("reportes:caja", {}), ("reportes:anual", {"anio": ANIO}), ("reportes:pacientes", {})):
        html = cliente.get(reverse(url), datos).content.decode()
        assert "dg-membrete" in html and "Generado el" in html and "Descargar CSV" in html


def test_resumen_anual_compara_con_el_anio_anterior(cliente, historial):
    jose = historial[0]
    _cobro(jose, _en(datetime.date(ANIO - 1, 3, 3)), [(_s("Resina simple"), 1, "25")])
    r = cliente.get(reverse("reportes:anual"), {"anio": ANIO})
    assert r.context["variacion"] == 100 and r.context["ticket"] == Decimal("16.67")
    assert "+100 % frente a" in r.content.decode()


def test_reporte_de_pacientes_es_solo_de_la_odontologa(client, db):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    assert client.get(reverse("reportes:pacientes")).status_code == 403
