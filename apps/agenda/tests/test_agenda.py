"""RF-04 Agenda: crear, reprogramar y cancelar citas; vista diaria y semanal; horario configurable (propuesto lunes a sábado
8:30-19:00 sin 13:00-14:00); rechazo de superposiciones; atención sin cita; estados. RF-10 bitácora. RF-01 solo odontóloga."""
import datetime

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.agenda import services
from apps.agenda.models import Cita, HorarioDia
from apps.bitacora.models import RegistroBitacora
from apps.cuentas.roles import ADMINISTRADOR, ODONTOLOGA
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


@pytest.fixture
def paciente(db):
    hoy = timezone.localdate()
    return Paciente.objects.create(nombres="José Cedeño", telefono="0991112233",
                                   fecha_nacimiento=hoy.replace(year=hoy.year - 30), consentimiento_fecha=timezone.now())


@pytest.fixture
def resina(db):
    return Servicio.objects.get(nombre="Resina simple")  # 30 min en el catálogo


def _lunes():
    """Un lunes futuro (al menos una semana después de hoy)."""
    d = timezone.localdate() + datetime.timedelta(days=7)
    return d - datetime.timedelta(days=d.weekday())


def _en(fecha, hora):
    return timezone.make_aware(datetime.datetime.combine(fecha, datetime.time.fromisoformat(hora)))


def _datos(paciente, servicio, fecha=None, hora="10:00", **extra):
    datos = {"paciente": paciente.pk, "servicio": servicio.pk, "fecha": (fecha or _lunes()).isoformat(),
             "hora": hora, "duracion_minutos": str(servicio.duracion_minutos)}
    datos.update(extra)
    return datos


def _cita(paciente, servicio, inicio, minutos=30, estado=Cita.PROGRAMADA):
    return Cita.objects.create(paciente=paciente, servicio=servicio, inicio=inicio,
                               fin=inicio + datetime.timedelta(minutes=minutos), duracion_minutos=minutos, estado=estado)


# --- Horario configurable ---

@pytest.mark.django_db
def test_horario_inicial_propuesto():
    lunes = HorarioDia.objects.get(dia=0)
    assert (lunes.abierto, lunes.manana_inicio, lunes.manana_fin, lunes.tarde_inicio, lunes.tarde_fin) == (
        True, datetime.time(8, 30), datetime.time(13), datetime.time(14), datetime.time(19))
    assert HorarioDia.objects.filter(abierto=True).count() == 6
    assert not HorarioDia.objects.get(dia=6).abierto  # domingo cerrado


def test_editar_horario_cambia_lo_que_se_puede_agendar(cliente, paciente, resina):
    sabado = _lunes() + datetime.timedelta(days=5)
    datos = {}
    for h in HorarioDia.objects.all():
        datos.update({f"{h.dia}-abierto": "on" if h.abierto else "", f"{h.dia}-manana_inicio": "08:30", f"{h.dia}-manana_fin": "13:00",
                      f"{h.dia}-tarde_inicio": "14:00", f"{h.dia}-tarde_fin": "19:00"})
    datos.update({"5-tarde_inicio": "", "5-tarde_fin": ""})  # sábado solo en la mañana
    r = cliente.post(reverse("agenda:horario"), datos)
    assert r.status_code == 302
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, sabado, "15:00"))
    assert r.status_code == 200 and not Cita.objects.exists()


def test_horario_con_fin_antes_del_inicio_se_rechaza(cliente):
    datos = {}
    for h in HorarioDia.objects.all():
        datos.update({f"{h.dia}-abierto": "on" if h.abierto else "", f"{h.dia}-manana_inicio": "08:30", f"{h.dia}-manana_fin": "13:00",
                      f"{h.dia}-tarde_inicio": "14:00", f"{h.dia}-tarde_fin": "19:00"})
    datos["0-manana_fin"] = "08:00"
    r = cliente.post(reverse("agenda:horario"), datos)
    assert r.status_code == 200
    assert HorarioDia.objects.get(dia=0).manana_fin == datetime.time(13)


