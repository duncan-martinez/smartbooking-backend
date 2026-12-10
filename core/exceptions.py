"""Manejador de errores uniforme para toda la API DRF.

Formato de salida:
    {"detail": "Mensaje legible", "campo": "Mensaje del campo"}

Nunca se devuelve un stack trace ni informacion interna al cliente.
"""

import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    NotAuthenticated,
    PermissionDenied,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger('smartbooking.security')


def _texto(valor):
    """Convierte ErrorDetail / listas anidadas de DRF en texto plano."""
    if isinstance(valor, (list, tuple)):
        return ' '.join(_texto(item) for item in valor)
    if isinstance(valor, dict):
        return ' '.join(f'{clave}: {_texto(item)}' for clave, item in valor.items())
    return str(valor)


def _normalizar(data):
    if isinstance(data, dict):
        limpio = {clave: _texto(valor) for clave, valor in data.items()}
        limpio.setdefault('detail', 'Datos invalidos.')
        return limpio
    return {'detail': _texto(data)}


def manejar_excepcion(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        if isinstance(exc, DjangoValidationError):
            data = _normalizar(
                exc.message_dict if hasattr(exc, 'message_dict') else exc.messages
            )
            return Response(data, status=status.HTTP_400_BAD_REQUEST)

        logger.exception(
            'Error no controlado en %s',
            context.get('view').__class__.__name__ if context.get('view') else 'API',
        )
        return Response(
            {'detail': 'Ocurrio un error interno. Intenta nuevamente.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    request = context.get('request')
    ruta = getattr(request, 'path', '?')
    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        response.data = {'detail': 'No autenticado. Inicia sesion nuevamente.'}
        logger.info('Acceso no autenticado a %s', ruta)
    elif isinstance(exc, PermissionDenied):
        response.data = {'detail': 'No tenes permisos para esta accion.'}
        logger.warning(
            'Permiso denegado: usuario=%s ruta=%s',
            getattr(request, 'user', None),
            ruta,
        )
    elif isinstance(exc, ValidationError):
        response.data = _normalizar(response.data)
    elif isinstance(response.data, dict) and 'detail' not in response.data:
        response.data = _normalizar(response.data)

    return response
