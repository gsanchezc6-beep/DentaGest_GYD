"""RF-03 Servicios: crear, editar y desactivar (no borrar); tipos de precio fijo, desde y por valoración; duración referencial.
Catálogo inicial confirmado por el consultorio; la elegibilidad para descuento es un campo del servicio (RF-11)."""
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from apps.bitacora.models import RegistroBitacora
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA
from apps.servicios.models import Servicio


def _usuario(nombre, rol=None, **extra):
    u = get_user_model().objects.create_user(nombre, password="Clave-Segura-2026", **extra)
    if rol:
        u.groups.add(Group.objects.get(name=rol))
    return u


@pytest.fixture
def cliente(client, db):
    client.force_login(_usuario("dra", ODONTOLOGA))
    return client


def _datos(**cambios):
    datos = {"nombre": "Carilla de resina", "tipo_precio": Servicio.FIJO, "precio": "30.00",
             "duracion_minutos": "45", "elegible_descuento": "on"}
    datos.update(cambios)
    return {k: v for k, v in datos.items() if v is not None}


# --- Catálogo inicial (migración de datos) ---

@pytest.mark.django_db
def test_catalogo_inicial_completo():
    assert Servicio.objects.count() == 15
    assert Servicio.objects.filter(activo=True).count() == 15


@pytest.mark.django_db
@pytest.mark.parametrize("nombre, tipo, precio, elegible", [
    ("Consulta odontológica", "fijo", Decimal("5.00"), False),
    ("Curación dental sencilla", "fijo", Decimal("8.00"), True),
    ("Resina simple", "fijo", Decimal("15.00"), True),
    ("Resina de dos caras", "fijo", Decimal("20.00"), True),
    ("Resina extensa", "fijo", Decimal("25.00"), True),
    ("Limpieza (profilaxis)", "fijo", Decimal("15.00"), True),
    ("Aplicación de flúor", "fijo", Decimal("8.00"), True),
    ("Sellante por pieza", "fijo", Decimal("8.00"), True),
    ("Extracción sencilla", "fijo", Decimal("15.00"), True),
    ("Extracción con mayor dificultad", "desde", Decimal("25.00"), False),
    ("Radiografía periapical", "fijo", Decimal("8.00"), False),
    ("Urgencia odontológica", "desde", Decimal("10.00"), False),
    ("Blanqueamiento", "desde", Decimal("80.00"), False),
    ("Prótesis dental", "desde", Decimal("120.00"), False),
    ("Ortodoncia", "valoracion", None, False),
])
def test_catalogo_inicial_precios_y_elegibilidad(nombre, tipo, precio, elegible):
    s = Servicio.objects.get(nombre=nombre)
    assert (s.tipo_precio, s.precio, s.elegible_descuento) == (tipo, precio, elegible)
    assert s.duracion_minutos > 0


@pytest.mark.django_db
def test_ningun_servicio_desde_es_elegible():
    """RF-11: los servicios con precio «desde» no son elegibles."""
    assert not Servicio.objects.filter(tipo_precio=Servicio.DESDE, elegible_descuento=True).exists()


# --- Crear ---

def test_crear_servicio_fijo(cliente):
    r = cliente.post(reverse("servicios:nuevo"), _datos())
    assert r.status_code == 302
    s = Servicio.objects.get(nombre="Carilla de resina")
    assert (s.precio, s.duracion_minutos, s.elegible_descuento, s.activo) == (Decimal("30.00"), 45, True, True)


def test_crear_servicio_desde_guarda_el_minimo(cliente):
    cliente.post(reverse("servicios:nuevo"), _datos(tipo_precio=Servicio.DESDE, precio="40", elegible_descuento=None))
    assert Servicio.objects.get(nombre="Carilla de resina").precio == Decimal("40.00")


def test_servicio_por_valoracion_no_lleva_precio(cliente):
    cliente.post(reverse("servicios:nuevo"), _datos(tipo_precio=Servicio.VALORACION, precio="99"))
    assert Servicio.objects.get(nombre="Carilla de resina").precio is None


@pytest.mark.parametrize("tipo", [Servicio.FIJO, Servicio.DESDE])
@pytest.mark.parametrize("precio", ["", "0", "-5"])
def test_fijo_y_desde_exigen_precio_mayor_a_cero(cliente, tipo, precio):
    r = cliente.post(reverse("servicios:nuevo"), _datos(tipo_precio=tipo, precio=precio))
    assert "precio" in r.context["form"].errors
    assert not Servicio.objects.filter(nombre="Carilla de resina").exists()


def test_precio_con_mas_de_dos_decimales_se_rechaza(cliente):
    r = cliente.post(reverse("servicios:nuevo"), _datos(precio="10.555"))
    assert "precio" in r.context["form"].errors


def test_desde_no_puede_ser_elegible(cliente):
    r = cliente.post(reverse("servicios:nuevo"), _datos(tipo_precio=Servicio.DESDE, elegible_descuento="on"))
    assert "elegible_descuento" in r.context["form"].errors


@pytest.mark.parametrize("duracion", ["", "0", "4", "481", "abc"])
def test_duracion_entre_5_y_480_minutos(cliente, duracion):
    r = cliente.post(reverse("servicios:nuevo"), _datos(duracion_minutos=duracion))
    assert "duracion_minutos" in r.context["form"].errors


def test_nombre_obligatorio(cliente):
    r = cliente.post(reverse("servicios:nuevo"), _datos(nombre=""))
    assert "nombre" in r.context["form"].errors


def test_nombre_repetido_sin_importar_mayusculas(cliente):
    r = cliente.post(reverse("servicios:nuevo"), _datos(nombre="resina SIMPLE"))
    assert "nombre" in r.context["form"].errors


# --- Editar ---

def test_editar_precio(cliente):
    s = Servicio.objects.get(nombre="Resina simple")
    cliente.post(reverse("servicios:editar", args=[s.pk]), _datos(nombre="Resina simple", precio="16"))
    s.refresh_from_db()
    assert s.precio == Decimal("16.00")


def test_editar_conservando_su_propio_nombre(cliente):
    s = Servicio.objects.get(nombre="Resina simple")
    r = cliente.post(reverse("servicios:editar", args=[s.pk]), _datos(nombre="Resina simple"))
    assert r.status_code == 302


# --- Desactivar (no borrar) ---

def test_desactivar_y_reactivar(cliente):
    s = Servicio.objects.get(nombre="Blanqueamiento")
    cliente.post(reverse("servicios:estado", args=[s.pk]))
    s.refresh_from_db()
    assert not s.activo
    cliente.post(reverse("servicios:estado", args=[s.pk]))
    s.refresh_from_db()
    assert s.activo


def test_cambiar_estado_solo_por_post(cliente):
    s = Servicio.objects.get(nombre="Blanqueamiento")
    assert cliente.get(reverse("servicios:estado", args=[s.pk])).status_code == 405


def test_no_hay_ruta_para_borrar():
    from django.urls import NoReverseMatch
    with pytest.raises(NoReverseMatch):
        reverse("servicios:eliminar", args=[1])


def test_lista_separa_activos_e_inactivos(cliente):
    Servicio.objects.filter(nombre="Ortodoncia").update(activo=False)
    activos = cliente.get(reverse("servicios:lista")).content.decode()
    inactivos = cliente.get(reverse("servicios:lista"), {"estado": "inactivos"}).content.decode()
    assert "Ortodoncia" not in activos and "Resina simple" in activos
    assert "Ortodoncia" in inactivos and "Resina simple" not in inactivos


def test_lista_muestra_tipo_de_precio(cliente):
    html = cliente.get(reverse("servicios:lista")).content.decode()
    assert "desde $80,00" in html and "Por valoración" in html and "$5,00" in html


# --- Bitácora (RF-10) ---

def test_crear_editar_y_desactivar_quedan_en_la_bitacora(cliente):
    cliente.post(reverse("servicios:nuevo"), _datos())
    s = Servicio.objects.get(nombre="Carilla de resina")
    cliente.post(reverse("servicios:editar", args=[s.pk]), _datos(precio="35"))
    cliente.post(reverse("servicios:estado", args=[s.pk]))
    registros = list(RegistroBitacora.objects.filter(modulo="Servicios").order_by("id"))
    assert [r.accion for r in registros] == ["crear", "modificar", "modificar"]
    assert "30.00 → 35.00" in registros[1].detalle
    assert "Desactivado" in registros[2].detalle