def test_administrador_puede_configurar_el_horario(client, db):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    assert client.get(reverse("agenda:horario")).status_code == 200


# --- Crear cita ---

def test_crear_cita_dentro_del_horario(cliente, paciente, resina):
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina))
    assert r.status_code == 302
    c = Cita.objects.get()
    assert c.inicio == _en(_lunes(), "10:00") and c.fin == _en(_lunes(), "10:30")
    assert c.estado == Cita.PROGRAMADA and not c.sin_cita


def test_la_duracion_puede_cambiarse_en_la_cita(cliente, paciente, resina):
    cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, duracion_minutos="45"))
    assert Cita.objects.get().fin == _en(_lunes(), "10:45")


def test_formulario_propone_la_duracion_del_servicio(cliente, resina):
    r = cliente.get(reverse("agenda:nueva"))
    assert f'data-duracion="{resina.duracion_minutos}"' in r.content.decode()


@pytest.mark.parametrize("dia, hora, minutos", [
    (0, "08:00", 30),   # antes de abrir
    (0, "13:15", 30),   # almuerzo
    (0, "12:45", 30),   # cruza el almuerzo
    (0, "18:45", 30),   # termina después de las 19:00
    (6, "10:00", 30),   # domingo
])
def test_fuera_del_horario_se_rechaza(cliente, paciente, resina, dia, hora, minutos):
    fecha = _lunes() + datetime.timedelta(days=dia)
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, fecha, hora, duracion_minutos=str(minutos)))
    assert r.status_code == 200 and "fuera del horario" in r.content.decode()
    assert not Cita.objects.exists()


def test_ultima_cita_que_termina_justo_al_cerrar(cliente, paciente, resina):
    assert cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, hora="18:30")).status_code == 302


def test_cita_superpuesta_se_rechaza_con_mensaje(cliente, paciente, resina):
    _cita(paciente, resina, _en(_lunes(), "10:00"))
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, hora="10:15"))
    assert r.status_code == 200 and "se cruza con la cita de" in r.content.decode()
    assert Cita.objects.count() == 1


def test_citas_seguidas_no_se_cruzan(cliente, paciente, resina):
    _cita(paciente, resina, _en(_lunes(), "10:00"))
    assert cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, hora="10:30")).status_code == 302
    assert cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, hora="09:30")).status_code == 302


@pytest.mark.parametrize("estado", [Cita.CANCELADA, Cita.INASISTENCIA])
def test_horario_de_cita_cancelada_o_inasistencia_queda_libre(cliente, paciente, resina, estado):
    _cita(paciente, resina, _en(_lunes(), "10:00"), estado=estado)
    assert cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, hora="10:00")).status_code == 302


def test_la_base_impide_superposiciones(paciente, resina):
    """Aunque dos personas guarden a la vez, PostgreSQL rechaza la segunda cita (restricción de exclusión)."""
    _cita(paciente, resina, _en(_lunes(), "10:00"))
    with pytest.raises(IntegrityError), transaction.atomic():
        _cita(paciente, resina, _en(_lunes(), "10:10"))


def test_no_se_agenda_en_el_pasado(cliente, paciente, resina):
    ayer = timezone.localdate() - datetime.timedelta(days=1)
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, ayer))
    assert r.status_code == 200 and not Cita.objects.exists()


def test_servicio_inactivo_no_se_puede_agendar(cliente, paciente, resina):
    resina.activo = False
    resina.save()
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina))
    assert "servicio" in r.context["form"].errors


@pytest.mark.parametrize("minutos", ["", "0", "4", "481"])
def test_duracion_valida(cliente, paciente, resina, minutos):
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, duracion_minutos=minutos))
    assert "duracion_minutos" in r.context["form"].errors


def test_nueva_cita_con_paciente_preseleccionado(cliente, paciente):
    html = cliente.get(reverse("agenda:nueva"), {"paciente": paciente.pk, "fecha": _lunes().isoformat(), "hora": "09:00"}).content.decode()
    assert f'value="{paciente.pk}" selected' in html and 'value="09:00"' in html


