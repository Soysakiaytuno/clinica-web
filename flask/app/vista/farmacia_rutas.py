from flask import Blueprint, g, jsonify, request
from app.auth.auth0_jwt import requires_role

farmacia_bp = Blueprint("farmacia", __name__, url_prefix="/api/farmacia")


@farmacia_bp.post("/validar-simulacion")
@requires_role("FARMACIA")
def validar_simulacion():
    datos = request.get_json(silent=True) or {}
    return jsonify({
        "status": "ok",
        "usuario_sub": g.jwt_payload.get("sub", ""),
        "mensaje": "Simulación válida",
        "datos_recibidos": datos,
    }), 200
