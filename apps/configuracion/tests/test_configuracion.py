"""Configuración de la marca (datos maestros): nombre de la aplicación, logo y paleta elegida entre opciones fijas.
Solo la administración (rol Administrador o superusuario). Los cambios quedan en la bitácora (RF-10)."""
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.bitacora.models import RegistroBitacora
from apps.configuracion.models import PALETAS, Configuracion
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA, menu_para

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'


def _usuario(nombre, *roles):
    u = get_user_model().objects.create_user(nombre, password="Clave-Segura-2026")
    for rol in roles:
        u.groups.add(Group.objects.get(name=rol))
    return u


@pytest.fixture
def admin_cliente(client, db):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    return client


def _datos(**cambios):
    datos = {"nombre": "Sonrisa Feliz", "paleta": "azul"}
    datos.update(cambios)
    return {k: v for k, v in datos.items() if v is not None}


# --- Valores por omisión ---

def test_por_omision_dentagest_con_paleta_menta_y_logo_original(client, db):
    html = client.get(reverse("login")).content.decode()
    assert "<title>Iniciar sesión · DentaGest</title>" in html
    assert "img/logo-completo.png" in html and "--dg-menta-oscuro: #17806d" in html


# --- Cambiar nombre y paleta ---

def test_administrador_cambia_nombre_y_paleta(admin_cliente):
    r = admin_cliente.post(reverse("configuracion:editar"), _datos())
    assert r.status_code == 302
    c = Configuracion.obtener()
    assert c.nombre == "Sonrisa Feliz" and c.paleta == "azul"
    html = admin_cliente.get(reverse("inicio")).content.decode()
    assert "Inicio · Sonrisa Feliz" in html and "Sonrisa Feliz</span>" in html
    assert f"--dg-menta-oscuro: {PALETAS['azul']['menta-oscuro']}" in html


def test_la_marca_se_ve_tambien_en_el_inicio_de_sesion(admin_cliente, client):
    admin_cliente.post(reverse("configuracion:editar"), _datos())
    admin_cliente.logout()
    html = client.get(reverse("login")).content.decode()
    assert "Iniciar sesión · Sonrisa Feliz" in html and f"--dg-azul: {PALETAS['azul']['azul']}" in html


def test_solo_paletas_de_la_lista(admin_cliente):
    r = admin_cliente.post(reverse("configuracion:editar"), _datos(paleta="#ff00ff"))
    assert r.status_code == 200 and Configuracion.obtener().paleta == "menta"
    assert "Elige una de las paletas de la lista." in r.content.decode()


@pytest.mark.parametrize("nombre, mensaje", [("", "Escribe el nombre de la aplicación."),
                                             ("x" * 41, "Máximo 40 caracteres")])
def test_nombre_obligatorio_y_corto(admin_cliente, nombre, mensaje):
    r = admin_cliente.post(reverse("configuracion:editar"), _datos(nombre=nombre))
    assert mensaje in r.content.decode() and Configuracion.obtener().nombre == "DentaGest"


def test_nombre_sin_espacios_de_mas(admin_cliente):
    admin_cliente.post(reverse("configuracion:editar"), _datos(nombre="  Clínica   Dental  "))
    assert Configuracion.obtener().nombre == "Clínica Dental"


def test_nombre_se_escapa_en_html(admin_cliente):
    admin_cliente.post(reverse("configuracion:editar"), _datos(nombre="<b>Hola</b>"))
    html = admin_cliente.get(reverse("inicio")).content.decode()
    assert "<b>Hola</b>" not in html and "&lt;b&gt;Hola&lt;/b&gt;" in html


@pytest.mark.parametrize("clave", list(PALETAS))
def test_cada_paleta_tiene_contraste_suficiente(clave):
    """WCAG AA: texto blanco sobre el color primario y texto marino sobre el fondo claro, al menos 4,5:1."""
    def luz(hexa):
        canales = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canales]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    def contraste(a, b):
        la, lb = sorted((luz(a), luz(b)), reverse=True)
        return (la + 0.05) / (lb + 0.05)

    p = PALETAS[clave]
    assert contraste("#ffffff", p["menta-oscuro"]) >= 4.5
    assert contraste("#ffffff", p["azul"]) >= 4.5
    assert contraste(p["marino"], p["menta-claro"]) >= 4.5


# --- Logo ---

def test_subir_logo_png_y_se_usa_en_toda_la_app(admin_cliente):
    admin_cliente.post(reverse("configuracion:editar"), {**_datos(), "logo": SimpleUploadedFile("logo.png", PNG, "image/png")})
    c = Configuracion.obtener()
    assert bytes(c.logo) == PNG and c.logo_tipo == "image/png"
    r = admin_cliente.get(reverse("configuracion:logo"))
    assert r.status_code == 200 and r["Content-Type"] == "image/png" and r.content == PNG
    assert r["X-Content-Type-Options"] == "nosniff"
    html = admin_cliente.get(reverse("inicio")).content.decode()
    assert reverse("configuracion:logo") in html and "img/logo-icono.png" not in html


