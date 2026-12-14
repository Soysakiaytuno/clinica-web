import os
from functools import wraps
import jwt
from jwt import PyJWKClient
from flask import g, jsonify, request

def get_jwks_client():
    auth0_domain = os.getenv("AUTH0_DOMAIN", "")
    if not auth0_domain:
        raise ValueError("AUTH0_DOMAIN is not set in environment variables.")
    jwks_url = f"https://{auth0_domain}/.well-known/jwks.json"
    return PyJWKClient(jwks_url)

def requires_role(*roles_permitidos: str):
    def decorador(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            partes = auth_header.split()
            if len(partes) != 2 or partes[0].lower() != "bearer":
                return jsonify({"error": "Requiere un token", "mensaje": "Falta Cabecera del token"}), 401
            token = partes[1]
            dominio = os.getenv("AUTH0_DOMAIN", "")
            audience = os.getenv("AUTH0_AUDIENCE", "")
            try:
                jwks_client = get_jwks_client()
                signing_key = jwks_client.get_signing_key_from_jwt(token).key
                payload = jwt.decode(
                    token,
                    signing_key,
                    algorithms=["RS256"],
                    audience=audience,
                    issuer=f"https://{dominio}/",
                )
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Token expirado", "mensaje": "El token ha expirado"}), 401
            except jwt.PyJWTError as e:
                return jsonify({"error": "Token inválido", "mensaje": str(e)}), 401
            g.jwt_payload = payload
            rol_usuario = payload.get("https://clinica-web/rol", "") or payload.get("rol", "")
            rol_usuario = rol_usuario.upper() if isinstance(rol_usuario, str) else ""
            if rol_usuario not in roles_permitidos:
                return jsonify({"error": "Acceso denegado", "mensaje": "No tiene el rol requerido"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorador