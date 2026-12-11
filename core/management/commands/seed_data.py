from datetime import date, time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.auth import obtener_perfil
from core.models import (
    HorarioAtencion,
    Profesional,
    Reserva,
    Sala,
    Servicio,
    Turno,
)


SERVICIOS = [
    ('Corte de pelo', 'Corte clasico y moderno', 30, 5000),
    ('Consulta general', 'Consulta medica general', 20, 8000),
    ('Manicura', 'Esmaltado y cuidado de unas', 45, 4000),
    ('Masaje relajante', 'Masaje descontracturante', 60, 10000),
    ('Clase de ingles', 'Clase particular de ingles', 60, 7000),
]

PROFESIONALES = [
    ('Ana Gomez', 'Peluqueria y estetica'),
    ('Carlos Diaz', 'Consultas generales'),
    ('Lucia Fernandez', 'Manicura y masajes'),
]

HORARIOS = [
    (0, time(9, 0), time(18, 0)),
    (1, time(9, 0), time(18, 0)),
    (2, time(9, 0), time(18, 0)),
    (3, time(9, 0), time(18, 0)),
    (4, time(9, 0), time(18, 0)),
    (5, time(9, 0), time(13, 0)),
]

# Usuarios de la demo. Estas claves se restablecen en cada arranque para que
# el sistema siempre se pueda probar con las mismas credenciales.
CLAVE_ADMIN = 'admin12345'
CLAVE_CLIENTE = 'cliente12345'