# --- Reprogramar y estados ---

def test_reprogramar_cita(cliente, paciente, resina):
    c = _cita(paciente, resina, _en(_lunes(), "10:00"))
    r = cliente.post(reverse("agenda:editar", args=[c.pk]), _datos(paciente, resina, hora="11:00"))
    assert r.status_code == 302
    c.refresh_from_db()
    assert c.inicio == _en(_lunes(), "11:00")


def test_reprogramar_sobre_otra_cita_se_rechaza(cliente, paciente, resina):
    _cita(paciente, resina, _en(_lunes(), "11:00"))
    c = _cita(paciente, resina, _en(_lunes(), "10:00"))
    r = cliente.post(reverse("agenda:editar", args=[c.pk]), _datos(paciente, resina, hora="11:00"))
    assert r.status_code == 200
    c.refresh_from_db()
    assert c.inicio == _en(_lunes(), "10:00")


def test_reprogramar_en_su_mismo_horario_no_choca_consigo_misma(cliente, paciente, resina):
    c = _cita(paciente, resina, _en(_lunes(), "10:00"))
    r = cliente.post(reverse("agenda:editar", args=[c.pk]), _datos(paciente, resina, hora="10:15"))
    assert r.status_code == 302


@pytest.mark.parametrize("estado", [Cita.ATENDIDA, Cita.CANCELADA, Cita.INASISTENCIA])
def test_cambiar_estado_de_una_cita_programada(cliente, paciente, resina, estado):
    c = _cita(paciente, resina, _en(_lunes(), "10:00"))
    cliente.post(reverse("agenda:estado", args=[c.pk]), {"estado": estado})
    c.refresh_from_db()
    assert c.estado == estado


def test_cancelada_no_puede_marcarse_atendida(cliente, paciente, resina):
    c = _cita(paciente, resina, _en(_lunes(), "10:00"), estado=Cita.CANCELADA)
    cliente.post(reverse("agenda:estado", args=[c.pk]), {"estado": Cita.ATENDIDA})
    c.refresh_from_db()
    assert c.estado == Cita.CANCELADA


def test_cancelada_no_se_reprograma(cliente, paciente, resina):
    c = _cita(paciente, resina, _en(_lunes(), "10:00"), estado=Cita.CANCELADA)
    assert cliente.get(reverse("agenda:editar", args=[c.pk])).status_code == 302
    cliente.post(reverse("agenda:editar", args=[c.pk]), _datos(paciente, resina, hora="11:00"))
    c.refresh_from_db()
    assert c.inicio == _en(_lunes(), "10:00")


def test_inasistencia_se_reprograma_y_vuelve_a_programada(cliente, paciente, resina):
    c = _cita(paciente, resina, _en(_lunes(), "10:00"), estado=Cita.INASISTENCIA)
    cliente.post(reverse("agenda:editar", args=[c.pk]), _datos(paciente, resina, hora="15:00"))
    c.refresh_from_db()
    assert c.estado == Cita.PROGRAMADA and c.inicio == _en(_lunes(), "15:00")


def test_estado_solo_por_post(cliente, paciente, resina):
    c = _cita(paciente, resina, _en(_lunes(), "10:00"))
    assert cliente.get(reverse("agenda:estado", args=[c.pk])).status_code == 405


# --- Atención sin cita ---

def test_atencion_sin_cita_en_horario_libre(paciente, resina, dra):
    ahora = _en(_lunes(), "10:07")
    c = services.atender_sin_cita(paciente, resina, dra, ahora=ahora)
    assert c.sin_cita and c.inicio == ahora and c.estado == Cita.PROGRAMADA


def test_atencion_sin_cita_fuera_de_horario_se_rechaza(paciente, resina, dra):
    with pytest.raises(services.CitaNoValida):
        services.atender_sin_cita(paciente, resina, dra, ahora=_en(_lunes(), "13:20"))


