from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views, views_api, views_v2

router = DefaultRouter()
router.register(r'reservas', views_api.ReservaViewSet, basename='reserva')
router.register(r'usuarios', views_api.UsuarioViewSet, basename='usuario')

urlpatterns = [
    # Salud: el backend nuevo responde aca. Los .bat lo usan para detectar
    # si el puerto 8000 lo tiene el servidor actual o uno viejo.
    path('health/', views_api.HealthView.as_view(), name='health'),

    # Catalogo publico que usan los .bat y la app.
    path('servicios/', views.lista_servicios, name='lista_servicios'),

    # Ruta legada: el APK anterior usa /api/turnos/. Se conserva para que esa
    # version de la app siga funcionando mientras se actualiza.
    path('turnos/', views.lista_turnos, name='lista_turnos'),

    # API principal: autenticacion JWT.
    path('auth/register/', views_api.RegistroView.as_view(), name='auth_register'),
    path('auth/login/', views_api.LoginView.as_view(), name='auth_login'),
    path('auth/refresh/', views_api.RefreshView.as_view(), name='auth_refresh'),
    path('auth/logout/', views_api.LogoutView.as_view(), name='auth_logout'),
    path('perfil/', views_api.PerfilView.as_view(), name='perfil'),

    # API v2 legada: se conserva para no romper la version anterior de la app.
    path('v2/auth/registro/', views_v2.registro, name='v2_registro'),
    path('v2/auth/login/', views_v2.login, name='v2_login'),
    path('v2/auth/logout/', views_v2.logout, name='v2_logout'),
    path('v2/auth/perfil/', views_v2.mi_perfil, name='v2_perfil'),

    # API v2 - catalogo y agenda
    path('v2/servicios/', views_v2.servicios_v2, name='v2_servicios'),
    path('v2/disponibilidad/', views_v2.disponibilidad, name='v2_disponibilidad'),

    # API v2 - turnos
    path('v2/turnos/', views_v2.turnos_v2, name='v2_turnos'),
    path('v2/turnos/<int:turno_id>/', views_v2.turno_detalle, name='v2_turno_detalle'),
    path('v2/mis-turnos/', views_v2.mis_turnos, name='v2_mis_turnos'),
    path(
        'v2/profesionales-libres/',
        views_v2.profesionales_libres_view,
        name='v2_profesionales_libres',
    ),
    path('v2/admin/resumen/', views_v2.resumen_admin, name='v2_admin_resumen'),

    # API v2 - catalogos (admin)
    path('v2/admin/servicios/', views_v2.admin_servicios, name='v2_admin_servicios'),
    path(
        'v2/admin/servicios/<int:servicio_id>/',
        views_v2.admin_servicio_detalle,
        name='v2_admin_servicio_detalle',
    ),
    path(
        'v2/admin/profesionales/',
        views_v2.admin_profesionales,
        name='v2_admin_profesionales',
    ),
    path(
        'v2/admin/profesionales/<int:profesional_id>/',
        views_v2.admin_profesional_detalle,
        name='v2_admin_profesional_detalle',
    ),
    path('v2/admin/horarios/', views_v2.admin_horarios, name='v2_admin_horarios'),
    path(
        'v2/admin/horarios/<int:horario_id>/',
        views_v2.admin_horario_detalle,
        name='v2_admin_horario_detalle',
    ),

    # API principal: /api/reservas/ y /api/usuarios/ (router DRF).
    path('', include(router.urls)),
]

