"""Autenticacion simple por token para la API v2.

No usa dependencias externas: solo django.contrib.auth + secrets + hashing de
Django. El token se envia en el header ``Authorization: Token <key>``.
"""

import functools
import secrets
from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone

from .models import AuthToken, Perfil

DURACION_TOKEN_DIAS = 7


def obtener_perfil(usuario):
    """Devuelve el Perfil del usuario, creandolo si todavia no existe."""
    perfil, creado = Perfil.objects.get_or_create(
        usuario=usuario,
        defaults={
            'rol': 'admin' if (usuario.is_superuser or usuario.is_staff) else 'cliente'
        },
    )
    if not creado and (usuario.is_superuser or usuario.is_staff) and perfil.rol != 'admin':
        # Un superusuario/staff siempre debe poder administrar.
        perfil.rol = 'admin'
        perfil.save(update_fields=['rol'])
    return perfil


def es_admin(usuario):
    if not usuario or not usuario.is_authenticated:
        return False
    if usuario.is_superuser or usuario.is_staff:
        return True
    return obtener_perfil(usuario).rol == 'admin'


def serializar_usuario(usuario):
    perfil = obtener_perfil(usuario)
    nombre_completo = (usuario.get_full_name() or '').strip()
    return {
        'id': usuario.id,
        'username': usuario.username,
        'nombre': nombre_completo or usuario.username,
        'email': usuario.email,
        'telefono': perfil.telefono,
        'rol': perfil.rol,
        'es_admin': es_admin(usuario),
    }


def generar_token(usuario):
    """Crea un token nuevo e invalida los vencidos del mismo usuario."""
    ahora = timezone.now()
    AuthToken.objects.filter(usuario=usuario, expira__lt=ahora).delete()
    token = AuthToken.objects.create(
        usuario=usuario,
        key=secrets.token_hex(32),
        expira=ahora + timedelta(days=DURACION_TOKEN_DIAS),
    )
    return token


def _extraer_key(request):
    header = request.META.get('HTTP_AUTHORIZATION', '') or ''
    header = header.strip()
    if not header:
        return None
    partes = header.split(None, 1)
    if len(partes) == 2 and partes[0].lower() in ('token', 'bearer'):
        return partes[1].strip()
    return header


def _usuario_por_jwt(key):
    """Resuelve el usuario de un access token JWT de Django REST Framework.

    La app Android inicia sesion con /api/auth/login/ (JWT). Para que pueda
    usar los endpoints v2 sin un segundo login, se acepta tambien ese token.
    Devuelve None si el token no es un JWT valido o el usuario esta inactivo.
    """
    try:
        from rest_framework_simplejwt.tokens import AccessToken

        access = AccessToken(key)
        usuario_id = access['user_id']
    except Exception:
        return None
    return User.objects.filter(id=usuario_id, is_active=True).first()


def obtener_usuario_desde_request(request):
    """Devuelve el User autenticado por token (propio o JWT) o None."""
    key = _extraer_key(request)
    if not key:
        return None
    ahora = timezone.now()
    token = (
        AuthToken.objects.select_related('usuario')
        .filter(key=key, activo=True, expira__gte=ahora)
        .first()
    )
    if token:
        if not token.usuario.is_active:
            return None
        return token.usuario
    return _usuario_por_jwt(key)


def requiere_token(vista):
    """Decorador: exige token valido. Deja el usuario en request.usuario."""

    @functools.wraps(vista)
    def envoltura(request, *args, **kwargs):
        usuario = obtener_usuario_desde_request(request)
        if usuario is None:
            from django.http import JsonResponse

            return JsonResponse(
                {'error': 'No autenticado. Inicia sesion nuevamente.'}, status=401
            )
        request.usuario = usuario
        return vista(request, *args, **kwargs)

    return envoltura


def requiere_admin(vista):
    """Decorador: exige token valido y rol administrador."""

    @functools.wraps(vista)
    def envoltura(request, *args, **kwargs):
        usuario = obtener_usuario_desde_request(request)
        if usuario is None:
            from django.http import JsonResponse

            return JsonResponse(
                {'error': 'No autenticado. Inicia sesion nuevamente.'}, status=401
            )
        if not es_admin(usuario):
            from django.http import JsonResponse

            return JsonResponse(
                {'error': 'No tenes permisos de administrador.'}, status=403
            )
        request.usuario = usuario
        return vista(request, *args, **kwargs)

    return envoltura


def revocar_token(request):
    """Marca como inactivo el token enviado en el header."""
    key = _extraer_key(request)
    if key:
        AuthToken.objects.filter(key=key).update(activo=False)

