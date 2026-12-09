"""Reglas de agenda: horarios, disponibilidad y solapamiento de turnos."""

from datetime import date, datetime, time, timedelta

from .models import HorarioAtencion, Profesional, Turno

PASO_MINUTOS = 30
ESTADOS_QUE_OCUPAN = ('pendiente', 'confirmado')
ESTADOS_VIGENTES = ('pendiente', 'confirmado', 'completado')

# Horario por defecto si todavia no se configuro ninguno en la base.
_HORARIO_POR_DEFECTO = {
    0: (time(9, 0), time(18, 0)),
    1: (time(9, 0), time(18, 0)),
    2: (time(9, 0), time(18, 0)),
    3: (time(9, 0), time(18, 0)),
    4: (time(9, 0), time(18, 0)),
    5: (time(9, 0), time(13, 0)),
}


def parse_fecha(valor):
    """Convierte 'YYYY-MM-DD' a date. Lanza ValueError si es invalida."""
    if isinstance(valor, date):
        return valor
    return datetime.strptime(str(valor).strip(), '%Y-%m-%d').date()


def parse_hora(valor):
    """Convierte 'HH:MM' o 'HH:MM:SS' a time. Lanza ValueError si es invalida."""
    if isinstance(valor, time):
        return valor
    texto = str(valor).strip()
    for formato in ('%H:%M', '%H:%M:%S'):
        try:
            return datetime.strptime(texto, formato).time()
        except ValueError:
            continue
    raise ValueError('La hora debe tener formato HH:MM')


def rango(fecha, hora, duracion_min):
    inicio = datetime.combine(fecha, hora)
    fin = inicio + timedelta(minutes=duracion_min or 30)
    return inicio, fin


def se_solapan(inicio_a, fin_a, inicio_b, fin_b):
    return inicio_a < fin_b and inicio_b < fin_a


def duracion_del_servicio(servicio):
    if servicio and servicio.duracion_min:
        return int(servicio.duracion_min)
    return 30


def capacidad_agenda():
    """Cuantos turnos pueden coexistir en el mismo horario.

    Se usa la cantidad de profesionales activos (minimo 1).
    """
    total = Profesional.objects.filter(activo=True).count()
    return max(1, total)


def horarios_del_dia(fecha):
    """Devuelve [(hora_inicio, hora_fin)] para el dia de la semana de fecha."""
    franjas = list(
        HorarioAtencion.objects.filter(
            dia_semana=fecha.weekday(), activo=True
        ).values_list('hora_inicio', 'hora_fin')
    )
    if franjas:
        return franjas
    por_defecto = _HORARIO_POR_DEFECTO.get(fecha.weekday())
    return [por_defecto] if por_defecto else []


def turnos_del_dia(fecha, excluir_id=None):
    qs = Turno.objects.filter(fecha=fecha, estado__in=ESTADOS_QUE_OCUPAN)
    if excluir_id:
        qs = qs.exclude(id=excluir_id)
    return qs


def contar_solapamientos(fecha, hora, duracion_min, excluir_id=None):
    inicio, fin = rango(fecha, hora, duracion_min)
    total = 0
    for turno in turnos_del_dia(fecha, excluir_id):
        otro_inicio, otro_fin = rango(
            turno.fecha, turno.hora, turno.duracion_min
        )
        if se_solapan(inicio, fin, otro_inicio, otro_fin):
            total += 1
    return total




def generar_slots(fecha, duracion_min):
    """Lista de horarios disponibles ('HH:MM') para una fecha y duracion."""
    slots = []
    capacidad = capacidad_agenda()
    for hora_inicio, hora_fin in horarios_del_dia(fecha):
        actual = datetime.combine(fecha, hora_inicio)
        limite = datetime.combine(fecha, hora_fin)
        while actual + timedelta(minutes=duracion_min) <= limite:
            hora_slot = actual.time()
            if not slot_en_pasado(fecha, hora_slot):
                ocupados = contar_solapamientos(fecha, hora_slot, duracion_min)
                if ocupados < capacidad:
                    slots.append(hora_slot.strftime('%H:%M'))
            actual += timedelta(minutes=PASO_MINUTOS)
    return slots


def profesionales_libres(fecha, hora, duracion_min, excluir_id=None):
    """Profesionales activos que no tienen otro turno en ese rango."""
    inicio, fin = rango(fecha, hora, duracion_min)
    ocupados_ids = set()
    qs = Turno.objects.filter(
        fecha=fecha,
        profesional__isnull=False,
        estado__in=ESTADOS_VIGENTES,
    )
    if excluir_id:
        qs = qs.exclude(id=excluir_id)
    for turno in qs:
        otro_inicio, otro_fin = rango(
            turno.fecha, turno.hora, turno.duracion_min
        )
        if se_solapan(inicio, fin, otro_inicio, otro_fin):
            ocupados_ids.add(turno.profesional_id)
    return list(
        Profesional.objects.filter(activo=True).exclude(id__in=ocupados_ids)
    )


def validar_nuevo_turno(fecha, hora, duracion_min):
    """Devuelve (ok, mensaje) para aceptar un turno nuevo."""
    if fecha < date.today():
        return False, 'No se pueden reservar turnos en fechas pasadas.'
    if slot_en_pasado(fecha, hora):
        return False, 'Ese horario ya paso. Elegi otro.'
    if not esta_dentro_de_horario(fecha, hora, duracion_min):
        return False, 'Ese horario esta fuera del horario de atencion.'
    if contar_solapamientos(fecha, hora, duracion_min) >= capacidad_agenda():
        return False, 'Ese horario ya no esta disponible. Elegi otro.'
    return True, ''


def validar_reprogramacion(turno, nueva_fecha, nueva_hora):
    duracion = turno.duracion_min or 30
    if nueva_fecha < date.today():
        return False, 'No se pueden reprogramar turnos a fechas pasadas.'
    if slot_en_pasado(nueva_fecha, nueva_hora):
        return False, 'Ese horario ya paso. Elegi otro.'
    if not esta_dentro_de_horario(nueva_fecha, nueva_hora, duracion):
        return False, 'Ese horario esta fuera del horario de atencion.'
    if contar_solapamientos(
        nueva_fecha, nueva_hora, duracion, excluir_id=turno.id
    ) >= capacidad_agenda():
        return False, 'Ese horario ya no esta disponible. Elegi otro.'
    # Si el turno ya tiene profesional, ese profesional tambien debe estar libre.
    if turno.profesional_id:
        libres = profesionales_libres(
            nueva_fecha, nueva_hora, duracion, excluir_id=turno.id
        )
        if turno.profesional_id not in [p.id for p in libres]:
            return False, (
                'El profesional asignado no esta disponible en ese horario.'
            )
    return True, ''

def esta_dentro_de_horario(fecha, hora, duracion_min):
    inicio, fin = rango(fecha, hora, duracion_min)
    for hora_inicio, hora_fin in horarios_del_dia(fecha):
        desde = datetime.combine(fecha, hora_inicio)
        hasta = datetime.combine(fecha, hora_fin)
        if inicio >= desde and fin <= hasta:
            return True
    return False


def slot_en_pasado(fecha, hora):
    ahora = datetime.now()
    return datetime.combine(fecha, hora) <= ahora
