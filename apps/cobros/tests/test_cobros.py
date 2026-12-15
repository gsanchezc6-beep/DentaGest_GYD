"""RF-06 Cobros: efectivo, antes de la atención, sobre una cita programada, con precio sugerido del catálogo; un tratamiento
de varias sesiones se paga una vez y queda asociado a todas sus citas; una cita no se cobra dos veces; monto vacío o cero es
error; no se factura. RF-11 descuento del 5 % sobre el subtotal elegible si es >= 50 USD. RF-10 bitácora. RF-01 solo odontóloga."""
import datetime
from decimal import Decimal

import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from apps.agenda.models import Cita
from apps.bitacora.models import RegistroBitacora
from apps.cobros import services
from apps.cobros.models import Cobro
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA, menu_para
from apps.pacientes.models import Paciente
from apps.servicios.models import Servicio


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


def _paciente(nombre="José Cedeño", telefono="0991112233"):
    hoy = timezone.localdate()
    return Paciente.objects.create(nombres=nombre, telefono=telefono, fecha_nacimiento=hoy.replace(year=hoy.year - 30),
                                   consentimiento_fecha=timezone.now())


@pytest.fixture
def paciente(db):
    return _paciente()


def _s(nombre):
    return Servicio.objects.get(nombre=nombre)


def _lunes():
    d = timezone.localdate() + datetime.timedelta(days=7)
    return d - datetime.timedelta(days=d.weekday())


def _cita(paciente, servicio, dia=None, hora="10:00", estado=Cita.PROGRAMADA):
    inicio = timezone.make_aware(datetime.datetime.combine(dia or _lunes(), datetime.time.fromisoformat(hora)))
    return Cita.objects.create(paciente=paciente, servicio=servicio, inicio=inicio, fin=inicio + datetime.timedelta(minutes=30),
                               duracion_minutos=30, estado=estado)


@pytest.fixture
def cita(paciente):
    return _cita(paciente, _s("Consulta odontológica"))


def _datos(*lineas, sesiones=()):
    """lineas: (servicio, cantidad, precio o None)."""
    datos = {"lineas-TOTAL_FORMS": str(len(lineas)), "lineas-INITIAL_FORMS": "0", "lineas-MIN_NUM_FORMS": "1",
             "lineas-MAX_NUM_FORMS": "20"}
    for i, (servicio, cantidad, precio) in enumerate(lineas):
        datos[f"lineas-{i}-servicio"] = servicio.pk
        datos[f"lineas-{i}-cantidad"] = str(cantidad)
        if precio is not None:
            datos[f"lineas-{i}-precio"] = precio
    if sesiones:
        datos["sesiones"] = [c.pk for c in sesiones]
    return datos


# --- Cálculo del descuento (RF-11) ---

@pytest.mark.django_db
def test_ejemplo_del_requisito_consulta_y_dos_resinas_extensas():
    r = services.calcular([(_s("Consulta odontológica"), 1, Decimal("5")), (_s("Resina extensa"), 2, Decimal("25"))])
    assert r == {"subtotal": Decimal("55.00"), "elegible": Decimal("50.00"), "descuento": Decimal("2.50"), "total": Decimal("52.50")}


@pytest.mark.django_db
@pytest.mark.parametrize("precio, descuento", [
    ("49.99", "0.00"),   # justo debajo del mínimo
    ("50.00", "2.50"),   # el mínimo exacto sí aplica
    ("50.10", "2.51"),   # 2,505 se redondea hacia arriba
])
def test_limite_de_50_dolares_y_redondeo(precio, descuento):
    r = services.calcular([(_s("Resina extensa"), 1, Decimal(precio))])
    assert r["descuento"] == Decimal(descuento)
    assert r["total"] == Decimal(precio) - Decimal(descuento)