def test_logo_jpg_tambien(admin_cliente):
    admin_cliente.post(reverse("configuracion:editar"), {**_datos(), "logo": SimpleUploadedFile("logo.jpg", JPG, "image/jpeg")})
    assert Configuracion.obtener().logo_tipo == "image/jpeg"


@pytest.mark.parametrize("nombre, contenido, mensaje", [
    ("logo.svg", SVG, "Usa una imagen PNG, JPG o WebP"),
    ("logo.png", b"no es una imagen", "Usa una imagen PNG, JPG o WebP"),
    ("logo.png", PNG + b"\x00" * 512 * 1024, "y el máximo es 512 KB"),
])
def test_logo_no_valido_se_rechaza_con_motivo(admin_cliente, nombre, contenido, mensaje):
    r = admin_cliente.post(reverse("configuracion:editar"), {**_datos(), "logo": SimpleUploadedFile(nombre, contenido)})
    assert mensaje in r.content.decode() and not Configuracion.obtener().logo


def test_quitar_logo_vuelve_al_original(admin_cliente):
    admin_cliente.post(reverse("configuracion:editar"), {**_datos(), "logo": SimpleUploadedFile("logo.png", PNG)})
    admin_cliente.post(reverse("configuracion:editar"), _datos(quitar_logo="on"))
    assert not Configuracion.obtener().logo
    assert admin_cliente.get(reverse("configuracion:logo")).status_code == 404


def test_guardar_sin_subir_logo_conserva_el_actual(admin_cliente):
    admin_cliente.post(reverse("configuracion:editar"), {**_datos(), "logo": SimpleUploadedFile("logo.png", PNG)})
    admin_cliente.post(reverse("configuracion:editar"), _datos(nombre="Otro nombre"))
    assert bytes(Configuracion.obtener().logo) == PNG


# --- Acceso: solo la administración ---

def test_odontologa_sola_no_entra(client, db):
    client.force_login(_usuario("dra", ODONTOLOGA))
    assert client.get(reverse("configuracion:editar")).status_code == 403


def test_odontologa_que_tambien_es_administradora_si_entra(client, db):
    client.force_login(_usuario("vodruk", ODONTOLOGA, ADMINISTRADOR))
    assert client.get(reverse("configuracion:editar")).status_code == 200


def test_sin_rol_no_entra_y_sin_sesion_va_al_login(client, db):
    assert client.get(reverse("configuracion:editar")).status_code == 302
    client.force_login(_usuario("nadie"))
    assert client.get(reverse("configuracion:editar")).status_code == 403


def test_menu_solo_para_la_administracion(db):
    nombres = lambda u: [m["nombre"] for m in menu_para(u)]  # noqa: E731
    assert "Configuración" in nombres(_usuario("soporte", ADMINISTRADOR))
    assert "Configuración" in nombres(_usuario("vodruk", ODONTOLOGA, ADMINISTRADOR))
    assert "Configuración" not in nombres(_usuario("dra", ODONTOLOGA))
    assert "Configuración" not in nombres(_usuario("nadie"))


# --- Bitácora (RF-10) ---

def test_cambios_quedan_en_la_bitacora(admin_cliente):
    admin_cliente.post(reverse("configuracion:editar"), {**_datos(), "logo": SimpleUploadedFile("logo.png", PNG)})
    r = RegistroBitacora.objects.get(modulo="Configuración")
    assert r.accion == RegistroBitacora.MODIFICAR
    assert "Nombre: DentaGest → Sonrisa Feliz" in r.detalle and "Paleta: Menta → Azul clínico" in r.detalle and "Logo cambiado" in r.detalle


def test_guardar_sin_cambios_no_ensucia_la_bitacora(admin_cliente):
    admin_cliente.post(reverse("configuracion:editar"), _datos(nombre="DentaGest", paleta="menta"))
    assert not RegistroBitacora.objects.filter(modulo="Configuración").exists()

# --- Vista previa (pedido del usuario: al hacer clic se previsualiza, se aplica al guardar) ---

def test_cada_paleta_trae_sus_colores_para_la_vista_previa(admin_cliente):
    html = admin_cliente.get(reverse("configuracion:editar")).content.decode()
    for clave, p in PALETAS.items():
        assert f'value="{clave}"' in html
        assert f'data-menta-oscuro="{p["menta-oscuro"]}"' in html and f'data-menta-claro="{p["menta-claro"]}"' in html
    assert 'src="/static/js/vista_previa_paleta.js' in html
    assert "Vista previa: guarda para aplicarla" in html


def test_previsualizar_no_guarda_nada(admin_cliente):
    admin_cliente.get(reverse("configuracion:editar"))
    assert Configuracion.obtener().paleta == "menta"

def test_si_no_se_guarda_la_vista_previa_recuerda_la_paleta_guardada(admin_cliente):
    r = admin_cliente.post(reverse("configuracion:editar"), _datos(nombre="", paleta="coral"))
    html = r.content.decode()
    assert 'data-guardada="menta"' in html and 'value="coral" checked' in html