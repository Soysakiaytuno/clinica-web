"""Adaptador HTTP ligero (stdlib urllib) para sincronizar estados Flask -> Django."""

import json
import logging
import os
from urllib.error import URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


class NotificadorClinicaHTTP:
    """Envía PATCH /api/internal/recetas/<id>/estado a Django usando X-Internal-Service-Key."""

    def __init__(self, base_url: str | None = None, api_key: str | None = None, timeout: int = 3):
        self.base_url = (base_url or os.getenv("DJANGO_INTERNAL_URL", "http://django:8000")).rstrip("/")
        self.api_key = (api_key or os.getenv("INTERNAL_SERVICE_KEY", "")).strip()
        self.timeout = timeout

    def actualizar_estado_receta(self, receta_id, nuevo_estado: str, motivo: str = "") -> bool:
        if not self.api_key:
            logger.warning("INTERNAL_SERVICE_KEY no configurada; se omite sincronización con Django.")
            return False

        url = f"{self.base_url}/api/internal/recetas/{receta_id}/estado"
        cuerpo = json.dumps({"estado": nuevo_estado, "motivo": motivo}).encode("utf-8")
        req = Request(
            url,
            data=cuerpo,
            method="PATCH",
            headers={
                "Content-Type": "application/json",
                "X-Internal-Service-Key": self.api_key,
            },
        )
        try:
            with urlopen(req, timeout=self.timeout) as resp:
                return 200 <= resp.status < 300
        except URLError as exc:
            logger.error("Error sincronizando receta %s con Django: %s", receta_id, exc)
            return False