def test_atencion_sin_cita_si_hay_otra_cita_se_rechaza(paciente, resina, dra):
    _cita(paciente, resina, _en(_lunes(), "10:00"))
    with pytest.raises(services.CitaNoValida):
        services.atender_sin_cita(paciente, resina, dra, ahora=_en(_lunes(), "10:10"))


def test_boton_atender_sin_cita(cliente, paciente, resina, monkeypatch):
    monkeypatch.setattr(services, "ahora", lambda: _en(_lunes(), "16:00"))
    r = cliente.post(reverse("agenda:sin_cita"), {"paciente": paciente.pk, "servicio": resina.pk})
    assert r.status_code == 302 and Cita.objects.get().sin_cita


# --- Vistas diaria y semanal ---

def test_vista_diaria_muestra_solo_ese_dia(cliente, paciente, resina):
    _cita(paciente, resina, _en(_lunes(), "10:00"))
    otro = Paciente.objects.create(nombres="Lucía Zambrano", telefono="0911111111", fecha_nacimiento=datetime.date(1990, 1, 1),
                                   consentimiento_fecha=timezone.now())
    _cita(otro, resina, _en(_lunes() + datetime.timedelta(days=1), "10:00"))
    html = cliente.get(reverse("agenda:dia"), {"fecha": _lunes().isoformat()}).content.decode()
    lista = html.split('class="list-unstyled mb-0 dg-citas"')[1].split("</ul>")[0]  # solo la lista de citas
    assert "José Cedeño" in lista and "Lucía Zambrano" not in lista and "10:00" in lista


def test_vista_semanal_de_lunes_a_sabado(cliente, paciente, resina):
    _cita(paciente, resina, _en(_lunes() + datetime.timedelta(days=3), "15:00"))
    html = cliente.get(reverse("agenda:semana"), {"fecha": (_lunes() + datetime.timedelta(days=2)).isoformat()}).content.decode()
    assert "José Cedeño" in html
    for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"):
        assert dia in html
    assert "Domingo" not in html


def test_fecha_invalida_en_la_vista_usa_hoy(cliente):
    assert cliente.get(reverse("agenda:dia"), {"fecha": "no-es-fecha"}).status_code == 200


def test_agenda_en_el_menu_y_nueva_cita_en_inicio(cliente):
    html = cliente.get(reverse("inicio")).content.decode()
    assert reverse("agenda:dia") in html and reverse("agenda:nueva") in html


def test_inicio_muestra_las_citas_de_hoy(cliente, paciente, resina):
    hoy = timezone.localdate()
    _cita(paciente, resina, _en(hoy, "23:00"))
    assert "José Cedeño" in cliente.get(reverse("inicio")).content.decode()


# --- Bitácora (RF-10) ---

def test_crear_reprogramar_y_cancelar_quedan_en_la_bitacora(cliente, paciente, resina):
    cliente.post(reverse("agenda:nueva"), _datos(paciente, resina))
    c = Cita.objects.get()
    cliente.post(reverse("agenda:editar", args=[c.pk]), _datos(paciente, resina, hora="11:00"))
    cliente.post(reverse("agenda:estado", args=[c.pk]), {"estado": Cita.CANCELADA})
    registros = list(RegistroBitacora.objects.filter(modulo="Agenda").order_by("id"))
    assert [r.accion for r in registros] == ["crear", "modificar", "modificar"]
    assert "10:00 → " in registros[1].detalle and "11:00" in registros[1].detalle
    assert "Cancelada" in registros[2].detalle


# --- Acceso (RF-01) ---

def test_administrador_no_accede_a_la_agenda(client, db):
    client.force_login(_usuario("soporte", ADMINISTRADOR))
    for nombre in ("agenda:dia", "agenda:semana", "agenda:nueva"):
        assert client.get(reverse(nombre)).status_code == 403


def test_sin_sesion_redirige_al_login(client, db):
    r = client.get(reverse("agenda:dia"))
    assert r.status_code == 302 and reverse("login") in r.url


