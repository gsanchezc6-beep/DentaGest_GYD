# Requisitos de DentaGest

Fuente: contexto del proyecto acordado con el equipo. Lo no confirmado por el consultorio se marca como pendiente.

## Requisitos funcionales (versión revisada, vigente)
- **RF-01 Acceso y roles.** Usuario y contraseña. Dos roles fijos:
  - *Odontóloga*: dueña, acceso a todo.
  - *Administrador* (equipo de desarrollo): configuración (usuarios, servicios, horarios, promociones), crea roles y asigna permisos. **No** accede a pacientes, citas, ingresos ni historia clínica, y no puede conceder esos permisos.
  - Solo la odontóloga concede permisos de ingresos e historia clínica. Puede dar al soporte un **acceso temporal que vence a las 24 h** y queda en la bitácora.
  - Otros perfiles (recepción, auditoría) serán roles configurables cuando se necesiten. No existe el rol "asistente".
- **RF-02 Pacientes.** Registrar, editar y buscar. Obligatorios: nombres, teléfono (formato `09XXXXXXXX`, 10 dígitos) y fecha de nacimiento; correo opcional. Si es menor de 18 años (calculado con la fecha de nacimiento), es obligatorio el representante: nombres, parentesco y teléfono.
- **RF-03 Servicios.** Crear, editar y desactivar (no borrar) servicios con nombre, tipo de precio y duración referencial. Tipos de precio: *fijo*, *desde* (mínimo editable al cobrar) y *por valoración* (sin precio en catálogo). La duración se propone al agendar y puede cambiarse en cada cita.
- **RF-04 Agenda.** Crear, reprogramar y cancelar citas en vista diaria y semanal. Horario propuesto: lunes a sábado de 8:30 a 19:00, **excepto 13:00 a 14:00** (almuerzo). El horario exacto no está confirmado por la odontóloga, así que debe ser **configurable**, no fijo en el código. Rechazar con mensaje toda cita superpuesta. Permitir atención sin cita en un horario libre. Estados: programada, atendida, cancelada, inasistencia; una inasistencia puede reprogramarse.
- **RF-05 Recordatorios.** La pantalla de inicio muestra las citas de hoy y las de mañana. Cada cita de mañana tiene un botón que abre WhatsApp con mensaje prellenado (paciente, fecha, hora), un enlace al historial del paciente y un estado *enviado/pendiente*. Si el paciente tiene correo, se envía un correo automático el día anterior.
- **RF-06 Cobros.** Pago en **efectivo**, **antes** de la atención, sobre una cita *programada*, con precio sugerido del catálogo. Un tratamiento de varias sesiones se paga una vez, al inicio, y queda asociado a todas sus citas. Una cita no puede cobrarse dos veces. Monto vacío o cero: error. El sistema **no factura**.
- **RF-07 Historial.** Una vista con todas las citas y pagos del paciente en orden cronológico, accesible desde el recordatorio.
- **RF-08 Reportes.** Cierre de caja diario, ingresos por mes, número de inasistencias y servicios más solicitados. Solo la odontóloga ve ingresos.
- **RF-09 Historia clínica básica.** Antecedentes médicos, alergias, medicación actual, cuestionario sí/no (hipertensión, diabetes, embarazo, problemas de coagulación, alergia a medicamentos) y notas fechadas por atención. Solo la odontóloga. Sin odontograma. La odontóloga pidió "datos básicos" sin detallar; estos campos los propuso el equipo.
- **RF-10 Bitácora.** Registrar cada creación, modificación o eliminación de citas, pacientes, cobros y servicios, cada cambio de roles o permisos y cada acceso temporal, con usuario, fecha y hora, módulo y acción. La consultan la odontóloga y quien tenga el permiso *ver bitácora*. **Nadie** puede modificarla ni eliminarla (solo inserción).
- **RF-11 Descuento.** Al cobrar una visita, sumar los tratamientos elegibles; si el subtotal es **≥ 50 USD** y se paga completo en esa visita, aplicar **5 %** sobre ese subtotal. No elegibles: consulta, radiografías, prótesis, laboratorio, ortodoncia y servicios con precio *desde*. No se acumula con promociones (que tienen fecha de inicio, fin y condiciones).
  - Ejemplo de prueba: consulta (5) + dos resinas extensas (25 + 25) → subtotal elegible 50, descuento 2,50, total **52,50**.

## Requisitos no funcionales
- **RNF-01** Sin desplazamiento horizontal entre 360 y 1920 px, en Chrome y Edge actuales.
- **RNF-02** Python 3.12, Django 5.2 LTS, PostgreSQL.
- **RNF-03** Datos clínicos sensibles (LOPDP Ecuador): solo con sesión iniciada, HTTPS, contraseñas con hash, **cierre de sesión a los 15 min de inactividad**, respaldo diario de la base y registro del consentimiento del paciente.
- **RNF-04** Un usuario nuevo completa cada registro (cita, cobro o paciente) en **menos de 3 minutos** sin ayuda.
- **RNF-05** Recordatorios sin costo.
- **RNF-06** Servidor en la nube con base central, usable desde computador y teléfono.

## Catálogo inicial de servicios (USD, confirmado por el consultorio)
| Servicio | Precio | Tipo | ¿Elegible para descuento? |
|---|---|---|---|
| Consulta odontológica | 5 | fijo | No |
| Curación dental sencilla | 8 | fijo | Sí |
| Resina simple | 15 | fijo | Sí |
| Resina de dos caras | 20 | fijo | Sí |
| Resina extensa | 25 | fijo | Sí |
| Limpieza (profilaxis) | 15 | fijo | Sí |
| Aplicación de flúor | 8 | fijo | Sí |
| Sellante por pieza | 8 | fijo | Sí |
| Extracción sencilla | 15 | fijo | Sí |
| Extracción con mayor dificultad | desde 25 | desde | No |
| Radiografía periapical | 8 | fijo | No |
| Urgencia odontológica | desde 10 | desde | No |
| Blanqueamiento | desde 80 | desde | No |
| Prótesis dental | desde 120 | desde | No |
| Ortodoncia | valoración | por valoración | No |

Cárgalo con una migración de datos o un fixture. La elegibilidad debe ser un campo del servicio, no una lista en el código.

