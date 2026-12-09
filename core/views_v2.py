"""API v2 de SmartBooking: autenticacion, turnos, agenda y catalogos.

Reglas del proyecto:
- Django puro, sin dependencias nuevas.
- Los endpoints viejos (/api/servicios/ y /api/turnos/) no se tocan.
- El cliente solo puede operar sobre sus propios turnos.
- El administrador asigna el profesional y cambia el estado.
"""

import json

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .agenda import (
    capacidad_agenda,
    duracion_del_servicio,
    generar_slots,
    parse_fecha,
    parse_hora,
    profesionales_libres,
    validar_nuevo_turno,
    validar_reprogramacion,
)
from .auth import (
    es_admin,
    generar_token,
    obtener_perfil,
    requiere_admin,
    requiere_token,
    revocar_token,
    serializar_usuario,
)
from .models import HorarioAtencion, Profesional, Servicio, Turno

ESTADOS_VALIDOS = [clave for clave, _ in Turno.ESTADOS]
TRANSICIONES = {
    'pendiente': {'confirmado', 'cancelado'},
    'confirmado': {'completado', 'cancelado'},
    'completado': set(),
    'cancelado': set(),
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _error(mensaje, status=400):
    return JsonResponse({'error': mensaje}, status=status)


def _leer_body(request):
    try:
        return json.loads(request.body or '{}'), None
    except json.JSONDecodeError:
        return None, _error('JSON invalido')


def _servicio_dict(servicio):
    return {
        'id': servicio.id,
        'nombre': servicio.nombre,
        'descripcion': servicio.descripcion,
        'duracion_min': servicio.duracion_min,
        'precio': float(servicio.precio),
        'activo': servicio.activo,
    }


def _profesional_dict(profesional):
    return {
        'id': profesional.id,
        'nombre': profesional.nombre,
        'especialidad': profesional.especialidad,
        'activo': profesional.activo,
    }


def _turno_dict(turno):
    return {
        'id': turno.id,
        'servicio': turno.servicio_id,
        'servicio_nombre': turno.servicio.nombre if turno.servicio else 'Sin servicio',
        'duracion_min': turno.duracion_min,
        'profesional': turno.profesional_id,
        'profesional_nombre': (
            turno.profesional.nombre if turno.profesional else None
        ),
        'usuario': turno.usuario_id,
        'cliente': turno.cliente,
        'fecha': turno.fecha.isoformat() if turno.fecha else None,
        'hora': turno.hora.strftime('%H:%M') if turno.hora else None,
        'motivo': turno.motivo,
        'estado': turno.estado,
        'creado': turno.creado.isoformat() if turno.creado else None,
        'actualizado': turno.actualizado.isoformat() if turno.actualizado else None,
    }


def _horario_dict(horario):
    return {
        'id': horario.id,
        'dia_semana': horario.dia_semana,
        'dia_nombre': horario.get_dia_semana_display(),
        'hora_inicio': horario.hora_inicio.strftime('%H:%M'),
        'hora_fin': horario.hora_fin.strftime('%H:%M'),
        'activo': horario.activo,
    }


def _puede_ver_turno(usuario, turno):
    return es_admin(usuario) or turno.usuario_id == usuario.id


# ---------------------------------------------------------------------------
# Autenticacion
# ---------------------------------------------------------------------------
@csrf_exempt
@require_http_methods(['POST'])
def registro(request):
    body, error = _leer_body(request)
    if error:
        return error

    username = (body.get('username') or '').strip()
    password = body.get('password') or ''
    nombre = (body.get('nombre') or '').strip()
    telefono = (body.get('telefono') or '').strip()
    email = (body.get('email') or '').strip()

    if len(username) < 3:
        return _error('El usuario debe tener al menos 3 caracteres.')
    if len(password) < 6:
        return _error('La contrasena debe tener al menos 6 caracteres.')
    if User.objects.filter(username__iexact=username).exists():
        return _error('Ese usuario ya existe. Elegi otro.', status=409)

    usuario = User.objects.create_user(
        username=username,
        password=password,
        email=email,
        first_name=nombre,
    )
    perfil = obtener_perfil(usuario)
    if telefono:
        perfil.telefono = telefono
        perfil.save(update_fields=['telefono'])

    token = generar_token(usuario)
    return JsonResponse(
        {'token': token.key, 'usuario': serializar_usuario(usuario)}, status=201
    )


@csrf_exempt
@require_http_methods(['POST'])
def login(request):
    body, error = _leer_body(request)
    if error:
        return error

    username = (body.get('username') or '').strip()
    password = body.get('password') or ''
    if not username or not password:
        return _error('Ingresa usuario y contrasena.')

    usuario = authenticate(request, username=username, password=password)
    if usuario is None:
        return _error('Usuario o contrasena incorrectos.', status=401)

    obtener_perfil(usuario)
    token = generar_token(usuario)
    return JsonResponse({'token': token.key, 'usuario': serializar_usuario(usuario)})


@csrf_exempt
@require_http_methods(['POST'])
@requiere_token
def logout(request):
    revocar_token(request)
    return JsonResponse({'ok': True, 'mensaje': 'Sesion cerrada.'})


@csrf_exempt
@require_http_methods(['GET', 'PATCH'])
@requiere_token
def mi_perfil(request):
    if request.method == 'GET':
        return JsonResponse(serializar_usuario(request.usuario))

    body, error = _leer_body(request)
    if error:
        return error

    usuario = request.usuario
    perfil = obtener_perfil(usuario)
    if 'nombre' in body:
        usuario.first_name = (body.get('nombre') or '').strip()
        usuario.save(update_fields=['first_name'])
    if 'email' in body:
        usuario.email = (body.get('email') or '').strip()
        usuario.save(update_fields=['email'])
    if 'telefono' in body:
        perfil.telefono = (body.get('telefono') or '').strip()
        perfil.save(update_fields=['telefono'])
    return JsonResponse(serializar_usuario(usuario))


# ---------------------------------------------------------------------------
# Servicios y disponibilidad
# ---------------------------------------------------------------------------
@require_http_methods(['GET'])
def servicios_v2(request):
    """GET /api/v2/servicios/ -> servicios activos."""
    data = [_servicio_dict(s) for s in Servicio.objects.filter(activo=True)]
    return JsonResponse(data, safe=False)


@require_http_methods(['GET'])
@requiere_token
def disponibilidad(request):
    """GET /api/v2/disponibilidad/?fecha=YYYY-MM-DD&servicio=ID"""
    fecha_txt = request.GET.get('fecha')
    servicio_id = request.GET.get('servicio')
    if not fecha_txt:
        return _error('Falta el parametro fecha (YYYY-MM-DD).')
    try:
        fecha = parse_fecha(fecha_txt)
    except ValueError:
        return _error('Formato de fecha invalido. Usa YYYY-MM-DD.')

    servicio = None
    if servicio_id:
        servicio = Servicio.objects.filter(id=servicio_id, activo=True).first()
        if servicio is None:
            return _error('El servicio indicado no existe o esta inactivo.')

    duracion = duracion_del_servicio(servicio)
    slots = generar_slots(fecha, duracion)
    return JsonResponse(
        {
            'fecha': fecha.isoformat(),
            'duracion_min': duracion,
            'capacidad': capacidad_agenda(),
            'slots': slots,
        }
    )


# ---------------------------------------------------------------------------
# Turnos
# ---------------------------------------------------------------------------
@csrf_exempt
@require_http_methods(['POST'])
@requiere_token
def crear_turno(request):
    """POST /api/v2/turnos/ -> el cliente crea un turno pendiente."""
    body, error = _leer_body(request)
    if error:
        return error

    servicio_id = body.get('servicio')
    fecha_txt = body.get('fecha')
    hora_txt = body.get('hora')
    motivo = (body.get('motivo') or '').strip()

    if not servicio_id or not fecha_txt or not hora_txt:
        return _error('Faltan campos: servicio, fecha y hora.')

    servicio = Servicio.objects.filter(id=servicio_id, activo=True).first()
    if servicio is None:
        return _error('El servicio indicado no existe o esta inactivo.')

    try:
        fecha = parse_fecha(fecha_txt)
        hora = parse_hora(hora_txt)
    except ValueError:
        return _error('Fecha u hora invalida. Usa YYYY-MM-DD y HH:MM.')

    duracion = duracion_del_servicio(servicio)
    ok, mensaje = validar_nuevo_turno(fecha, hora, duracion)
    if not ok:
        return _error(mensaje)

    usuario = request.usuario
    nombre = (usuario.get_full_name() or '').strip() or usuario.username
    turno = Turno.objects.create(
        servicio=servicio,
        usuario=usuario,
        cliente=nombre,
        fecha=fecha,
        hora=hora,
        duracion_min=duracion,
        motivo=motivo,
        estado='pendiente',
    )
    return JsonResponse(_turno_dict(turno), status=201)


@require_http_methods(['GET'])
@requiere_token
def mis_turnos(request):
    """GET /api/v2/mis-turnos/ -> turnos del usuario logueado."""
    qs = (
        Turno.objects.filter(usuario=request.usuario)
        .select_related('servicio', 'profesional')
        .order_by('-fecha', '-hora')
    )
    estado = request.GET.get('estado')
    if estado:
        qs = qs.filter(estado=estado)
    return JsonResponse([_turno_dict(t) for t in qs], safe=False)


@require_http_methods(['GET'])
@requiere_admin
def turnos_admin(request):
    """GET /api/v2/turnos/ -> todos los turnos (solo admin)."""
    qs = Turno.objects.select_related(
        'servicio', 'profesional', 'usuario'
    ).order_by('-fecha', '-hora')

    estado = request.GET.get('estado')
    if estado:
        qs = qs.filter(estado=estado)
    fecha = request.GET.get('fecha')
    if fecha:
        try:
            qs = qs.filter(fecha=parse_fecha(fecha))
        except ValueError:
            return _error('Formato de fecha invalido.')
    fecha_desde = request.GET.get('fecha_desde')
    if fecha_desde:
        try:
            qs = qs.filter(fecha__gte=parse_fecha(fecha_desde))
        except ValueError:
            return _error('Formato de fecha_desde invalido.')
    fecha_hasta = request.GET.get('fecha_hasta')
    if fecha_hasta:
        try:
            qs = qs.filter(fecha__lte=parse_fecha(fecha_hasta))
        except ValueError:
            return _error('Formato de fecha_hasta invalido.')
    servicio = request.GET.get('servicio')
    if servicio:
        qs = qs.filter(servicio_id=servicio)
    profesional = request.GET.get('profesional')
    if profesional:
        qs = qs.filter(profesional_id=profesional)
    cliente = request.GET.get('cliente')
    if cliente:
        qs = qs.filter(cliente__icontains=cliente)

    return JsonResponse([_turno_dict(t) for t in qs], safe=False)


@require_http_methods(['GET'])
@requiere_admin
def profesionales_libres_view(request):
    """GET /api/v2/profesionales-libres/?fecha=&hora=&servicio="""
    fecha_txt = request.GET.get('fecha')
    hora_txt = request.GET.get('hora')
    servicio_id = request.GET.get('servicio')
    turno_id = request.GET.get('turno')
    if not fecha_txt or not hora_txt:
        return _error('Faltan los parametros fecha y hora.')
    try:
        fecha = parse_fecha(fecha_txt)
        hora = parse_hora(hora_txt)
    except ValueError:
        return _error('Fecha u hora invalida.')

    duracion = 30
    if servicio_id:
        servicio = Servicio.objects.filter(id=servicio_id).first()
        duracion = duracion_del_servicio(servicio)
    elif turno_id:
        turno = Turno.objects.filter(id=turno_id).first()
        if turno:
            duracion = turno.duracion_min

    libres = profesionales_libres(fecha, hora, duracion, excluir_id=turno_id)
    return JsonResponse([_profesional_dict(p) for p in libres], safe=False)


@csrf_exempt
@require_http_methods(['GET', 'PATCH', 'DELETE'])
@requiere_token
def turno_detalle(request, turno_id):
    """GET / PATCH / DELETE de un turno puntual."""
    turno = (
        Turno.objects.select_related('servicio', 'profesional')
        .filter(id=turno_id)
        .first()
    )
    if turno is None:
        return _error('El turno no existe.', status=404)

    usuario = request.usuario
    admin = es_admin(usuario)
    if not admin and turno.usuario_id != usuario.id:
        return _error('No podes acceder a este turno.', status=403)

    if request.method == 'GET':
        return JsonResponse(_turno_dict(turno))

    if turno.estado in ('completado', 'cancelado'):
        return _error('Este turno ya no se puede modificar.')

    if request.method == 'DELETE':
        turno.estado = 'cancelado'
        turno.save()
        return JsonResponse(_turno_dict(turno))

    body, error = _leer_body(request)
    if error:
        return error

    if not admin:
        if turno.estado != 'pendiente':
            return _error('Solo podes modificar turnos pendientes.')
        if 'servicio' in body or 'profesional' in body:
            return _error(
                'No podes cambiar el servicio ni el profesional.', status=403
            )

    # --- Servicio y profesional ---
    nuevo_servicio = turno.servicio
    if 'servicio' in body:
        nuevo_servicio = Servicio.objects.filter(
            id=body.get('servicio'), activo=True
        ).first()
        if nuevo_servicio is None:
            return _error('El servicio indicado no existe o esta inactivo.')

    nuevo_profesional = turno.profesional
    if 'profesional' in body:
        valor = body.get('profesional')
        if valor in (None, '', 0, '0'):
            nuevo_profesional = None
        else:
            nuevo_profesional = Profesional.objects.filter(
                id=valor, activo=True
            ).first()
            if nuevo_profesional is None:
                return _error('El profesional indicado no existe o esta inactivo.')

    # --- Fecha, hora y duracion ---
    nueva_fecha = turno.fecha
    nueva_hora = turno.hora
    try:
        if 'fecha' in body:
            nueva_fecha = parse_fecha(body.get('fecha'))
        if 'hora' in body:
            nueva_hora = parse_hora(body.get('hora'))
    except ValueError:
        return _error('Fecha u hora invalida. Usa YYYY-MM-DD y HH:MM.')

    duracion = (
        duracion_del_servicio(nuevo_servicio)
        if 'servicio' in body
        else turno.duracion_min
    )
    cambia_horario = (
        'fecha' in body or 'hora' in body or 'servicio' in body
    ) and (
        nueva_fecha != turno.fecha
        or nueva_hora != turno.hora
        or duracion != turno.duracion_min
    )

    # --- Estado ---
    nuevo_estado = body.get('estado', turno.estado)
    if nuevo_estado not in ESTADOS_VALIDOS:
        return _error('Estado invalido.')
    if not admin and nuevo_estado not in (turno.estado, 'cancelado'):
        return _error('No podes cambiar el estado a ese valor.')

    if (
        nuevo_profesional
        and turno.estado == 'pendiente'
        and 'estado' not in body
    ):
        nuevo_estado = 'confirmado'

    if (
        nuevo_estado != turno.estado
        and nuevo_estado not in TRANSICIONES.get(turno.estado, set())
    ):
        return _error(
            f'No se puede pasar de "{turno.estado}" a "{nuevo_estado}".'
        )

    # --- Validaciones de agenda ---
    turno.fecha = nueva_fecha
    turno.hora = nueva_hora
    turno.duracion_min = duracion
    turno.servicio = nuevo_servicio
    turno.profesional = nuevo_profesional

    if cambia_horario:
        ok, mensaje = validar_reprogramacion(turno, nueva_fecha, nueva_hora)
        if not ok:
            return _error(mensaje)
    if nuevo_profesional is not None:
        libres = profesionales_libres(
            nueva_fecha, nueva_hora, duracion, excluir_id=turno.id
        )
        if nuevo_profesional.id not in [p.id for p in libres]:
            return _error('El profesional no esta disponible en ese horario.')

    if 'motivo' in body:
        turno.motivo = (body.get('motivo') or '').strip()

    turno.estado = nuevo_estado
    turno.save()
    return JsonResponse(_turno_dict(turno))


# ---------------------------------------------------------------------------
# Catalogos (solo administrador)
# ---------------------------------------------------------------------------
@csrf_exempt
@require_http_methods(['GET', 'POST'])
@requiere_admin
def admin_servicios(request):
    if request.method == 'GET':
        data = [_servicio_dict(s) for s in Servicio.objects.all()]
        return JsonResponse(data, safe=False)

    body, error = _leer_body(request)
    if error:
        return error
    nombre = (body.get('nombre') or '').strip()
    if not nombre:
        return _error('El nombre del servicio es obligatorio.')
    try:
        duracion = int(body.get('duracion_min') or 30)
    except (TypeError, ValueError):
        return _error('La duracion debe ser un numero entero.')
    if duracion <= 0:
        return _error('La duracion debe ser mayor a cero.')

    servicio = Servicio.objects.create(
        nombre=nombre,
        descripcion=(body.get('descripcion') or '').strip(),
        duracion_min=duracion,
        precio=body.get('precio') or 0,
        activo=bool(body.get('activo', True)),
    )
    return JsonResponse(_servicio_dict(servicio), status=201)


@csrf_exempt
@require_http_methods(['PATCH', 'DELETE'])
@requiere_admin
def admin_servicio_detalle(request, servicio_id):
    servicio = Servicio.objects.filter(id=servicio_id).first()
    if servicio is None:
        return _error('El servicio no existe.', status=404)

    if request.method == 'DELETE':
        servicio.activo = False
        servicio.save(update_fields=['activo'])
        return JsonResponse(_servicio_dict(servicio))

    body, error = _leer_body(request)
    if error:
        return error
    if 'nombre' in body:
        nombre = (body.get('nombre') or '').strip()
        if not nombre:
            return _error('El nombre no puede quedar vacio.')
        servicio.nombre = nombre
    if 'descripcion' in body:
        servicio.descripcion = (body.get('descripcion') or '').strip()
    if 'duracion_min' in body:
        try:
            servicio.duracion_min = int(body.get('duracion_min'))
        except (TypeError, ValueError):
            return _error('La duracion debe ser un numero entero.')
    if 'precio' in body:
        servicio.precio = body.get('precio') or 0
    if 'activo' in body:
        servicio.activo = bool(body.get('activo'))
    servicio.save()
    return JsonResponse(_servicio_dict(servicio))


@csrf_exempt
@require_http_methods(['GET', 'POST'])
@requiere_admin
def admin_profesionales(request):
    if request.method == 'GET':
        data = [_profesional_dict(p) for p in Profesional.objects.all()]
        return JsonResponse(data, safe=False)

    body, error = _leer_body(request)
    if error:
        return error
    nombre = (body.get('nombre') or '').strip()
    if not nombre:
        return _error('El nombre del profesional es obligatorio.')

    profesional = Profesional.objects.create(
        nombre=nombre,
        especialidad=(body.get('especialidad') or '').strip(),
        activo=bool(body.get('activo', True)),
    )
    return JsonResponse(_profesional_dict(profesional), status=201)


@csrf_exempt
@require_http_methods(['PATCH', 'DELETE'])
@requiere_admin
def admin_profesional_detalle(request, profesional_id):
    profesional = Profesional.objects.filter(id=profesional_id).first()
    if profesional is None:
        return _error('El profesional no existe.', status=404)

    if request.method == 'DELETE':
        profesional.activo = False
        profesional.save(update_fields=['activo'])
        return JsonResponse(_profesional_dict(profesional))

    body, error = _leer_body(request)
    if error:
        return error
    if 'nombre' in body:
        nombre = (body.get('nombre') or '').strip()
        if not nombre:
            return _error('El nombre no puede quedar vacio.')
        profesional.nombre = nombre
    if 'especialidad' in body:
        profesional.especialidad = (body.get('especialidad') or '').strip()
    if 'activo' in body:
        profesional.activo = bool(body.get('activo'))
    profesional.save()
    return JsonResponse(_profesional_dict(profesional))


@csrf_exempt
@require_http_methods(['GET', 'POST'])
@requiere_admin
def admin_horarios(request):
    if request.method == 'GET':
        data = [_horario_dict(h) for h in HorarioAtencion.objects.all()]
        return JsonResponse(data, safe=False)

    body, error = _leer_body(request)
    if error:
        return error
    try:
        dia = int(body.get('dia_semana'))
        inicio = parse_hora(body.get('hora_inicio'))
        fin = parse_hora(body.get('hora_fin'))
    except (TypeError, ValueError):
        return _error('Dia, hora_inicio y hora_fin son obligatorios y validos.')
    if dia < 0 or dia > 6:
        return _error('El dia debe estar entre 0 (lunes) y 6 (domingo).')
    if inicio >= fin:
        return _error('La hora de inicio debe ser anterior a la de fin.')

    horario = HorarioAtencion.objects.create(
        dia_semana=dia,
        hora_inicio=inicio,
        hora_fin=fin,
        activo=bool(body.get('activo', True)),
    )
    return JsonResponse(_horario_dict(horario), status=201)


@csrf_exempt
@require_http_methods(['PATCH', 'DELETE'])
@requiere_admin
def admin_horario_detalle(request, horario_id):
    horario = HorarioAtencion.objects.filter(id=horario_id).first()
    if horario is None:
        return _error('El horario no existe.', status=404)

    if request.method == 'DELETE':
        horario.activo = False
        horario.save(update_fields=['activo'])
        return JsonResponse(_horario_dict(horario))

    body, error = _leer_body(request)
    if error:
        return error
    try:
        if 'dia_semana' in body:
            horario.dia_semana = int(body.get('dia_semana'))
        if 'hora_inicio' in body:
            horario.hora_inicio = parse_hora(body.get('hora_inicio'))
        if 'hora_fin' in body:
            horario.hora_fin = parse_hora(body.get('hora_fin'))
    except (TypeError, ValueError):
        return _error('Dia u horas invalidas.')
    if horario.hora_inicio >= horario.hora_fin:
        return _error('La hora de inicio debe ser anterior a la de fin.')
    if 'activo' in body:
        horario.activo = bool(body.get('activo'))
    horario.save()
    return JsonResponse(_horario_dict(horario))


# ---------------------------------------------------------------------------
# Resumen para el panel del administrador
# ---------------------------------------------------------------------------
@require_http_methods(['GET'])
@requiere_admin
def resumen_admin(request):
    from datetime import date as fecha_actual

    hoy = fecha_actual.today()
    return JsonResponse(
        {
            'pendientes': Turno.objects.filter(estado='pendiente').count(),
            'confirmados': Turno.objects.filter(estado='confirmado').count(),
            'completados': Turno.objects.filter(estado='completado').count(),
            'cancelados': Turno.objects.filter(estado='cancelado').count(),
            'hoy': Turno.objects.filter(fecha=hoy).exclude(
                estado='cancelado'
            ).count(),
            'profesionales_activos': Profesional.objects.filter(
                activo=True
            ).count(),
            'servicios_activos': Servicio.objects.filter(activo=True).count(),
        }
    )


@csrf_exempt
def turnos_v2(request):
    """GET = listado admin / POST = alta de turno por el cliente."""
    if request.method == 'POST':
        return crear_turno(request)
    return turnos_admin(request)