# --- Listas con búsqueda: con muchos pacientes no se desliza (pedido de la odontóloga, 2026-12-15) ---

def test_listas_de_paciente_y_servicio_tienen_busqueda(cliente):
    for url in (reverse("agenda:nueva"), reverse("agenda:dia")):
        html = cliente.get(url).content.decode()
        assert html.count("data-buscable") >= 2, url
    assert "js/buscador.js" in html

# --- Mensajes de error específicos y accionables (pedido del usuario 2026-12-15) ---

def _dm(fecha):
    return f"{fecha:%d/%m}"


def test_cruce_dice_con_que_cita_choca_y_el_proximo_horario_libre(cliente, paciente, resina):
    _cita(paciente, resina, _en(_lunes(), "10:00"))
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, hora="10:15"))
    html = r.content.decode()
    assert "José Cedeño" in html and "de 10:00 a 10:30" in html and "Resina simple" in html
    assert f"El próximo horario libre de 30 min es el lunes {_dm(_lunes())} a las 10:30" in html


def test_proximo_libre_salta_citas_seguidas(db, paciente, resina):
    _cita(paciente, resina, _en(_lunes(), "10:00"))
    _cita(paciente, resina, _en(_lunes(), "10:30"))
    assert services.proximo_libre(_en(_lunes(), "10:15"), 30) == _en(_lunes(), "11:00")


def test_proximo_libre_salta_el_almuerzo(db, paciente, resina):
    _cita(paciente, resina, _en(_lunes(), "12:30"))
    assert services.proximo_libre(_en(_lunes(), "12:45"), 30) == _en(_lunes(), "14:00")


def test_proximo_libre_pasa_al_dia_siguiente_y_salta_el_domingo(db, paciente, resina):
    sabado = _lunes() + datetime.timedelta(days=5)
    _cita(paciente, resina, _en(sabado, "18:30"))
    assert services.proximo_libre(_en(sabado, "18:45"), 30) == _en(sabado + datetime.timedelta(days=2), "08:30")


def test_proximo_libre_no_cuenta_canceladas(db, paciente, resina):
    _cita(paciente, resina, _en(_lunes(), "10:00"), estado=Cita.CANCELADA)
    assert services.proximo_libre(_en(_lunes(), "10:00"), 30) == _en(_lunes(), "10:00")


def test_proximo_libre_ignora_la_cita_que_se_reprograma(db, paciente, resina):
    propia = _cita(paciente, resina, _en(_lunes(), "10:00"))
    assert services.proximo_libre(_en(_lunes(), "10:00"), 30, excluir_pk=propia.pk) == _en(_lunes(), "10:00")


def test_sin_horario_libre_en_14_dias_lo_dice(cliente, paciente, resina):
    HorarioDia.objects.update(abierto=False)
    HorarioDia.objects.filter(dia=0).update(abierto=True)
    for semana in range(3):
        _cita(paciente, resina, _en(_lunes() + datetime.timedelta(weeks=semana), "08:30"), minutos=270)
        _cita(paciente, resina, _en(_lunes() + datetime.timedelta(weeks=semana), "14:00"), minutos=300)
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, hora="10:00"))
    assert "No hay un horario libre de 30 min en los próximos 14 días" in r.content.decode()


def test_reprogramar_sobre_otra_cita_dice_con_cual_choca(cliente, paciente, resina):
    otra = Paciente.objects.create(nombres="Ana Vera", telefono="0998887776", fecha_nacimiento=paciente.fecha_nacimiento,
                                   consentimiento_fecha=timezone.now())
    _cita(otra, resina, _en(_lunes(), "11:00"))
    cita = _cita(paciente, resina, _en(_lunes(), "09:00"))
    r = cliente.post(reverse("agenda:editar", args=[cita.pk]), _datos(paciente, resina, hora="11:00"))
    html = r.content.decode()
    assert "Ana Vera" in html and "de 11:00 a 11:30" in html and "a las 11:30" in html


