"""Decisión 2026-12-15: todas las tablas viven en el esquema propio, no en public."""
import pytest
from django.conf import settings
from django.db import connection


@pytest.mark.django_db
def test_tablas_en_esquema_propio():
    with connection.cursor() as c:
        c.execute("SELECT current_schema()")
        assert c.fetchone()[0] == settings.DB_SCHEMA == "dentagest"
        c.execute("SELECT count(*) FROM pg_tables WHERE schemaname = 'public'")
        assert c.fetchone()[0] == 0
        c.execute("SELECT schemaname FROM pg_tables WHERE tablename = 'cuentas_usuario'")
        assert c.fetchone()[0] == "dentagest"


@pytest.mark.django_db
def test_conexion_no_es_superusuario():
    with connection.cursor() as c:
        c.execute("SELECT current_user, rolsuper FROM pg_roles WHERE rolname = current_user")
        usuario, es_super = c.fetchone()
    assert not es_super, f"{usuario} no debería ser superusuario"


def test_nombre_de_esquema_peligroso_no_arranca(monkeypatch):
    """DB_SCHEMA va dentro de SQL: un valor con comillas o espacios se rechaza antes de conectar."""
    import importlib

    import config.settings as ajustes

    monkeypatch.setenv("DB_SCHEMA", 'x"; DROP SCHEMA public CASCADE; --')
    with pytest.raises(Exception, match="DB_SCHEMA debe ser un nombre simple"):
        importlib.reload(ajustes)
    monkeypatch.setenv("DB_SCHEMA", "dentagest")
    importlib.reload(ajustes)