@pytest.mark.django_db
def test_no_elegibles_no_suman_para_el_descuento():
    # consulta, radiografía, prótesis (desde), ortodoncia (valoración): nada es elegible
    r = services.calcular([(_s("Consulta odontológica"), 1, Decimal("5")), (_s("Radiografía periapical"), 2, Decimal("8")),
                           (_s("Prótesis dental"), 1, Decimal("150")), (_s("Ortodoncia"), 1, Decimal("400"))])
    assert r["elegible"] == Decimal("0.00") and r["descuento"] == Decimal("0.00") and r["total"] == Decimal("571.00")


# --- Registrar un cobro (RF-06) ---

def test_cobrar_cita_con_el_ejemplo_del_requisito(cliente, cita):
    r = cliente.post(reverse("cobros:nuevo", args=[cita.pk]),
                     _datos((_s("Consulta odontológica"), 1, "5"), (_s("Resina extensa"), 2, "25")))
    assert r.status_code == 302
    cobro = Cobro.objects.get()
    assert (cobro.subtotal, cobro.descuento, cobro.total) == (Decimal("55.00"), Decimal("2.50"), Decimal("52.50"))
    assert cobro.paciente == cita.paciente and cobro.lineas.count() == 2
    cita.refresh_from_db()
    assert cita.cobro == cobro


def test_formulario_propone_el_servicio_y_precio_de_la_cita(cliente, paciente):
    cita = _cita(paciente, _s("Resina simple"))
    html = cliente.get(reverse("cobros:nuevo", args=[cita.pk])).content.decode()
    assert f'value="{cita.servicio.pk}" selected' in html and 'value="15.00"' in html
    assert 'data-tipo="fijo"' in html and 'data-elegible="1"' in html


def test_precio_fijo_se_toma_del_catalogo(cliente, cita):
    cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Resina simple"), 1, "1.00")))
    assert Cobro.objects.get().total == Decimal("15.00")


def test_precio_desde_no_puede_bajar_del_minimo(cliente, cita):
    r = cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Blanqueamiento"), 1, "70")))
    assert r.status_code == 200 and "mínimo" in r.content.decode() and not Cobro.objects.exists()
    cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Blanqueamiento"), 1, "95")))
    assert Cobro.objects.get().total == Decimal("95.00")


@pytest.mark.parametrize("precio", [None, "", "0", "-5"])
def test_por_valoracion_exige_monto_mayor_a_cero(cliente, cita, precio):
    r = cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Ortodoncia"), 1, precio)))
    assert r.status_code == 200 and not Cobro.objects.exists()


def test_por_valoracion_con_monto(cliente, cita):
    cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Ortodoncia"), 1, "300")))
    assert Cobro.objects.get().total == Decimal("300.00")


@pytest.mark.parametrize("cantidad", ["0", "-1", "", "abc"])
def test_cantidad_invalida(cliente, cita, cantidad):
    r = cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Resina simple"), cantidad, None)))
    assert r.status_code == 200 and not Cobro.objects.exists()


def test_sin_servicios_no_se_cobra(cliente, cita):
    r = cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos())
    assert r.status_code == 200 and not Cobro.objects.exists()


def test_servicio_inactivo_no_se_puede_cobrar(cliente, cita):
    resina = _s("Resina simple")
    resina.activo = False
    resina.save()
    r = cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((resina, 1, None)))
    assert r.status_code == 200 and not Cobro.objects.exists()


# --- Una cita no se cobra dos veces; solo citas programadas ---

def test_cita_no_se_cobra_dos_veces(cliente, cita):
    cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Resina simple"), 1, None)))
    assert cliente.get(reverse("cobros:nuevo", args=[cita.pk])).status_code == 302
    cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Resina simple"), 1, None)))
    assert Cobro.objects.count() == 1


def test_el_servicio_tambien_impide_cobrar_dos_veces(dra, cita):
    lineas = [(_s("Resina simple"), 1, Decimal("15"))]
    services.cobrar(cita, lineas, dra)
    with pytest.raises(services.CobroNoValido):
        services.cobrar(Cita.objects.get(pk=cita.pk), lineas, dra)


