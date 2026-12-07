from datetime import date, time

from django.core.management.base import BaseCommand

from core.models import Servicio, Turno


SERVICIOS = [
    ('Corte de pelo', 'Corte clasico y moderno', 30, 5000),
    ('Consulta general', 'Consulta medica general', 20, 8000),
    ('Manicura', 'Esmaltado y cuidado de unas', 45, 4000),
    ('Masaje relajante', 'Masaje descontracturante', 60, 10000),
    ('Clase de ingles', 'Clase particular de ingles', 60, 7000),
]


class Command(BaseCommand):
    help = 'Carga datos de ejemplo (servicios y turnos) si la base esta vacia.'

    def handle(self, *args, **options):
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

        if Turno.objects.count() == 0:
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
            self.stdout.write(self.style.SUCCESS('Turnos de ejemplo: 2 creados'))
        else:
            self.stdout.write(self.style.SUCCESS('Turnos ya existentes, no se modifican'))
