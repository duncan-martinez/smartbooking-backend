import json
from datetime import date, time, timedelta

from django.contrib.auth.models import User
from django.test import TestCase

from .models import HorarioAtencion, Profesional, Servicio, Turno


def proximo_lunes():
    hoy = date.today()
    dias = (0 - hoy.weekday()) % 7
    if dias == 0:
        dias = 7
    return hoy + timedelta(days=dias)


class BaseApiTest(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(
            nombre='Corte de pelo', duracion_min=30, precio=5000
        )
        self.profesional = Profesional.objects.create(nombre='Ana Gomez')
        HorarioAtencion.objects.create(
            dia_semana=0, hora_inicio=time(9, 0), hora_fin=time(18, 0)
        )
        self.lunes = proximo_lunes()

    def post_json(self, url, data, token=None):
        extra = {}
        if token:
            extra['HTTP_AUTHORIZATION'] = f'Token {token}'
        return self.client.post(
            url,
            data=json.dumps(data),
            content_type='application/json',
            **extra,
        )

    def patch_json(self, url, data, token=None):
        extra = {}
        if token:
            extra['HTTP_AUTHORIZATION'] = f'Token {token}'
        return self.client.patch(
            url,
            data=json.dumps(data),
            content_type='application/json',
            **extra,
        )

    def get_json(self, url, token=None):
        extra = {}
        if token:
            extra['HTTP_AUTHORIZATION'] = f'Token {token}'
        return self.client.get(url, **extra)

    def registrar_cliente(self, username='cliente1'):
        respuesta = self.post_json(
            '/api/v2/auth/registro/',
            {'username': username, 'password': 'secreto123', 'nombre': 'Cliente Uno'},
        )
        self.assertEqual(respuesta.status_code, 201)
        return respuesta.json()['token']

    def login_admin(self, username='admin_test'):
        User.objects.create_superuser(
            username=username, password='admin12345', email='a@a.com'
        )
        respuesta = self.post_json(
            '/api/v2/auth/login/',
            {'username': username, 'password': 'admin12345'},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()['usuario']['rol'], 'admin')
        return respuesta.json()['token']


class AutenticacionTests(BaseApiTest):
    def test_registro_crea_cliente_y_devuelve_token(self):
        respuesta = self.post_json(
            '/api/v2/auth/registro/',
            {'username': 'nuevo', 'password': 'secreto123', 'nombre': 'Nuevo'},
        )
        self.assertEqual(respuesta.status_code, 201)
        cuerpo = respuesta.json()
        self.assertTrue(cuerpo['token'])
        self.assertEqual(cuerpo['usuario']['rol'], 'cliente')
        self.assertFalse(cuerpo['usuario']['es_admin'])

    def test_registro_usuario_repetido(self):
        self.registrar_cliente('repetido')
        respuesta = self.post_json(
            '/api/v2/auth/registro/',
            {'username': 'repetido', 'password': 'secreto123'},
        )
        self.assertEqual(respuesta.status_code, 409)

    def test_login_incorrecto(self):
        self.registrar_cliente()
        respuesta = self.post_json(
            '/api/v2/auth/login/',
            {'username': 'cliente1', 'password': 'incorrecta'},
        )
        self.assertEqual(respuesta.status_code, 401)

    def test_login_admin(self):
        token = self.login_admin()
        perfil = self.get_json('/api/v2/auth/perfil/', token)
        self.assertEqual(perfil.status_code, 200)
        self.assertEqual(perfil.json()['rol'], 'admin')

    def test_endpoint_protegido_sin_token(self):
        respuesta = self.get_json('/api/v2/mis-turnos/')
        self.assertEqual(respuesta.status_code, 401)


class TurnoTests(BaseApiTest):
    def crear_turno(self, token, hora='10:00', fecha=None, servicio=None):
        return self.post_json(
            '/api/v2/turnos/',
            {
                'servicio': (servicio or self.servicio).id,
                'fecha': (fecha or self.lunes).isoformat(),
                'hora': hora,
                'motivo': 'Motivo de prueba',
            },
            token,
        )

    def test_cliente_crea_turno_pendiente(self):
        token = self.registrar_cliente()
        respuesta = self.crear_turno(token)
        self.assertEqual(respuesta.status_code, 201)
        cuerpo = respuesta.json()
        self.assertEqual(cuerpo['estado'], 'pendiente')
        self.assertEqual(cuerpo['cliente'], 'Cliente Uno')
        self.assertEqual(cuerpo['duracion_min'], 30)
        self.assertIsNone(cuerpo['profesional'])

    def test_cliente_ve_solo_sus_turnos(self):
        token_uno = self.registrar_cliente('cliente1')
        token_dos = self.registrar_cliente('cliente2')
        self.crear_turno(token_uno, '10:00')
        self.crear_turno(token_dos, '11:00')

        lista_uno = self.get_json('/api/v2/mis-turnos/', token_uno).json()
        lista_dos = self.get_json('/api/v2/mis-turnos/', token_dos).json()
        self.assertEqual(len(lista_uno), 1)
        self.assertEqual(len(lista_dos), 1)
        self.assertEqual(lista_uno[0]['hora'], '10:00')
        self.assertEqual(lista_dos[0]['hora'], '11:00')

    def test_turno_fuera_de_horario(self):
        token = self.registrar_cliente()
        respuesta = self.crear_turno(token, '20:00')
        self.assertEqual(respuesta.status_code, 400)

    def test_cliente_no_puede_asignar_profesional(self):
        token = self.registrar_cliente()
        turno = self.crear_turno(token).json()
        respuesta = self.patch_json(
            f"/api/v2/turnos/{turno['id']}/",
            {'profesional': self.profesional.id},
            token,
        )
        self.assertEqual(respuesta.status_code, 403)

    def test_admin_asigna_profesional_y_confirma(self):
        token_cliente = self.registrar_cliente()
        token_admin = self.login_admin()
        turno = self.crear_turno(token_cliente).json()

        respuesta = self.patch_json(
            f"/api/v2/turnos/{turno['id']}/",
            {'profesional': self.profesional.id},
            token_admin,
        )
        self.assertEqual(respuesta.status_code, 200)
        cuerpo = respuesta.json()
        self.assertEqual(cuerpo['estado'], 'confirmado')
        self.assertEqual(cuerpo['profesional'], self.profesional.id)
        self.assertEqual(cuerpo['profesional_nombre'], 'Ana Gomez')

    def test_no_se_puede_asignar_profesional_ocupado(self):
        otro = Profesional.objects.create(nombre='Carlos Diaz')
        token_cliente = self.registrar_cliente()
        token_admin = self.login_admin()
        turno_uno = self.crear_turno(token_cliente, '10:00').json()
        turno_dos = self.crear_turno(token_cliente, '10:00').json()

        self.patch_json(
            f"/api/v2/turnos/{turno_uno['id']}/",
            {'profesional': self.profesional.id},
            token_admin,
        )
        respuesta = self.patch_json(
            f"/api/v2/turnos/{turno_dos['id']}/",
            {'profesional': self.profesional.id},
            token_admin,
        )
        self.assertEqual(respuesta.status_code, 400)

        # El otro profesional si esta libre.
        respuesta_ok = self.patch_json(
            f"/api/v2/turnos/{turno_dos['id']}/",
            {'profesional': otro.id},
            token_admin,
        )
        self.assertEqual(respuesta_ok.status_code, 200)

    def test_disponibilidad_excluye_horario_ocupado(self):
        token = self.registrar_cliente()
        self.crear_turno(token, '10:00')

        respuesta = self.get_json(
            f'/api/v2/disponibilidad/?fecha={self.lunes.isoformat()}'
            f'&servicio={self.servicio.id}',
            token,
        )
        self.assertEqual(respuesta.status_code, 200)
        slots = respuesta.json()['slots']
        self.assertNotIn('10:00', slots)
        self.assertIn('11:00', slots)

    def test_cliente_cancela_su_turno(self):
        token_uno = self.registrar_cliente('cliente1')
        token_dos = self.registrar_cliente('cliente2')
        turno = self.crear_turno(token_uno).json()

        ajeno = self.client.delete(
            f"/api/v2/turnos/{turno['id']}/",
            HTTP_AUTHORIZATION=f'Token {token_dos}',
        )
        self.assertEqual(ajeno.status_code, 403)

        propio = self.client.delete(
            f"/api/v2/turnos/{turno['id']}/",
            HTTP_AUTHORIZATION=f'Token {token_uno}',
        )
        self.assertEqual(propio.status_code, 200)
        self.assertEqual(propio.json()['estado'], 'cancelado')

    def test_cliente_reprograma_turno_pendiente(self):
        token = self.registrar_cliente()
        turno = self.crear_turno(token, '10:00').json()
        respuesta = self.patch_json(
            f"/api/v2/turnos/{turno['id']}/",
            {'hora': '11:00'},
            token,
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()['hora'], '11:00')

    def test_transicion_de_estado_invalida(self):
        token_cliente = self.registrar_cliente()
        token_admin = self.login_admin()
        turno = self.crear_turno(token_cliente).json()
        respuesta = self.patch_json(
            f"/api/v2/turnos/{turno['id']}/",
            {'estado': 'completado'},
            token_admin,
        )
        self.assertEqual(respuesta.status_code, 400)


