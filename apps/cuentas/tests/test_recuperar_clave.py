"""RF-01/RNF-03: recuperación de contraseña sin registro público.
Respuesta genérica, token de un solo uso con vencimiento y límite de envíos por correo e IP."""
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.core.cache import cache
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

CORREO = "dra@consultorio.ec"


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def usuaria(db):
    return get_user_model().objects.create_user("dra", email=CORREO, password="Clave-Vieja-2026")


def pedir(client, correo=CORREO, ip="10.0.0.1"):
    return client.post(reverse("password_reset"), {"email": correo}, REMOTE_ADDR=ip)


# --- Sin registro público ---

def test_no_hay_registro_publico(client):
    from django.urls import NoReverseMatch
    for nombre in ("registro", "signup", "register"):
        with pytest.raises(NoReverseMatch):
            reverse(nombre)


@pytest.mark.django_db
def test_login_enlaza_a_recuperar_clave(client):
    assert reverse("password_reset") in client.get(reverse("login")).content.decode()


# --- Respuesta genérica ---

def test_correo_registrado_recibe_enlace(client, usuaria):
    r = pedir(client)
    assert r.status_code == 302 and r.url == reverse("password_reset_done")
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [CORREO]


@pytest.mark.django_db
def test_correo_no_registrado_misma_respuesta_sin_envio(client):
    r = pedir(client, "nadie@x.ec")
    assert r.status_code == 302 and r.url == reverse("password_reset_done")
    assert len(mail.outbox) == 0


@pytest.mark.django_db
def test_correo_mal_formado_no_envia(client):
    r = pedir(client, "no-es-correo")
    assert r.status_code == 200
    assert len(mail.outbox) == 0


# --- Límite de envíos ---

def test_limite_por_correo(client, usuaria):
    for i in range(settings.RECUPERACION_MAX_POR_CORREO + 2):
        r = pedir(client, ip=f"10.0.0.{i + 1}")  # IP distinta: solo cuenta el correo
        assert r.url == reverse("password_reset_done")  # respuesta igual aunque se bloquee
    assert len(mail.outbox) == settings.RECUPERACION_MAX_POR_CORREO


def test_limite_por_ip(client, usuaria):
    for i in range(settings.RECUPERACION_MAX_POR_IP + 2):
        pedir(client, correo=f"otro{i}@x.ec")  # correos distintos, misma IP
    r = pedir(client)  # el correo real ya no pasa desde esa IP
    assert r.url == reverse("password_reset_done")
    assert len(mail.outbox) == 0


def test_limite_por_correo_no_distingue_mayusculas(client, usuaria):
    for i in range(settings.RECUPERACION_MAX_POR_CORREO + 1):
        pedir(client, correo=CORREO.upper() if i % 2 else CORREO, ip=f"10.0.1.{i}")
    assert len(mail.outbox) == settings.RECUPERACION_MAX_POR_CORREO


# --- Token ---

def test_token_vence(settings):
    assert 0 < settings.PASSWORD_RESET_TIMEOUT <= 3600


def _url_confirmar(usuaria):
    uid = urlsafe_base64_encode(force_bytes(usuaria.pk))
    return reverse("password_reset_confirm", args=[uid, default_token_generator.make_token(usuaria)])


def test_token_cambia_clave_y_es_de_un_solo_uso(client, usuaria):
    url = _url_confirmar(usuaria)
    r = client.get(url, follow=True)  # Django redirige a la URL con token oculto en sesión
    nueva = "Nueva-Clave-Segura-77"
    r = client.post(r.redirect_chain[-1][0], {"new_password1": nueva, "new_password2": nueva})
    assert r.status_code == 302 and r.url == reverse("password_reset_complete")
    usuaria.refresh_from_db()
    assert usuaria.check_password(nueva)

    client.logout()
    r = client.get(url, follow=True)
    assert r.context["validlink"] is False


def test_token_invalido_rechazado(client, usuaria):
    uid = urlsafe_base64_encode(force_bytes(usuaria.pk))
    r = client.get(reverse("password_reset_confirm", args=[uid, "abc-123"]))
    assert r.context["validlink"] is False