@pytest.mark.parametrize("estado", [Cita.ATENDIDA, Cita.CANCELADA, Cita.INASISTENCIA])
def test_solo_citas_programadas(cliente, paciente, estado):
    cita = _cita(paciente, _s("Resina simple"), estado=estado)
    assert cliente.get(reverse("cobros:nuevo", args=[cita.pk])).status_code == 302
    cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Resina simple"), 1, None)))
    assert not Cobro.objects.exists()


def test_atencion_sin_cita_tambien_se_cobra(cliente, paciente):
    cita = _cita(paciente, _s("Resina simple"), dia=timezone.localdate(), hora="08:30")
    cita.sin_cita = True
    cita.save()
    cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Resina simple"), 1, None)))
    assert Cobro.objects.get().citas.get() == cita


# --- Tratamiento de varias sesiones: se paga una vez al inicio ---

def test_varias_sesiones_un_solo_cobro(cliente, paciente):
    primera = _cita(paciente, _s("Blanqueamiento"))
    segunda = _cita(paciente, _s("Blanqueamiento"), dia=_lunes() + datetime.timedelta(days=7))
    tercera = _cita(paciente, _s("Blanqueamiento"), dia=_lunes() + datetime.timedelta(days=14))
    html = cliente.get(reverse("cobros:nuevo", args=[primera.pk])).content.decode()
    assert f'value="{segunda.pk}"' in html and f'value="{tercera.pk}"' in html
    cliente.post(reverse("cobros:nuevo", args=[primera.pk]), _datos((_s("Blanqueamiento"), 1, "120"), sesiones=[segunda, tercera]))
    cobro = Cobro.objects.get()
    assert set(cobro.citas.all()) == {primera, segunda, tercera}
    assert cliente.get(reverse("cobros:nuevo", args=[segunda.pk])).status_code == 302  # ya está pagada


def test_sesiones_solo_del_mismo_paciente_y_sin_cobrar(cliente, paciente):
    primera = _cita(paciente, _s("Blanqueamiento"))
    ajena = _cita(_paciente("Lucía Zambrano", "0987776655"), _s("Resina simple"), dia=_lunes() + datetime.timedelta(days=1))
    html = cliente.get(reverse("cobros:nuevo", args=[primera.pk])).content.decode()
    assert f'name="sesiones" value="{ajena.pk}"' not in html
    r = cliente.post(reverse("cobros:nuevo", args=[primera.pk]), _datos((_s("Blanqueamiento"), 1, "90"), sesiones=[ajena]))
    assert r.status_code == 200 and not Cobro.objects.exists()


# --- Lista de cobros del día, agenda e inicio ---

def test_lista_de_cobros_del_dia_con_total(cliente, dra, paciente):
    hoy = timezone.localdate()
    c1 = _cita(paciente, _s("Resina simple"), dia=hoy, hora="08:30")
    c2 = _cita(_paciente("Lucía Zambrano", "0987776655"), _s("Resina extensa"), dia=hoy, hora="09:00")
    services.cobrar(c1, [(_s("Resina simple"), 1, Decimal("15"))], dra)
    services.cobrar(c2, [(_s("Resina extensa"), 2, Decimal("25"))], dra)
    html = cliente.get(reverse("cobros:lista")).content.decode()
    assert "José Cedeño" in html and "Lucía Zambrano" in html
    assert "$62,50" in html  # 15 + (50 - 2,50)
    otro = cliente.get(reverse("cobros:lista"), {"fecha": (hoy - datetime.timedelta(days=1)).isoformat()}).content.decode()
    assert "José Cedeño" not in otro and "$0,00" in otro


def test_agenda_muestra_cobrar_o_pagado(cliente, dra, paciente):
    pendiente = _cita(paciente, _s("Resina simple"), hora="09:00")
    pagada = _cita(paciente, _s("Resina simple"), hora="10:00")
    services.cobrar(pagada, [(_s("Resina simple"), 1, Decimal("15"))], dra)
    html = cliente.get(reverse("agenda:dia"), {"fecha": _lunes().isoformat()}).content.decode()
    assert reverse("cobros:nuevo", args=[pendiente.pk]) in html
    assert reverse("cobros:nuevo", args=[pagada.pk]) not in html and "Pagado $15,00" in html


