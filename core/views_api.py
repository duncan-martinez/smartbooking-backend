"""API principal de SmartBooking: DRF + JWT + reservas de sala unica."""

import logging

from django.contrib.auth.models import User
from django.db import transaction
from django.utils.dateparse import parse_date
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .auth import es_admin
from .models import Reserva, Sala
from .permissions import EsAdministrador, EsDuenoOAdministrador
from .serializers import (
    LoginSerializer,
    PerfilSerializer,
    RegistroSerializer,
    ReservaSerializer,
    UsuarioAdminUpdateSerializer,
    UsuarioSerializer,
)

logger = logging.getLogger('smartbooking.security')

# Version del contrato de la API. Los .bat y la app la usan para detectar si
# el servidor que esta respondiendo es el nuevo o quedo uno viejo encendido.
API_VERSION = '3'
API_ROUTES = [
    'health/',
    'auth/login/',
    'auth/register/',
    'auth/refresh/',
    'auth/logout/',
    'perfil/',
    'servicios/',
    'turnos/',
    'reservas/',
    'usuarios/',
    'v2/auth/login/',
    'v2/turnos/',
]


def _tokens_para(usuario):
    refresh = RefreshToken.for_user(usuario)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


class RegistroView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        serializer = RegistroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.save()
        data = _tokens_para(usuario)
        data['user'] = UsuarioSerializer(usuario).data
        logger.info('Usuario registrado: %s', usuario.username)
        return Response(data, status=status.HTTP_201_CREATED)


class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'
    serializer_class = LoginSerializer

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code >= 400:
            logger.warning(
                'Login fallido para usuario=%s',
                request.data.get('username', '?'),
            )
        return response


class RefreshView(TokenRefreshView):
    """El refresh token es la credencial; por eso no exige access vigente."""

    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.data.get('refresh')
        if not refresh:
            raise ValidationError(
                {'refresh': 'El refresh token es obligatorio para cerrar sesion.'}
            )
        try:
            RefreshToken(refresh).blacklist()
        except TokenError:
            raise ValidationError(
                {'refresh': 'El refresh token es invalido o ya fue usado.'}
            )
        logger.info('Logout de usuario=%s', request.user.username)
        return Response(status=status.HTTP_204_NO_CONTENT)


class HealthView(APIView):
    """GET /api/health/ -> estado del backend (publico y sin autenticacion).

    Sirve para que los .bat y la app distingan el backend nuevo del viejo:
    el backend viejo no tiene esta ruta y responde 404.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        data = {
            'status': 'ok',
            'servicio': 'SmartBooking',
            'api_version': API_VERSION,
            'auth': 'jwt',
            'login': '/api/auth/login/',
            'routes': API_ROUTES,
        }
        try:
            from django.db import connection

            with connection.cursor() as cursor:
                cursor.execute('SELECT COUNT(*) FROM auth_user')
                data['usuarios'] = cursor.fetchone()[0]
            data['database'] = 'ok'
        except Exception:
            data['status'] = 'error'
            data['database'] = 'sin migrar'
            return Response(data, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(data)


class PerfilView(APIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'put', 'patch', 'head', 'options']

    def get(self, request):
        return Response(PerfilSerializer(request.user).data)

    def put(self, request):
        return self._actualizar(request, partial=False)

    def patch(self, request):
        return self._actualizar(request, partial=True)

    def _actualizar(self, request, partial):
        serializer = PerfilSerializer(
            request.user, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(PerfilSerializer(request.user).data)


class ReservaViewSet(viewsets.ModelViewSet):
    serializer_class = ReservaSerializer
    permission_classes = [IsAuthenticated, EsDuenoOAdministrador]
    http_method_names = ['get', 'post', 'put', 'patch', 'delete', 'head', 'options']

    def get_queryset(self):
        qs = Reserva.objects.select_related('usuario', 'sala')
        if not es_admin(self.request.user):
            qs = qs.filter(usuario=self.request.user)

        estado = self.request.query_params.get('estado')
        if estado:
            if estado not in Reserva.ESTADOS_VALIDOS:
                raise ValidationError({'estado': 'Estado invalido.'})
            qs = qs.filter(estado=estado)

        for parametro, lookup in (
            ('fecha', 'fecha'),
            ('fecha_desde', 'fecha__gte'),
            ('fecha_hasta', 'fecha__lte'),
        ):
            valor = self.request.query_params.get(parametro)
            if valor:
                fecha = parse_date(valor)
                if fecha is None:
                    raise ValidationError(
                        {parametro: 'Usa el formato YYYY-MM-DD.'}
                    )
                qs = qs.filter(**{lookup: fecha})

        if es_admin(self.request.user):
            usuario = self.request.query_params.get('usuario')
            if usuario:
                qs = qs.filter(usuario_id=usuario)

        return qs

    def create(self, request, *args, **kwargs):
        # La sala se bloquea durante la validacion + alta para evitar dos
        # reservas simultaneas en el mismo rango (en SQLite el lock es global).
        with transaction.atomic():
            Sala.objects.select_for_update().filter(activa=True).first()
            return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            Sala.objects.select_for_update().filter(activa=True).first()
            return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        with transaction.atomic():
            Sala.objects.select_for_update().filter(activa=True).first()
            return super().partial_update(request, *args, **kwargs)

    def perform_destroy(self, instance):
        if instance.estado in ('cancelada', 'completada'):
            raise ValidationError(
                {'detail': 'Esta reserva ya no se puede cancelar.'}
            )
        instance.estado = 'cancelada'
        instance.save(update_fields=['estado', 'actualizado'])

    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        reserva = self.get_object()
        if reserva.estado in ('cancelada', 'completada'):
            raise ValidationError(
                {'detail': 'Esta reserva ya no se puede cancelar.'}
            )
        reserva.estado = 'cancelada'
        reserva.save(update_fields=['estado', 'actualizado'])
        return Response(ReservaSerializer(reserva).data)


class UsuarioViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [IsAuthenticated, EsAdministrador]
    http_method_names = ['get', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        qs = User.objects.select_related('perfil').order_by('username')
        busqueda = self.request.query_params.get('search')
        if busqueda:
            qs = qs.filter(username__icontains=busqueda)
        rol = self.request.query_params.get('rol')
        if rol:
            qs = qs.filter(perfil__rol=rol)
        activo = self.request.query_params.get('activo')
        if activo in ('0', '1'):
            qs = qs.filter(is_active=activo == '1')
        return qs

    def get_serializer_class(self):
        if self.action in ('update', 'partial_update'):
            return UsuarioAdminUpdateSerializer
        return UsuarioSerializer

    def perform_update(self, serializer):
        usuario = serializer.save()
        logger.info(
            'Usuario actualizado por admin=%s objetivo=%s',
            self.request.user.username,
            usuario.username,
        )
