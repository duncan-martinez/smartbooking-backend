"""Permisos de DRF basados en el rol del Perfil."""

from rest_framework.permissions import BasePermission

from .auth import es_admin


class EsAdministrador(BasePermission):
    message = 'No tenes permisos de administrador.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and es_admin(request.user)
        )


class EsDuenoOAdministrador(BasePermission):
    message = 'No podes acceder a este recurso.'

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        return es_admin(request.user) or obj.usuario_id == request.user.id
