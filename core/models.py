from django.contrib.auth.models import User
from django.db import models


class Servicio(models.Model):
    """Servicio que se puede reservar (ej: Corte de pelo, Consulta, etc.)."""
    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=255, blank=True)
    duracion_min = models.PositiveIntegerField(default=30)
    precio = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Profesional(models.Model):
    """Persona que atiende los turnos. No inicia sesion: lo asigna el admin."""

    nombre = models.CharField(max_length=100)
    especialidad = models.CharField(max_length=100, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class HorarioAtencion(models.Model):
    """Franja horaria general de atencion (por dia de la semana)."""

    DIAS = [
        (0, 'Lunes'),
        (1, 'Martes'),
        (2, 'Miercoles'),
        (3, 'Jueves'),
        (4, 'Viernes'),
        (5, 'Sabado'),
        (6, 'Domingo'),
    ]

    dia_semana = models.PositiveSmallIntegerField(choices=DIAS)
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['dia_semana', 'hora_inicio']

    def __str__(self):
        return f"{self.get_dia_semana_display()} {self.hora_inicio}-{self.hora_fin}"


class Turno(models.Model):
    """Reserva de un turno para un servicio."""

    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('confirmado', 'Confirmado'),
        ('completado', 'Completado'),
        ('cancelado', 'Cancelado'),
    ]

    servicio = models.ForeignKey(
        Servicio, on_delete=models.SET_NULL, null=True, related_name='turnos'
    )
    profesional = models.ForeignKey(
        'Profesional', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='turnos',
    )
    usuario = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='turnos',
    )
    cliente = models.CharField('nombre del cliente', max_length=100)
    fecha = models.DateField()
    hora = models.TimeField()
    duracion_min = models.PositiveIntegerField(default=30)
    motivo = models.CharField(max_length=255, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-creado']

    def __str__(self):
        servicio = self.servicio.nombre if self.servicio else 'Sin servicio'
        return f"{self.cliente} - {servicio} - {self.fecha} {self.hora}"


class Sala(models.Model):
    """Sala fisica del sistema. El alcance de la consigna es una sola sala."""

    nombre = models.CharField(max_length=100, default='Sala principal')
    descripcion = models.CharField(max_length=255, blank=True)
    capacidad = models.PositiveIntegerField(default=1)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'sala'
        verbose_name_plural = 'salas'

    def __str__(self):
        return self.nombre


class Reserva(models.Model):
    """Reserva de la sala unica.

    A diferencia de ``Turno`` (modelo legado), esta entidad usa un rango
    explicito ``hora_inicio``/``hora_fin`` y no tiene profesionales: la sala es
    un recurso unico, por lo que dos reservas vigentes no pueden solaparse.
    """

    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('confirmado', 'Confirmado'),
        ('completada', 'Completada'),
        ('cancelada', 'Cancelada'),
    ]
    ESTADOS_QUE_OCUPAN = ('pendiente', 'confirmado', 'completada')
    ESTADOS_VALIDOS = frozenset(clave for clave, _ in ESTADOS)

    sala = models.ForeignKey(
        Sala,
        on_delete=models.PROTECT,
        related_name='reservas',
        null=True,
        blank=True,
    )
    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='reservas',
    )
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    motivo = models.CharField(max_length=255, blank=True)
    estado = models.CharField(
        max_length=20, choices=ESTADOS, default='pendiente'
    )
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha', '-hora_inicio']
        indexes = [
            models.Index(
                fields=['fecha', 'hora_inicio', 'hora_fin'],
                name='reserva_fecha_hora_idx',
            ),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(hora_fin__gt=models.F('hora_inicio')),
                name='reserva_hora_fin_mayor_inicio',
            ),
        ]
        verbose_name = 'reserva'
        verbose_name_plural = 'reservas'

    def __str__(self):
        return (
            f'{self.usuario.username} - {self.fecha} '
            f'{self.hora_inicio:%H:%M}-{self.hora_fin:%H:%M}'
        )


class Perfil(models.Model):
    """Datos extra del usuario. Define el rol dentro del sistema."""

    ROLES = [
        ('cliente', 'Cliente'),
        ('admin', 'Administrador'),
    ]

    usuario = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='perfil'
    )
    rol = models.CharField(max_length=20, choices=ROLES, default='cliente')
    telefono = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ['usuario__username']

    def __str__(self):
        return f"{self.usuario.username} ({self.get_rol_display()})"


class AuthToken(models.Model):
    """Token simple para autenticar la app sin dependencias externas."""

    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='tokens'
    )
    key = models.CharField(max_length=64, unique=True)
    creado = models.DateTimeField(auto_now_add=True)
    expira = models.DateTimeField()
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['-creado']

    def __str__(self):
        return f"{self.usuario.username} - {self.key[:8]}..."

