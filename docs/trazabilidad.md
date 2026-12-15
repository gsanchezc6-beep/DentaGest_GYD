# Matriz de trazabilidad

| Requisito | Implementación | Pruebas (`apps/cuentas/tests/test_login.py`) |
|---|---|---|
| RF-01 Acceso con usuario y contraseña (P-01) | `config/urls.py` (`login`, `logout`), `templates/cuentas/login.html` | `test_pagina_login_se_muestra`, `test_login_valido_redirige_al_inicio`, `test_login_con_clave_incorrecta_muestra_error`, `test_login_con_usuario_inexistente_falla`, `test_login_con_campos_vacios_falla`, `test_usuario_inactivo_no_puede_entrar`, `test_cerrar_sesion` |
| RF-01 Roles fijos Odontóloga y Administrador | `apps/cuentas/roles.py`, migración `0002_roles_iniciales` | `test_existen_solo_los_dos_roles_fijos`, `test_es_odontologa` |
| RF-01 Usuario personalizado | `apps/cuentas/models.py` (`Usuario`), `AUTH_USER_MODEL` | `test_usuario_personalizado` |
| RNF-03 Solo con sesión iniciada | `apps/cuentas/views.py` (`@login_required`) | `test_inicio_exige_sesion`, `test_inicio_con_sesion` |
| RNF-03 Contraseñas con hash | Hasher PBKDF2 de Django | `test_contrasena_guardada_con_hash` |
| RNF-03 Cierre a los 15 min de inactividad | `SESSION_COOKIE_AGE = 900`, `SESSION_SAVE_EVERY_REQUEST` | `test_sesion_expira_a_los_15_min_de_inactividad` |
| RNF-03 HTTPS | `DJANGO_HTTPS=True` activa redirección y cookies seguras | Pendiente (se verifica en el despliegue) |
| RF-04 / zona horaria | `TIME_ZONE = "America/Guayaquil"`, `USE_TZ` | `test_zona_horaria` |
| RF-01 Sin registro público | `config/urls.py` (no hay ruta de registro) | `test_no_hay_registro_publico` |
| RF-01/RNF-03 Recuperar contraseña: respuesta genérica | `RecuperarClaveView` | `test_login_enlaza_a_recuperar_clave`, `test_correo_registrado_recibe_enlace`, `test_correo_no_registrado_misma_respuesta_sin_envio`, `test_correo_mal_formado_no_envia` |
| RNF-03 Límite de envíos por correo e IP | `RecuperarClaveView.form_valid`, `RECUPERACION_MAX_POR_CORREO/IP` | `test_limite_por_correo`, `test_limite_por_ip`, `test_limite_por_correo_no_distingue_mayusculas` |
| RNF-03 Token de un solo uso con vencimiento | `PASSWORD_RESET_TIMEOUT = 3600`, `PasswordResetConfirmView` | `test_token_vence`, `test_token_cambia_clave_y_es_de_un_solo_uso`, `test_token_invalido_rechazado` |
| RF-01 Menú por rol: el Administrador no ve pacientes, agenda, cobros, reportes ni bitácora | `roles.MODULOS`, `menu_para`, `templates/app_base.html` | `test_menu_odontologa_tiene_todo`, `test_menu_administrador_sin_modulos_clinicos_ni_ingresos`, `test_menu_sin_rol_solo_inicio`, `test_inicio_administrador_no_ve_datos_clinicos`, `test_inicio_sin_rol_avisa` |
| P-02 Historia clínica solo desde la ficha del paciente | `roles.MODULOS` (no está en el menú) | `test_historia_clinica_no_esta_en_el_menu` |
| RF-05 / P-02 Inicio con citas de hoy y recordatorios de mañana | `views.inicio`, `templates/cuentas/inicio.html` (vacío hasta tener agenda) | `test_inicio_odontologa`, `test_modulos_no_implementados_marcados_proximamente`, `test_inicio_muestra_fecha_en_espanol` |
| RNF-01 Menú usable en teléfono | Barra lateral `offcanvas-lg` | `test_barra_lateral_y_menu_movil` + revisión manual a 375 px |
| RNF-03 Base con rol sin privilegios y esquema propio | `DATABASES.OPTIONS`, `apps/cuentas/apps.py` | `test_tablas_en_esquema_propio`, `test_conexion_no_es_superusuario` |

Pruebas de inicio en `apps/cuentas/tests/test_inicio.py` y de esquema en `apps/cuentas/tests/test_esquema.py`.
Pruebas de recuperación en `apps/cuentas/tests/test_recuperar_clave.py`.

Pendiente en RF-01: asignación de permisos (el Administrador no concede permisos clínicos ni de ingresos) y acceso temporal de 24 h; se harán cuando existan esos módulos y la bitácora.
