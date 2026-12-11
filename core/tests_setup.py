"""Pruebas del arranque automatico (clon nuevo -> pull -> doble clic).

Comprueban que, despues de correr ``seed_data``, el sistema queda usable:
backend nuevo detectado por /api/health/, login demo funcionando y la ruta
legada /api/turnos/ disponible para el APK anterior.
"""

from django.core.cache import cache
from django.core.management import call_command
from rest_framework.test import APITestCase

from .management.commands.seed_data import CLAVE_ADMIN, CLAVE_CLIENTE


class ArranqueAutomaticoTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_data', verbosity=0)

    def setUp(self):
        # Reinicia el contador del throttle de login entre tests.
        cache.clear()

    def test_health_es_publico_y_avisa_la_version_de_la_api(self):
        self.client.credentials()
        respuesta = self.client.get('/api/health/')
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data['status'], 'ok')
        self.assertEqual(respuesta.data['database'], 'ok')
        self.assertEqual(respuesta.data['login'], '/api/auth/login/')
        self.assertIn('auth/login/', respuesta.data['routes'])

    def test_login_del_admin_demo(self):
        self.client.credentials()
        respuesta = self.client.post(
            '/api/auth/login/',
            {'username': 'admin', 'password': CLAVE_ADMIN},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertIn('access', respuesta.data)
        self.assertTrue(respuesta.data['user']['es_admin'])

    def test_login_del_cliente_demo(self):
        self.client.credentials()
        respuesta = self.client.post(
            '/api/auth/login/',
            {'username': 'cliente', 'password': CLAVE_CLIENTE},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data['user']['rol'], 'cliente')

    def test_seed_restablece_las_claves_demo(self):
        from django.contrib.auth.models import User

        admin = User.objects.get(username='admin')
        admin.set_password('otra_clave_cualquiera')
        admin.save()

        call_command('seed_data', verbosity=0)

        self.client.credentials()
        respuesta = self.client.post(
            '/api/auth/login/',
            {'username': 'admin', 'password': CLAVE_ADMIN},
            format='json',
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.data)

    def test_ruta_legada_turnos_sigue_disponible(self):
        self.client.credentials()
        respuesta = self.client.get('/api/turnos/')
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertGreaterEqual(len(datos), 2)
