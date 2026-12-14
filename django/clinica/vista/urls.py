from django.urls import path
from clinica.vista.health import health_check
from clinica.vista.auth_views import validar_usuario

urlpatterns = [
    path("health", health_check, name="health-check"),
    path("auth/me", validar_usuario, name="auth-usuario"),
]
