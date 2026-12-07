from django.urls import path

from . import views

urlpatterns = [
    path('servicios/', views.lista_servicios, name='lista_servicios'),
    path('turnos/', views.lista_turnos, name='lista_turnos'),
]
