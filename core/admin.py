from django.contrib import admin

from .models import (
    AuthToken,
    HorarioAtencion,
    Perfil,
    Profesional,
    Reserva,
    Sala,
    Servicio,
    Turno,
)


@admin.register(Servicio)
class ServicioAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'descripcion', 'duracion_min', 'precio', 'activo')
    list_filter = ('activo',)
    list_editable = ('activo',)
    search_fields = ('nombre',)


@admin.register(Profesional)
class ProfesionalAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'especialidad', 'activo')
    list_filter = ('activo',)
    list_editable = ('activo',)
    search_fields = ('nombre', 'especialidad')


@admin.register(HorarioAtencion)
class HorarioAtencionAdmin(admin.ModelAdmin):
    list_display = ('dia_semana', 'hora_inicio', 'hora_fin', 'activo')
    list_filter = ('dia_semana', 'activo')
    list_editable = ('hora_inicio', 'hora_fin', 'activo')


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'rol', 'telefono')
    list_filter = ('rol',)
    list_editable = ('rol', 'telefono')
    search_fields = ('usuario__username', 'usuario__first_name')


@admin.action(description='Confirmar turnos seleccionados')
def confirmar_turnos(modeladmin, request, queryset):
    queryset.filter(estado='pendiente').update(estado='confirmado')


@admin.action(description='Marcar turnos como completados')
def completar_turnos(modeladmin, request, queryset):
    queryset.filter(estado='confirmado').update(estado='completado')


@admin.action(description='Cancelar turnos seleccionados')
def cancelar_turnos(modeladmin, request, queryset):
    queryset.exclude(estado__in=['completado', 'cancelado']).update(
        estado='cancelado'
    )


@admin.register(Turno)
class TurnoAdmin(admin.ModelAdmin):
    list_display = (
        'cliente',
        'servicio',
        'profesional',
        'fecha',
        'hora',
        'estado',
    )
    list_filter = ('estado', 'fecha', 'profesional', 'servicio')
    list_editable = ('profesional', 'estado')
    search_fields = ('cliente', 'usuario__username')
    date_hierarchy = 'fecha'
    autocomplete_fields = ('servicio', 'profesional', 'usuario')
    actions = (confirmar_turnos, completar_turnos, cancelar_turnos)


@admin.register(AuthToken)
class AuthTokenAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'creado', 'expira', 'activo')
    list_filter = ('activo',)
    search_fields = ('usuario__username',)
    readonly_fields = ('key', 'creado')


@admin.register(Sala)
class SalaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'capacidad', 'activa')
    list_filter = ('activa',)
    list_editable = ('capacidad', 'activa')
    search_fields = ('nombre',)


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = (
        'usuario',
        'sala',
        'fecha',
        'hora_inicio',
        'hora_fin',
        'estado',
    )
    list_filter = ('estado', 'fecha', 'sala')
    list_editable = ('estado',)
    search_fields = ('usuario__username', 'usuario__first_name', 'motivo')
    date_hierarchy = 'fecha'
    autocomplete_fields = ('usuario', 'sala')
    readonly_fields = ('creado', 'actualizado')