def test_inicio_muestra_ingresos_de_hoy(cliente, dra, paciente):
    c = _cita(paciente, _s("Resina extensa"), dia=timezone.localdate(), hora="08:30")
    services.cobrar(c, [(_s("Consulta odontológica"), 1, Decimal("5")), (_s("Resina extensa"), 2, Decimal("25"))], dra)
    assert "$52,50" in cliente.get(reverse("inicio")).content.decode()


# --- Bitácora (RF-10) y no facturación ---

def test_cobro_queda_en_la_bitacora(cliente, cita):
    cliente.post(reverse("cobros:nuevo", args=[cita.pk]),
                 _datos((_s("Consulta odontológica"), 1, "5"), (_s("Resina extensa"), 2, "25")))
    r = RegistroBitacora.objects.get(modulo="Cobros")
    assert r.accion == RegistroBitacora.CREAR and "52,50" in r.detalle and "2,50" in r.detalle


def test_los_cobros_no_se_editan_ni_borran(cliente):
    for nombre in ("cobros:editar", "cobros:eliminar", "cobros:factura"):
        with pytest.raises(NoReverseMatch):
            reverse(nombre, args=[1])


# --- Acceso (RF-01): ingresos solo para la odontóloga ---

def test_administrador_no_accede_a_cobros(client, cita):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    assert client.get(reverse("cobros:lista")).status_code == 403
    assert client.get(reverse("cobros:nuevo", args=[cita.pk])).status_code == 403
    assert client.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((_s("Resina simple"), 1, None))).status_code == 403
    assert not Cobro.objects.exists()


def test_sin_sesion_redirige_al_login(client, cita):
    assert client.get(reverse("cobros:lista")).status_code == 302


def test_cobros_en_el_menu_solo_de_la_odontologa(dra):
    menu = {m["nombre"]: m for m in menu_para(dra)}
    assert menu["Cobros"]["url"] == reverse("cobros:lista")
    assert "Cobros" not in {m["nombre"] for m in menu_para(_usuario("soporte", ADMINISTRADOR))}


def test_cobros_no_se_registran_en_el_admin():
    assert Cobro not in admin.site._registry

# --- Mensajes de error específicos (pedido del usuario 2026-12-15) ---

def test_cobro_duplicado_dice_cuando_y_por_cuanto(cliente, cita, dra):
    cobro = services.cobrar(cita, [(cita.servicio, 1, cita.servicio.precio)], dra)
    html = cliente.get(reverse("cobros:nuevo", args=[cita.pk]), follow=True).content.decode()
    cuando = timezone.localtime(cobro.fecha)
    assert f"Esta cita ya se cobró el {cuando:%d/%m/%Y} a las {cuando:%H:%M} por {services.dinero(cobro.total)}" in html


def test_cita_no_programada_dice_su_estado(cliente, paciente):
    cita = _cita(paciente, _s("Consulta odontológica"), estado=Cita.CANCELADA)
    html = cliente.get(reverse("cobros:nuevo", args=[cita.pk]), follow=True).content.decode()
    assert "Esta cita está cancelada; solo se cobran citas programadas." in html


def test_cobrar_sesion_ya_pagada_dice_cual(paciente, dra):
    s = _s("Consulta odontológica")
    primera, segunda = _cita(paciente, s, hora="10:00"), _cita(paciente, s, hora="11:00")
    services.cobrar(segunda, [(s, 1, s.precio)], dra)
    with pytest.raises(services.CobroNoValido, match=r"La cita del \d\d/\d\d/\d{4} 11:00 ya se cobró el"):
        services.cobrar(primera, [(s, 1, s.precio)], dra, [segunda])

def test_precio_menor_al_minimo_desde_dice_el_minimo(cliente, paciente):
    s = _s("Blanqueamiento")
    cita = _cita(paciente, s)
    r = cliente.post(reverse("cobros:nuevo", args=[cita.pk]), _datos((s, 1, "50.00")))
    assert "El precio mínimo de «Blanqueamiento» es $80,00" in r.content.decode()