def test_guardar_sin_cambios_no_llena_la_bitacora(cliente):
    s = Servicio.objects.get(nombre="Resina simple")
    cliente.post(reverse("servicios:editar", args=[s.pk]), _datos(
        nombre=s.nombre, precio="15.00", duracion_minutos=str(s.duracion_minutos)))
    assert not RegistroBitacora.objects.filter(modulo="Servicios").exists()


# --- Acceso (RF-01: configuración para odontóloga y administrador) ---

def test_administrador_gestiona_servicios(client, db):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    assert client.get(reverse("servicios:lista")).status_code == 200
    assert client.post(reverse("servicios:nuevo"), _datos()).status_code == 302


def test_sin_rol_no_accede(client, db):
    client.force_login(_usuario("sinrol"))
    assert client.get(reverse("servicios:lista")).status_code == 403


def test_sin_sesion_redirige_al_login(client, db):
    r = client.get(reverse("servicios:lista"))
    assert r.status_code == 302 and reverse("login") in r.url


def test_servicios_en_el_menu(cliente):
    assert reverse("servicios:lista") in cliente.get(reverse("inicio")).content.decode()


# --- Editar desde la lista y cambiar de servicio al editar (pedido de la odontóloga, 2026-12-15) ---

def test_cada_servicio_tiene_boton_editar(cliente):
    html = cliente.get(reverse("servicios:lista")).content.decode()
    for s in Servicio.objects.filter(activo=True):
        assert f'href="{reverse("servicios:editar", args=[s.pk])}"' in html
    assert html.count(">Editar<") == Servicio.objects.filter(activo=True).count()


def test_al_editar_se_puede_elegir_otro_servicio(cliente):
    resina = Servicio.objects.get(nombre="Resina simple")
    html = cliente.get(reverse("servicios:editar", args=[resina.pk])).content.decode()
    assert 'id="dg-cambiar-servicio"' in html and "data-buscable" in html
    for s in Servicio.objects.all():  # todos, también los inactivos
        assert f'value="{reverse("servicios:editar", args=[s.pk])}"' in html
    assert f'value="{reverse("servicios:editar", args=[resina.pk])}" selected' in html

def test_al_editar_el_precio_se_muestra_con_punto_decimal(cliente):
    """Un <input type="number"> no acepta «80,00»: el precio debe ir como 80.00 o el campo aparece vacío (hallazgo del barrido)."""
    blanqueamiento = Servicio.objects.get(nombre="Blanqueamiento")
    html = cliente.get(reverse("servicios:editar", args=[blanqueamiento.pk])).content.decode()
    assert 'name="precio" id="id_precio" value="80.00"' in html

def test_lista_de_servicios_en_grilla_con_contador(cliente):
    html = cliente.get(reverse("servicios:lista")).content.decode()
    assert "dg-grid" in html and 'data-label="Precio"' in html and "Mostrando 1–15 de 15 servicios" in html


def test_radios_del_tipo_de_precio_con_estilo_del_sistema(cliente):
    html = cliente.get(reverse("servicios:nuevo")).content.decode()
    assert html.count('class="form-check-input"') >= 3  # sin la clase quedan pegados a su etiqueta

# --- Mensajes de error específicos (pedido del usuario 2026-12-15) ---

def test_nombre_repetido_dice_cual(cliente):
    r = cliente.post(reverse("servicios:nuevo"), _datos(nombre="resina SIMPLE"))
    assert "Ya existe el servicio «Resina simple»." in r.content.decode()


def test_nombre_repetido_de_un_servicio_desactivado_dice_como_recuperarlo(cliente):
    Servicio.objects.filter(nombre="Resina simple").update(activo=False)
    r = cliente.post(reverse("servicios:nuevo"), _datos(nombre="Resina simple"))
    assert "«Resina simple» está desactivado: reactívalo desde la pestaña Inactivos." in r.content.decode()


def test_precio_desde_dice_que_es_el_minimo(cliente):
    r = cliente.post(reverse("servicios:nuevo"), _datos(tipo_precio=Servicio.DESDE, precio="0", elegible_descuento=None))
    assert "Escribe el precio mínimo desde el que se cobra (mayor a 0)" in r.content.decode()