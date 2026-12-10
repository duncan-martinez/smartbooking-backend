"""Serializers de la API DRF (autenticacion, perfil, reservas y usuarios)."""

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .auth import es_admin, obtener_perfil
from .models import Perfil, Reserva, Sala


class UsuarioSerializer(serializers.ModelSerializer):
    """Representacion publica del usuario y su perfil."""

    nombre = serializers.SerializerMethodField()
    telefono = serializers.SerializerMethodField()
    rol = serializers.SerializerMethodField()
    es_admin = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'nombre',
            'email',
            'telefono',
            'rol',
            'es_admin',
            'is_active',
        )
        read_only_fields = fields

    def get_nombre(self, usuario):
        return (usuario.get_full_name() or '').strip() or usuario.username

    def get_telefono(self, usuario):
        return obtener_perfil(usuario).telefono

    def get_rol(self, usuario):
        return obtener_perfil(usuario).rol

    def get_es_admin(self, usuario):
        return es_admin(usuario)


class RegistroSerializer(serializers.Serializer):
    username = serializers.CharField(min_length=3, max_length=150)
    password = serializers.CharField(
        min_length=9, max_length=128, write_only=True, trim_whitespace=False
    )
    nombre = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    telefono = serializers.CharField(
        max_length=30, required=False, allow_blank=True
    )

    def validate_username(self, valor):
        valor = valor.strip()
        if User.objects.filter(username__iexact=valor).exists():
            raise serializers.ValidationError('Ese usuario ya existe. Elegi otro.')
        return valor

    def validate(self, attrs):
        usuario_temporal = User(username=attrs.get('username', ''))
        try:
            validate_password(attrs.get('password', ''), usuario_temporal)
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': list(error.messages)})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        usuario = User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
            email=validated_data.get('email', ''),
            first_name=validated_data.get('nombre', ''),
        )
        perfil = obtener_perfil(usuario)
        telefono = validated_data.get('telefono', '')
        if telefono:
            perfil.telefono = telefono
            perfil.save(update_fields=['telefono'])
        return usuario


class PerfilSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(max_length=150, required=False, allow_blank=True)
    telefono = serializers.CharField(
        max_length=30, required=False, allow_blank=True
    )
    rol = serializers.CharField(read_only=True)
    es_admin = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'nombre',
            'email',
            'telefono',
            'rol',
            'es_admin',
        )
        read_only_fields = ('id', 'username', 'rol', 'es_admin')

    def to_representation(self, usuario):
        perfil = obtener_perfil(usuario)
        return {
            'id': usuario.id,
            'username': usuario.username,
            'nombre': (usuario.get_full_name() or '').strip() or usuario.username,
            'email': usuario.email,
            'telefono': perfil.telefono,
            'rol': perfil.rol,
            'es_admin': es_admin(usuario),
        }

    @transaction.atomic
    def update(self, usuario, validated_data):
        perfil = obtener_perfil(usuario)
        if 'nombre' in validated_data:
            usuario.first_name = (validated_data.get('nombre') or '').strip()
        if 'email' in validated_data:
            usuario.email = (validated_data.get('email') or '').strip()
        usuario.save()
        if 'telefono' in validated_data:
            perfil.telefono = (validated_data.get('telefono') or '').strip()
            perfil.save(update_fields=['telefono'])
        return usuario


class LoginSerializer(TokenObtainPairSerializer):
    """Agrega los datos del usuario a la respuesta estandar de SimpleJWT."""

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UsuarioSerializer(self.user, context=self.context).data
        return data


class UsuarioAdminUpdateSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(max_length=150, required=False, allow_blank=True)
    telefono = serializers.CharField(
        max_length=30, required=False, allow_blank=True
    )
    rol = serializers.ChoiceField(choices=Perfil.ROLES, required=False)

    class Meta:
        model = User
        fields = ('nombre', 'email', 'telefono', 'rol', 'is_active')
        extra_kwargs = {
            'email': {'required': False, 'allow_blank': True},
            'is_active': {'required': False},
        }

    def validate(self, attrs):
        request = self.context.get('request')
        actor = getattr(request, 'user', None)
        if self.instance and actor and self.instance.id == actor.id:
            if attrs.get('is_active') is False:
                raise serializers.ValidationError(
                    {'is_active': 'No podes desactivar tu propia cuenta.'}
                )
            if attrs.get('rol') not in (None, 'admin'):
                raise serializers.ValidationError(
                    {'rol': 'No podes quitarte el rol de administrador.'}
                )
        return attrs

    @transaction.atomic
    def update(self, usuario, validated_data):
        perfil = obtener_perfil(usuario)
        if 'nombre' in validated_data:
            usuario.first_name = (validated_data.get('nombre') or '').strip()
        if 'email' in validated_data:
            usuario.email = (validated_data.get('email') or '').strip()
        if 'is_active' in validated_data:
            usuario.is_active = validated_data['is_active']
        usuario.save()
        if 'telefono' in validated_data:
            perfil.telefono = (validated_data.get('telefono') or '').strip()
        if 'rol' in validated_data:
            perfil.rol = validated_data['rol']
        perfil.save()
        return usuario


class SalaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sala
        fields = ('id', 'nombre', 'descripcion', 'capacidad', 'activa')
        read_only_fields = fields


class ReservaSerializer(serializers.ModelSerializer):
    hora_inicio = serializers.TimeField(format='%H:%M')
    hora_fin = serializers.TimeField(format='%H:%M')
    usuario = serializers.IntegerField(source='usuario_id', read_only=True)
    usuario_username = serializers.CharField(
        source='usuario.username', read_only=True
    )
    usuario_nombre = serializers.SerializerMethodField()
    sala = serializers.IntegerField(source='sala_id', read_only=True)
    sala_nombre = serializers.CharField(source='sala.nombre', read_only=True)

    class Meta:
        model = Reserva
        fields = (
            'id',
            'usuario',
            'usuario_username',
            'usuario_nombre',
            'sala',
            'sala_nombre',
            'fecha',
            'hora_inicio',
            'hora_fin',
            'motivo',
            'estado',
            'creado',
            'actualizado',
        )
        read_only_fields = (
            'id',
            'usuario',
            'usuario_username',
            'usuario_nombre',
            'sala',
            'sala_nombre',
            'creado',
            'actualizado',
        )

    def get_usuario_nombre(self, reserva):
        return (
            reserva.usuario.get_full_name() or ''
        ).strip() or reserva.usuario.username

    def validate_estado(self, valor):
        request = self.context.get('request')
        usuario = getattr(request, 'user', None)
        admin = bool(usuario and usuario.is_authenticated and es_admin(usuario))

        if self.instance is None:
            if not admin and valor != 'pendiente':
                raise serializers.ValidationError(
                    'El estado inicial de una reserva debe ser pendiente.'
                )
            return valor

        if valor == self.instance.estado:
            return valor

        transiciones = {
            'pendiente': {'confirmado', 'cancelada'},
            'confirmado': {'completada', 'cancelada'},
            'completada': set(),
            'cancelada': set(),
        }
        permitidos = transiciones.get(self.instance.estado, set())
        if not admin and valor != 'cancelada':
            raise serializers.ValidationError(
                'Solo podes cancelar tus propias reservas.'
            )
        if valor not in permitidos:
            raise serializers.ValidationError(
                f'No se puede pasar de {self.instance.estado} a {valor}.'
            )
        return valor

    def validate(self, attrs):
        instance = self.instance
        fecha = attrs.get('fecha', instance.fecha if instance else None)
        hora_inicio = attrs.get(
            'hora_inicio', instance.hora_inicio if instance else None
        )
        hora_fin = attrs.get('hora_fin', instance.hora_fin if instance else None)
        estado = attrs.get('estado', instance.estado if instance else 'pendiente')

        if fecha is None or hora_inicio is None or hora_fin is None:
            raise serializers.ValidationError(
                {'detail': 'Fecha, hora de inicio y hora de fin son obligatorias.'}
            )

        if hora_fin <= hora_inicio:
            raise serializers.ValidationError(
                {'hora_fin': 'La hora de fin debe ser posterior a la de inicio.'}
            )

        ahora = timezone.localtime()
        if fecha < ahora.date():
            raise serializers.ValidationError(
                {'fecha': 'No se pueden crear reservas en fechas pasadas.'}
            )
        if fecha == ahora.date() and hora_inicio <= ahora.time():
            raise serializers.ValidationError(
                {'hora_inicio': 'Ese horario ya paso. Elegi otro.'}
            )

        if estado in Reserva.ESTADOS_QUE_OCUPAN:
            solapadas = Reserva.objects.filter(
                fecha=fecha,
                estado__in=Reserva.ESTADOS_QUE_OCUPAN,
                hora_inicio__lt=hora_fin,
                hora_fin__gt=hora_inicio,
            )
            if instance is not None:
                solapadas = solapadas.exclude(pk=instance.pk)
            if solapadas.exists():
                raise serializers.ValidationError(
                    {
                        'hora_inicio': (
                            'La sala ya esta reservada en ese horario. '
                            'Elegi otro horario.'
                        )
                    }
                )

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        usuario = getattr(request, 'user', None)
        if not usuario or not usuario.is_authenticated:
            raise serializers.ValidationError(
                {'detail': 'No autenticado. Inicia sesion nuevamente.'}
            )
        sala = Sala.objects.filter(activa=True).order_by('id').first()
        if sala is None:
            raise serializers.ValidationError(
                {'detail': 'No hay una sala activa configurada.'}
            )
        validated_data['usuario'] = usuario
        validated_data['sala'] = sala
        return super().create(validated_data)
