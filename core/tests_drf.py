"""Pruebas de aceptacion del contrato DRF + JWT + sala unica."""

from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .auth import obtener_perfil
from .models import Sala


class BaseDRFTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sala = Sala.objects.create(
            nombre='Sala principal', capacidad=1, activa=True
        )
        cls.cliente = User.objects.create_user(
            username='cliente1', password='ClaveSegura123', first_name='Cliente Uno'
        )
        obtener_perfil(cls.cliente)
        cls.otro = User.objects.create_user(
            username='cliente2', password='ClaveSegura123', first_name='Cliente Dos'
        )
        obtener_perfil(cls.otro)
        cls.admin = User.objects.create_superuser(
            username='admin1', password='AdminSegura123', email='admin@test.local'
        )
        obtener_perfil(cls.admin)

    def setUp(self):
        self.fecha = timezone.localdate() + timedelta(days=7)

    def access(self, usuario):
        return str(RefreshToken.for_user(usuario).access_token)

    def autenticar(self, usuario):
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {self.access(usuario)}'
        )

    def crear_reserva(
        self,
        usuario=None,
        inicio='10:00',
        fin='11:00',
        fecha=None,
        **extra,
    ):
        self.autenticar(usuario or self.cliente)
        data = {
            'fecha': (fecha or self.fecha).isoformat(),
            'hora_inicio': inicio,
            'hora_fin': fin,
            'motivo': 'Reunion',
        }
        data.update(extra)
        return self.client.post('/api/reservas/', data, format='json')

    def crear_reserva_ok(self, usuario=None, inicio='10:00', fin='11:00'):
        respuesta = self.crear_reserva(usuario, inicio, fin)
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        return respuesta.data


