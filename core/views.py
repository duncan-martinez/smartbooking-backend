import json
from datetime import datetime

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Servicio, Turno


def _servicio_to_dict(s):
    return {
        'id': s.id,
        'nombre': s.nombre,
        'descripcion': s.descripcion,
        'duracion_min': s.duracion_min,
        'precio': float(s.precio),
    }


def _turno_to_dict(t):
    return {
        'id': t.id,
        'servicio': t.servicio.id if t.servicio else None,
        'servicio_nombre': t.servicio.nombre if t.servicio else 'Sin servicio',
        'cliente': t.cliente,
        'fecha': t.fecha.isoformat() if t.fecha else None,
        'hora': t.hora.strftime('%H:%M') if t.hora else None,
        'motivo': t.motivo,
        'estado': t.estado,
    }


@require_http_methods(['GET'])
def lista_servicios(request):
    """GET /api/servicios/ -> lista de servicios disponibles."""
    data = [_servicio_to_dict(s) for s in Servicio.objects.all()]
    return JsonResponse(data, safe=False)


@csrf_exempt
@require_http_methods(['GET', 'POST'])
def lista_turnos(request):
    """GET /api/turnos/ -> lista de turnos. POST /api/turnos/ -> crea un turno."""
    if request.method == 'GET':
        data = [_turno_to_dict(t) for t in Turno.objects.all()]
        return JsonResponse(data, safe=False)

    # POST: crear turno nuevo
    try:
        body = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON invalido'}, status=400)

    cliente = (body.get('cliente') or '').strip()
    fecha = body.get('fecha')
    hora = body.get('hora')
    servicio_id = body.get('servicio')
    motivo = body.get('motivo', '')

    if not cliente or not fecha or not hora:
        return JsonResponse(
            {'error': 'Faltan campos obligatorios: cliente, fecha, hora'},
            status=400,
        )

    try:
        fecha_obj = datetime.strptime(fecha, '%Y-%m-%d').date()
        hora_obj = datetime.strptime(hora, '%H:%M').time()
    except ValueError:
        return JsonResponse(
            {'error': 'Formato de fecha (YYYY-MM-DD) u hora (HH:MM) invalido'},
            status=400,
        )

    servicio_obj = None
    if servicio_id:
        servicio_obj = Servicio.objects.filter(id=servicio_id).first()

    turno = Turno.objects.create(
        servicio=servicio_obj,
        cliente=cliente,
        fecha=fecha_obj,
        hora=hora_obj,
        motivo=motivo,
        estado='pendiente',
    )
    return JsonResponse(_turno_to_dict(turno), status=201)