def test_fuera_de_horario_muestra_el_horario_de_ese_dia(cliente, paciente, resina):
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, hora="12:45"))
    html = r.content.decode()
    assert f"el lunes {_dm(_lunes())} se atiende de 08:30 a 13:00 y de 14:00 a 19:00" in html
    assert "una cita de 30 min debe caber completa" in html


def test_dia_cerrado_lo_dice(cliente, paciente, resina):
    domingo = _lunes() + datetime.timedelta(days=6)
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, fecha=domingo, hora="10:00"))
    assert f"el domingo {_dm(domingo)} no se atiende. Elige otro día." in r.content.decode()


def test_hora_pasada_dice_la_hora_actual(cliente, paciente, resina):
    ayer = timezone.localdate() - datetime.timedelta(days=1)
    r = cliente.post(reverse("agenda:nueva"), _datos(paciente, resina, fecha=ayer, hora="10:00"))
    assert f"ya pasó (hoy es {timezone.localdate():%d/%m/%Y}" in r.content.decode()


def test_cita_no_reprogramable_dice_su_estado(cliente, paciente, resina):
    cita = _cita(paciente, resina, _en(_lunes(), "10:00"), estado=Cita.ATENDIDA)
    r = cliente.get(reverse("agenda:editar", args=[cita.pk]), follow=True)
    assert "Esta cita está atendida; solo se reprograman citas programadas o con inasistencia." in r.content.decode()


def test_cambio_de_estado_no_permitido_dice_cual(cliente, paciente, resina):
    cita = _cita(paciente, resina, _en(_lunes(), "10:00"), estado=Cita.ATENDIDA)
    r = cliente.post(reverse("agenda:estado", args=[cita.pk]), {"estado": Cita.CANCELADA}, follow=True)
    assert "Una cita atendida no puede pasar a «cancelada»" in r.content.decode()

# --- Horario propuesto y pacientes recientes (pedido del usuario 2026-12-15) ---

def test_nueva_cita_propone_el_proximo_horario_libre(cliente, paciente, resina, monkeypatch):
    monkeypatch.setattr(services, "ahora", lambda: _en(_lunes(), "10:07"))
    _cita(paciente, resina, _en(_lunes(), "10:15"))
    form = cliente.get(reverse("agenda:nueva")).context["form"]
    assert form["fecha"].value() == _lunes() and form["hora"].value() == datetime.time(10, 45)
    assert "Horario libre propuesto" in cliente.get(reverse("agenda:nueva")).content.decode()


def test_nueva_cita_en_un_dia_elegido_propone_su_primer_horario_libre(cliente, paciente, resina, monkeypatch):
    monkeypatch.setattr(services, "ahora", lambda: _en(_lunes() - datetime.timedelta(days=3), "10:00"))
    _cita(paciente, resina, _en(_lunes(), "08:30"))
    form = cliente.get(reverse("agenda:nueva"), {"fecha": _lunes().isoformat()}).context["form"]
    assert form["hora"].value() == datetime.time(9, 0)


def test_la_hora_que_viene_en_el_enlace_se_respeta(cliente, paciente, resina):
    form = cliente.get(reverse("agenda:nueva"), {"fecha": _lunes().isoformat(), "hora": "16:00"}).context["form"]
    assert form["hora"].value() == "16:00"


def test_buscador_de_pacientes_marca_los_recientes_y_muestra_el_telefono(cliente, resina):
    hoy = timezone.localdate()
    pacientes = [Paciente.objects.create(nombres=f"Paciente {i:02d}", telefono=f"09911122{i:02d}",
                                         fecha_nacimiento=hoy.replace(year=hoy.year - 30), consentimiento_fecha=timezone.now())
                 for i in range(12)]
    _cita(pacientes[3], resina, _en(_lunes(), "10:00"))
    html = cliente.get(reverse("agenda:nueva")).content.decode()
    assert html.count("data-reciente=") == 8
    assert f'value="{pacientes[3].pk}" data-detalle="0991112203" data-reciente="0"' in html