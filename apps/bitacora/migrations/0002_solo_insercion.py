"""RF-10: la base de datos rechaza UPDATE, DELETE y TRUNCATE sobre la bitácora, aunque se salte Django."""
from django.db import migrations

SQL = """
CREATE OR REPLACE FUNCTION bitacora_solo_insercion() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'La bitácora es de solo inserción (RF-10): % no permitido', TG_OP
    USING ERRCODE = 'insufficient_privilege';
END $$;

CREATE TRIGGER bitacora_sin_cambios
  BEFORE UPDATE OR DELETE ON bitacora_registrobitacora
  FOR EACH ROW EXECUTE FUNCTION bitacora_solo_insercion();

CREATE TRIGGER bitacora_sin_vaciado
  BEFORE TRUNCATE ON bitacora_registrobitacora
  FOR EACH STATEMENT EXECUTE FUNCTION bitacora_solo_insercion();
"""

REVERTIR = """
DROP TRIGGER IF EXISTS bitacora_sin_vaciado ON bitacora_registrobitacora;
DROP TRIGGER IF EXISTS bitacora_sin_cambios ON bitacora_registrobitacora;
DROP FUNCTION IF EXISTS bitacora_solo_insercion();
"""


class Migration(migrations.Migration):
    dependencies = [("bitacora", "0001_initial")]
    operations = [migrations.RunSQL(SQL, REVERTIR)]
