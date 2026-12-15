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
| RF-10 Bitácora con usuario, fecha y hora, módulo y acción | `apps/bitacora` (`RegistroBitacora`, `services.registrar`) | `test_registrar_guarda_usuario_fecha_modulo_y_accion`, `test_accion_invalida_se_rechaza`, `test_borrar_usuario_no_toca_la_bitacora` |
| RF-10 Nadie puede modificarla ni eliminarla | `save`/`delete`/QuerySet bloqueados, trigger en PostgreSQL (migración `0002_solo_insercion`), admin solo lectura, sin permisos de cambio | `test_no_se_puede_modificar`, `test_no_se_puede_eliminar`, `test_no_se_puede_modificar_ni_borrar_en_lote`, `test_la_base_rechaza_update_y_delete_directos`, `test_sin_permisos_de_agregar_cambiar_o_borrar`, `test_admin_bitacora_solo_lectura` |
| RF-10 Registra cambios de roles y permisos | `apps/bitacora/signals.py`, `UsuarioActualMiddleware` | `test_registra_asignacion_y_retiro_de_rol`, `test_registra_permiso_directo`, `test_registra_permisos_de_un_rol` |
| RF-10 La consultan la odontóloga y quien tenga «ver bitácora» | `bitacora.views.lista`, `services.puede_ver`, menú por permiso | `test_odontologa_ve_la_bitacora`, `test_administrador_sin_permiso_no_la_ve`, `test_administrador_con_permiso_la_ve`, `test_sin_sesion_redirige_al_login`, `test_filtra_por_modulo`, `test_fecha_mal_escrita_no_rompe_la_consulta`, `test_bitacora_en_menu_solo_con_permiso` |
| RF-01/LOPDP Admin sin datos clínicos; enlace solo para superusuarios | `cuentas/admin.py`, `app_base.html` | `test_admin_sin_modelos_clinicos`, `test_enlace_admin_solo_para_superusuario` |
| RNF-01 Barra lateral plegable en escritorio | `app_base.html` (`localStorage`) | `test_un_solo_boton_de_menu_para_escritorio_y_movil`, `test_nombre_del_modulo_en_la_barra_superior` + revisión manual |
| RNF-01 /admin siempre en tema claro, con la marca y «Volver a DentaGest» | `templates/admin/`, `admin_dentagest.css` | `test_admin_tema_claro_y_volver_a_dentagest` |
| RF-02 Registrar paciente con nombres, teléfono 09XXXXXXXX y fecha de nacimiento; correo opcional | `apps/pacientes` (`Paciente`, `PacienteForm`, `services.guardar`) | `test_registrar_paciente_adulto`, `test_campos_obligatorios`, `test_correo_es_opcional_pero_valido`, `test_telefono_debe_ser_09_y_10_digitos`, `test_telefono_acepta_espacios_y_los_quita`, `test_fecha_de_nacimiento_no_puede_ser_futura` |
| RF-02 Menor de 18: representante obligatorio (nombres, parentesco, teléfono) | `services.edad`/`es_menor`, `PacienteForm.clean` | `test_edad_en_anios_cumplidos`, `test_menor_de_edad_es_quien_no_cumple_18`, `test_menor_sin_representante_se_rechaza`, `test_menor_con_representante_se_registra`, `test_quien_cumple_18_hoy_no_necesita_representante`, `test_un_dia_antes_de_cumplir_18_si_necesita_representante`, `test_adulto_no_guarda_datos_de_representante` |
| RF-02 Editar y buscar (sin tildes, por nombre o teléfono) | `pacientes.views`, extensión `unaccent` | `test_editar_paciente`, `test_editar_paciente_inexistente_da_404`, `test_buscar_por_nombre_sin_tildes_ni_mayusculas`, `test_buscar_por_telefono`, `test_lista_sin_resultados_muestra_mensaje`, `test_nombre_se_escapa_en_la_lista` |
| RNF-03 Consentimiento del paciente registrado con fecha | `Paciente.consentimiento_fecha` | `test_sin_consentimiento_no_se_registra`, `test_editar_conserva_la_fecha_del_consentimiento` |
| RF-10 Crear y modificar pacientes queda en la bitácora, sin datos personales | `services.guardar` | `test_registrar_y_editar_quedan_en_la_bitacora`, `test_bitacora_no_guarda_los_datos_personales`, `test_guardar_sin_cambios_no_llena_la_bitacora` |
| RF-01 Pacientes solo para la odontóloga (ni Administrador ni superusuario) | `services.puede_gestionar` | `test_sin_sesion_redirige_al_login`, `test_administrador_no_accede_a_pacientes`, `test_superusuario_administrador_tampoco_accede`, `test_pacientes_en_el_menu_solo_de_la_odontologa`, `test_paciente_no_se_registra_en_el_admin` |
| RNF-01 Admin legible (contraste ≥ 4,5:1) y permisos en español | `admin_dentagest.css`, `cuentas.apps.permisos_en_espanol` | `test_permisos_en_espanol` + revisión de contraste en navegador |

Pruebas de pacientes en `apps/pacientes/tests/test_pacientes.py`.
Pruebas de bitácora en `apps/bitacora/tests/test_bitacora.py`.
Pruebas de inicio en `apps/cuentas/tests/test_inicio.py` y de esquema en `apps/cuentas/tests/test_esquema.py`.
Pruebas de recuperación en `apps/cuentas/tests/test_recuperar_clave.py`.

Pendiente en RF-01: asignación de permisos (el Administrador no concede permisos clínicos ni de ingresos) y acceso temporal de 24 h; se harán cuando existan esos módulos y la bitácora.
