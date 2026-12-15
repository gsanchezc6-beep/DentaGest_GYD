"""Carga 50 pacientes ficticios con historial (citas atendidas, inasistencias, cancelaciones, cobros y citas próximas).

Solo para revisar la aplicación en local: se niega a correr sin DEBUG y no es una migración, así que nunca llega a producción.
Todo queda en la bitácora como «sistema» (es de solo inserción: esos registros no se pueden borrar después).
"""
import datetime
import random
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.agenda.models import Cita, HorarioDia
from apps.agenda.services import hay_cruce
from apps.bitacora.models import RegistroBitacora
from apps.bitacora.services import registrar
from apps.cobros.models import Cobro, CobroLinea
from apps.cobros.services import calcular, dinero
from apps.pacientes.models import Paciente
from apps.servicios.models import Servicio

PREFIJO = "Demo "
NOMBRES = ["Ana", "Luis", "María", "Carlos", "Lucía", "Jorge", "Sofía", "Pedro", "Valeria", "Andrés", "Camila", "Diego", "Paula",
           "Mateo", "Gabriela", "Javier", "Daniela", "Fernando", "Isabel", "Ricardo", "Martina", "Sebastián", "Elena", "Tomás", "Rosa"]
APELLIDOS = ["Prueba", "Ejemplo", "Ficticio", "Muestra", "Ensayo", "Simulado", "Modelo", "Piloto", "Borrador", "Maqueta"]
NOTA = "Dato de demostración (cargar_demo)"


class Command(BaseCommand):
    help = "Carga 50 pacientes ficticios con historial de citas y cobros (solo con DEBUG=True)."

    def handle(self, *args, **opciones):
        if not settings.DEBUG:
            raise CommandError("Solo se puede usar con DEBUG=True: los datos de demostración no van a producción.")
        if Paciente.objects.filter(nombres__startswith=PREFIJO).exists():
            self.stdout.write("Los datos de demostración ya estaban cargados; no se agregó nada.")
            return
        with transaction.atomic():
            resumen = self._cargar(random.Random(2026))
        self.stdout.write(self.style.SUCCESS(
            f"Listo: {resumen['pacientes']} pacientes, {resumen['citas']} citas y {resumen['cobros']} cobros de demostración."))
        self.stdout.write("Aviso: quedaron registrados en la bitácora como «sistema» y no se pueden borrar (solo inserción).")

    def _cargar(self, rng):
        hoy, ahora = timezone.localdate(), timezone.now()
        pacientes = [self._paciente(i, rng, hoy) for i in range(50)]
        servicios = list(Servicio.objects.filter(activo=True))
        elegibles = [s for s in servicios if s.elegible_descuento]
        horario = {h.dia: h.intervalos() for h in HorarioDia.objects.filter(abierto=True)}
        citas = cobros = 0
        siguiente = 0  # reparte las primeras citas pasadas para que nadie quede sin historial
        for dia in (hoy + datetime.timedelta(days=n) for n in range(-75, 15)):
            for apertura, cierre in horario.get(dia.weekday(), []):
                cursor = timezone.make_aware(datetime.datetime.combine(dia, apertura))
                fin_jornada = timezone.make_aware(datetime.datetime.combine(dia, cierre))
                while cursor + datetime.timedelta(minutes=20) <= fin_jornada:
                    caben = [s for s in servicios if cursor + datetime.timedelta(minutes=s.duracion_minutos) <= fin_jornada]
                    if rng.random() > 0.5 or not caben:
                        cursor += datetime.timedelta(minutes=30)
                        continue
                    servicio = rng.choice(caben)
                    fin = cursor + datetime.timedelta(minutes=servicio.duracion_minutos)
                    if hay_cruce(cursor, fin):  # respeta citas reales que ya existan
                        cursor += datetime.timedelta(minutes=30)
                        continue
                    pasada = fin <= ahora
                    if pasada and siguiente < len(pacientes):
                        paciente, siguiente = pacientes[siguiente], siguiente + 1
                    else:
                        paciente = rng.choice(pacientes)
                    cita = Cita.objects.create(paciente=paciente, servicio=servicio, inicio=cursor, fin=fin,
                                               duracion_minutos=servicio.duracion_minutos)
                    registrar(None, "Agenda", RegistroBitacora.CREAR, cita, NOTA)
                    citas += 1
                    if pasada:
                        azar = rng.random()
                        if azar < 0.75:
                            self._cobrar(cita, rng, elegibles)
                            cita.estado = Cita.ATENDIDA
                            cobros += 1
                        else:
                            cita.estado = Cita.INASISTENCIA if azar < 0.9 else Cita.CANCELADA
                        cita.save(update_fields=["estado"])
                    cursor = fin
        return {"pacientes": len(pacientes), "citas": citas, "cobros": cobros}

    def _paciente(self, i, rng, hoy):
        menor = i % 7 == 0
        edad = rng.randint(4, 16) if menor else rng.randint(18, 80)
        nombre = f"{PREFIJO}{NOMBRES[i % len(NOMBRES)]} {APELLIDOS[i % len(APELLIDOS)]} {APELLIDOS[(i // len(APELLIDOS) + 3) % len(APELLIDOS)]}"
        p = Paciente.objects.create(
            nombres=nombre, telefono="" if menor else f"+593900{i:06d}", fecha_nacimiento=hoy - datetime.timedelta(days=edad * 365 + rng.randint(10, 300)),
            correo=f"demo{i:02d}@ejemplo.invalid" if i % 3 == 0 and not menor else "", consentimiento_fecha=timezone.now(),
            representante_nombres=f"{PREFIJO}Representante {i:02d}" if menor else "",
            representante_parentesco="Madre" if menor else "", representante_telefono=f"+593901{i:06d}" if menor else "")
        registrar(None, "Pacientes", RegistroBitacora.CREAR, p, NOTA)
        return p

    def _cobrar(self, cita, rng, elegibles):
        s = cita.servicio
        precio = {Servicio.FIJO: s.precio, Servicio.DESDE: (s.precio or 0) + rng.choice([0, 5, 10, 20])}.get(s.tipo_precio)
        lineas = [(s, 1, Decimal(precio if precio is not None else rng.choice([150, 200, 300])))]
        if rng.random() < 0.3:  # visita con varios tratamientos: a veces llega al descuento del 5 %
            extra = rng.choice(elegibles)
            lineas.append((extra, rng.randint(1, 3), extra.precio))
        r = calcular(lineas)
        cobro = Cobro.objects.create(paciente=cita.paciente, subtotal=r["subtotal"], subtotal_elegible=r["elegible"],
                                     descuento=r["descuento"], total=r["total"])
        Cobro.objects.filter(pk=cobro.pk).update(fecha=cita.inicio - datetime.timedelta(minutes=rng.randint(3, 20)))  # antes de atender
        CobroLinea.objects.bulk_create([CobroLinea(cobro=cobro, servicio=x, cantidad=n, precio_unitario=p, elegible=x.elegible_descuento)
                                        for x, n, p in lineas])
        cita.cobro = cobro
        cita.save(update_fields=["cobro"])
        registrar(None, "Cobros", RegistroBitacora.CREAR, cobro, f"{NOTA}: cobro en efectivo de {dinero(r['total'])}")