from django.urls import path
from clinica.vista.health import health_check

urlpatterns = [
    path("health", health_check, name="health-check"),
]