class AutenticacionJWTTest(BaseDRFTest):
    def test_registro_devuelve_access_refresh_y_usuario(self):
        self.client.credentials()
        respuesta = self.client.post(
            '/api/auth/register/',
            {
                'username': 'nuevo',
                'password': 'ClaveSegura123',
                'nombre': 'Nuevo Usuario',
                'email': 'nuevo@test.local',
            },
            format='json',
        )
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertIn('access', respuesta.data)
        self.assertIn('refresh', respuesta.data)
        self.assertEqual(respuesta.data['user']['rol'], 'cliente')

    def test_registro_password_debil_es_rechazado(self):
        self.client.credentials()
        respuesta = self.client.post(
            '/api/auth/register/',
            {'username': 'debil', 'password': '12345678'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('password', respuesta.data)

    def test_registro_usuario_repetido_es_rechazado(self):
        self.client.credentials()
        respuesta = self.client.post(
            '/api/auth/register/',
            {'username': 'cliente1', 'password': 'ClaveSegura123'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_login_devuelve_tokens_y_usuario(self):
        self.client.credentials()
        respuesta = self.client.post(
            '/api/auth/login/',
            {'username': 'cliente1', 'password': 'ClaveSegura123'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertIn('access', respuesta.data)
        self.assertIn('refresh', respuesta.data)
        self.assertEqual(respuesta.data['user']['username'], 'cliente1')

    def test_login_incorrecto_devuelve_401(self):
        self.client.credentials()
        respuesta = self.client.post(
            '/api/auth/login/',
            {'username': 'cliente1', 'password': 'incorrecta'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 401)
        self.assertIn('detail', respuesta.data)

    def test_endpoint_protegido_sin_token_devuelve_401(self):
        self.client.credentials()
        respuesta = self.client.get('/api/reservas/')
        self.assertEqual(respuesta.status_code, 401)

    def test_refresh_renueva_access_y_logout_lo_invalida(self):
        self.client.credentials()
        login = self.client.post(
            '/api/auth/login/',
            {'username': 'cliente1', 'password': 'ClaveSegura123'},
            format='json',
        )
        refresh = login.data['refresh']
        access = login.data['access']

        renovado = self.client.post(
            '/api/auth/refresh/', {'refresh': refresh}, format='json'
        )
        self.assertEqual(renovado.status_code, 200, renovado.data)
        nuevo_refresh = renovado.data['refresh']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        logout = self.client.post(
            '/api/auth/logout/', {'refresh': nuevo_refresh}, format='json'
        )
        self.assertEqual(logout.status_code, 204, logout.data)

        self.client.credentials()
        revocado = self.client.post(
            '/api/auth/refresh/', {'refresh': nuevo_refresh}, format='json'
        )
        self.assertEqual(revocado.status_code, 401)

    def test_perfil_se_consulta_y_actualiza(self):
        self.autenticar(self.cliente)
        consulta = self.client.get('/api/perfil/')
        self.assertEqual(consulta.status_code, 200)
        self.assertEqual(consulta.data['username'], 'cliente1')

        actualizacion = self.client.patch(
            '/api/perfil/',
            {'telefono': '3511234567', 'nombre': 'Cliente Actualizado'},
            format='json',
        )
        self.assertEqual(actualizacion.status_code, 200, actualizacion.data)
        self.assertEqual(actualizacion.data['telefono'], '3511234567')
        self.assertEqual(actualizacion.data['nombre'], 'Cliente Actualizado')


class ReservaTest(BaseDRFTest):
    def test_crear_reserva_propia(self):
        respuesta = self.crear_reserva()
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['estado'], 'pendiente')
        self.assertEqual(respuesta.data['hora_inicio'], '10:00')
        self.assertEqual(respuesta.data['hora_fin'], '11:00')
        self.assertEqual(respuesta.data['usuario'], self.cliente.id)
        self.assertEqual(respuesta.data['sala_nombre'], 'Sala principal')

    def test_sala_unica_no_permite_solapamiento(self):
        self.crear_reserva_ok()
        respuesta = self.crear_reserva(self.otro, '10:30', '11:30')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('hora_inicio', respuesta.data)

    def test_horarios_adyacentes_si_se_permiten(self):
        self.crear_reserva_ok(inicio='10:00', fin='11:00')
        respuesta = self.crear_reserva(self.otro, '11:00', '12:00')
        self.assertEqual(respuesta.status_code, 201, respuesta.data)

    def test_hora_fin_debe_ser_posterior(self):
        respuesta = self.crear_reserva(inicio='11:00', fin='10:00')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('hora_fin', respuesta.data)

    def test_no_permite_fechas_pasadas(self):
        ayer = timezone.localdate() - timedelta(days=1)
        respuesta = self.crear_reserva(fecha=ayer)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('fecha', respuesta.data)

    def test_cliente_solo_ve_sus_reservas(self):
        self.crear_reserva_ok(self.cliente, '10:00', '11:00')
        self.crear_reserva_ok(self.otro, '12:00', '13:00')

        self.autenticar(self.cliente)
        lista = self.client.get('/api/reservas/')
        self.assertEqual(lista.status_code, 200)
        self.assertEqual(len(lista.data), 1)
        self.assertEqual(lista.data[0]['usuario'], self.cliente.id)

    def test_admin_ve_todas_las_reservas(self):
        self.crear_reserva_ok(self.cliente, '10:00', '11:00')
        self.crear_reserva_ok(self.otro, '12:00', '13:00')

        self.autenticar(self.admin)
        lista = self.client.get('/api/reservas/')
        self.assertEqual(lista.status_code, 200)
        self.assertEqual(len(lista.data), 2)

    def test_cliente_no_puede_ver_reserva_ajena(self):
        reserva = self.crear_reserva_ok()
        self.autenticar(self.otro)
        detalle = self.client.get(f"/api/reservas/{reserva['id']}/")
        self.assertEqual(detalle.status_code, 404)

    def test_cliente_puede_cancelar_su_reserva(self):
        reserva = self.crear_reserva_ok()
        self.autenticar(self.cliente)
        respuesta = self.client.patch(
            f"/api/reservas/{reserva['id']}/",
            {'estado': 'cancelada'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data['estado'], 'cancelada')

    def test_reserva_cancelada_libera_el_horario(self):
        reserva = self.crear_reserva_ok()
        self.autenticar(self.cliente)
        self.client.patch(
            f"/api/reservas/{reserva['id']}/",
            {'estado': 'cancelada'},
            format='json',
        )
        respuesta = self.crear_reserva(self.otro, '10:00', '11:00')
        self.assertEqual(respuesta.status_code, 201, respuesta.data)

    def test_cliente_no_puede_confirmar_su_reserva(self):
        reserva = self.crear_reserva_ok()
        self.autenticar(self.cliente)
        respuesta = self.client.patch(
            f"/api/reservas/{reserva['id']}/",
            {'estado': 'confirmado'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_admin_confirma_y_completa_reserva(self):
        reserva = self.crear_reserva_ok()
        self.autenticar(self.admin)
        confirmada = self.client.patch(
            f"/api/reservas/{reserva['id']}/",
            {'estado': 'confirmado'},
            format='json',
        )
        self.assertEqual(confirmada.status_code, 200, confirmada.data)
        completada = self.client.patch(
            f"/api/reservas/{reserva['id']}/",
            {'estado': 'completada'},
            format='json',
        )
        self.assertEqual(completada.status_code, 200, completada.data)
        self.assertEqual(completada.data['estado'], 'completada')

    def test_json_invalido_devuelve_400_y_no_500(self):
        self.autenticar(self.cliente)
        respuesta = self.client.post(
            '/api/reservas/',
            data='{"fecha": ',
            content_type='application/json',
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('detail', respuesta.data)


class UsuariosAdminTest(BaseDRFTest):
    def test_cliente_no_puede_listar_usuarios(self):
        self.autenticar(self.cliente)
        respuesta = self.client.get('/api/usuarios/')
        self.assertEqual(respuesta.status_code, 403)

    def test_admin_lista_y_desactiva_usuario(self):
        self.autenticar(self.admin)
        lista = self.client.get('/api/usuarios/')
        self.assertEqual(lista.status_code, 200)
        self.assertGreaterEqual(len(lista.data), 3)

        respuesta = self.client.patch(
            f'/api/usuarios/{self.otro.id}/',
            {'is_active': False},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertFalse(respuesta.data['is_active'])

        self.client.credentials()
        login = self.client.post(
            '/api/auth/login/',
            {'username': 'cliente2', 'password': 'ClaveSegura123'},
            format='json',
        )
        self.assertEqual(login.status_code, 401)

    def test_admin_no_puede_desactivarse_a_si_mismo(self):
        self.autenticar(self.admin)
        respuesta = self.client.patch(
            f'/api/usuarios/{self.admin.id}/',
            {'is_active': False},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_servicios_sigue_siendo_publico(self):
        self.client.credentials()
        respuesta = self.client.get('/api/servicios/')
        self.assertEqual(respuesta.status_code, 200)
