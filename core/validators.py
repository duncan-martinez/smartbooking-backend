"""Validadores de seguridad reutilizables por los serializers."""

from django.core.exceptions import ValidationError


class PasswordComplejidadValidator:
    """Exige al menos una mayuscula, una minuscula y un numero."""

    def validate(self, password, user=None):
        faltantes = []
        if not any(caracter.isupper() for caracter in password):
            faltantes.append('una mayuscula')
        if not any(caracter.islower() for caracter in password):
            faltantes.append('una minuscula')
        if not any(caracter.isdigit() for caracter in password):
            faltantes.append('un numero')
        if faltantes:
            raise ValidationError(
                'La contrasena debe incluir al menos '
                + ', '.join(faltantes)
                + '.',
                code='password_sin_complejidad',
            )

    def get_help_text(self):
        return (
            'La contrasena debe incluir al menos una mayuscula, '
            'una minuscula y un numero.'
        )
