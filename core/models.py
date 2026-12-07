from django.db import models


class Servicio(models.Model):
    """Servicio que se puede reservar (ej: Corte de pelo, Consulta, etc.)."""
    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=255, blank=True)
    duracion_min = models.PositiveIntegerField(default=30)
    precio = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Turno(models.Model):
    """Reserva de un turno para un servicio."""

    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('confirmado', 'Confirmado'),
        ('cancelado', 'Cancelado'),
    ]

    servicio = models.ForeignKey(
        Servicio, on_delete=models.SET_NULL, null=True, related_name='turnos'
    )
    cliente = models.CharField('nombre del cliente', max_length=100)
    fecha = models.DateField()
    hora = models.TimeField()
    motivo = models.CharField(max_length=255, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado']

    def __str__(self):
        servicio = self.servicio.nombre if self.servicio else 'Sin servicio'
        return f"{self.cliente} - {servicio} - {self.fecha} {self.hora}"