class Command(BaseCommand):
    help = 'Carga datos de ejemplo (usuarios, servicios, profesionales y turnos).'

    def handle(self, *args, **options):
        self._crear_admin()
        self._crear_cliente_demo()
        self._crear_servicios()
        self._crear_profesionales()
        self._crear_horarios()
        self._crear_sala()
        self._crear_turnos_ejemplo()
        self._crear_reservas_ejemplo()
        self._asegurar_perfiles()

    def _crear_sala(self):
        sala, creada = Sala.objects.get_or_create(
            nombre='Sala principal',
            defaults={
                'descripcion': 'Sala unica para todas las reservas',
                'capacidad': 1,
                'activa': True,
            },
        )
        if creada:
            self.stdout.write(self.style.SUCCESS('Sala principal creada'))
        elif not sala.activa:
            sala.activa = True
            sala.save(update_fields=['activa'])

    def _crear_reservas_ejemplo(self):
        if Reserva.objects.exists():
            self.stdout.write(
                self.style.SUCCESS('Reservas ya existentes, no se modifican')
            )
            return

        cliente = User.objects.filter(username='cliente').first()
        sala = Sala.objects.filter(activa=True).order_by('id').first()
        if cliente is None or sala is None:
            return

        hoy = timezone.localdate()
        Reserva.objects.create(
            sala=sala,
            usuario=cliente,
            fecha=hoy + timedelta(days=7),
            hora_inicio=time(10, 0),
            hora_fin=time(11, 0),
            motivo='Reserva de ejemplo',
            estado='pendiente',
        )
        Reserva.objects.create(
            sala=sala,
            usuario=cliente,
            fecha=hoy + timedelta(days=8),
            hora_inicio=time(15, 0),
            hora_fin=time(16, 0),
            motivo='Segunda reserva de ejemplo',
            estado='confirmado',
        )
        self.stdout.write(
            self.style.SUCCESS('Reservas de ejemplo: 2 creadas')
        )

    def _crear_admin(self):
        admin, creado = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@smartbooking.local',
                'first_name': 'Administrador',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        cambios = []
        if creado:
            cambios.append('password')
        if not admin.is_staff:
            admin.is_staff = True
            cambios.append('is_staff')
        if not admin.is_superuser:
            admin.is_superuser = True
            cambios.append('is_superuser')
        # La clave demo se restablece siempre, asi nadie queda afuera de la
        # demo por haberla cambiado antes (o por una base vieja).
        if not admin.check_password(CLAVE_ADMIN):
            admin.set_password(CLAVE_ADMIN)
            if 'password' not in cambios:
                cambios.append('password')
        if 'password' in cambios:
            admin.save()
        elif cambios:
            admin.save(update_fields=cambios)
        if creado:
            self.stdout.write(
                self.style.SUCCESS(f'Usuario admin creado (clave: {CLAVE_ADMIN})')
            )
        elif 'password' in cambios:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Clave del usuario admin restablecida (clave: {CLAVE_ADMIN})'
                )
            )
        obtener_perfil(admin)

    def _crear_cliente_demo(self):
        cliente, creado = User.objects.get_or_create(
            username='cliente',
            defaults={
                'email': 'cliente@smartbooking.local',
                'first_name': 'Cliente Demo',
            },
        )
        cambios = []
        if not cliente.check_password(CLAVE_CLIENTE):
            cliente.set_password(CLAVE_CLIENTE)
            cambios.append('password')
        if not cliente.first_name:
            cliente.first_name = 'Cliente Demo'
            cambios.append('first_name')
        if cambios:
            cliente.save(update_fields=cambios)
        if creado:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Usuario cliente creado (clave: {CLAVE_CLIENTE})'
                )
            )
        elif 'password' in cambios:
            self.stdout.write(
                self.style.SUCCESS(
                    'Clave del usuario cliente restablecida '
                    f'(clave: {CLAVE_CLIENTE})'
                )
            )

        perfil = obtener_perfil(cliente)
        if perfil.rol != 'cliente':
            perfil.rol = 'cliente'
            perfil.save(update_fields=['rol'])

    def _crear_servicios(self):
        creados = 0
        for nombre, desc, dur, precio in SERVICIOS:
            _, nuevo = Servicio.objects.get_or_create(
                nombre=nombre,
                defaults={
                    'descripcion': desc,
                    'duracion_min': dur,
                    'precio': precio,
                },
            )
            if nuevo:
                creados += 1
        self.stdout.write(self.style.SUCCESS(f'Servicios: {creados} nuevos'))

    def _crear_profesionales(self):
        creados = 0
        for nombre, especialidad in PROFESIONALES:
            _, nuevo = Profesional.objects.get_or_create(
                nombre=nombre,
                defaults={'especialidad': especialidad},
            )
            if nuevo:
                creados += 1
        self.stdout.write(
            self.style.SUCCESS(f'Profesionales: {creados} nuevos')
        )

    def _crear_horarios(self):
        creados = 0
        for dia, inicio, fin in HORARIOS:
            _, nuevo = HorarioAtencion.objects.get_or_create(
                dia_semana=dia,
                hora_inicio=inicio,
                hora_fin=fin,
            )
            if nuevo:
                creados += 1
        self.stdout.write(
            self.style.SUCCESS(f'Horarios: {creados} nuevos')
        )

    def _crear_turnos_ejemplo(self):
        if Turno.objects.exists():
            self.stdout.write(
                self.style.SUCCESS('Turnos ya existentes, no se modifican')
            )
            return

        servicio = Servicio.objects.first()
        Turno.objects.create(
            servicio=servicio,
            cliente='Juan Perez',
            fecha=date(2026, 7, 15),
            hora=time(10, 30),
            motivo='Primera consulta',
            estado='confirmado',
        )
        Turno.objects.create(
            servicio=servicio,
            cliente='Maria Lopez',
            fecha=date(2026, 7, 16),
            hora=time(15, 0),
            motivo='Reserva de ejemplo',
            estado='pendiente',
        )
        self.stdout.write(
            self.style.SUCCESS('Turnos de ejemplo: 2 creados')
        )

    def _asegurar_perfiles(self):
        for usuario in User.objects.all():
            obtener_perfil(usuario)
        self.stdout.write(self.style.SUCCESS('Perfiles verificados'))

