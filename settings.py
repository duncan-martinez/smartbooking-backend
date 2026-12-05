INSTALLED_APPS = [
	# ... apps por defecto de Django ...
	'rest_framework',
	'rest_framework_simplejwt.token_blacklist',
	'corsheaders',
	'core',
]

MIDDLEWARE = [
	'corsheaders.middleware.CorsMiddleware',
	# ... demás middlewares ...
]

# Configuración de REST Framework y JWT
REST_FRAMEWORK = {
	'DEFAULT_AUTHENTICATION_CLASSES': (
		'rest_framework_simplejwt.authentication.JWTAuthentication',
	),
	'DEFAULT_PERMISSION_CLASSES': (
		'rest_framework.permissions.IsAuthenticated',
	),
}

# Configuración de Logs de Seguridad (Obligatorio para Ciberseguridad)
LOGGING = {
	'version': 1,
	'disable_existing_loggers': False,
	'handlers': {
		'security_file': {
			'level': 'WARNING',
			'class': 'logging.FileHandler',
			'filename': 'security.log',
		},
	},
	'loggers': {
		'security': {
			'handlers': ['security_file'],
			'level': 'WARNING',
			'propagate': True,
		},
	},
}

CORS_ALLOW_ALL_ORIGINS = True # Para desarrollo móvil y web libre