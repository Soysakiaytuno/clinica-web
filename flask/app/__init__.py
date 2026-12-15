from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix
from app.config import Config
from app.cors import configurar_cors
from app.modelos import db
from app.vista.enfermeria_rutas import enfermeria_bp
from app.vista.farmacia_rutas import farmacia_bp
from app.vista.health_rutas import health_bp
from app.vista.laboratorio_rutas import laboratorio_bp


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    configurar_cors(app)
    db.init_app(app)
    app.register_blueprint(health_bp)
    app.register_blueprint(farmacia_bp)
    app.register_blueprint(laboratorio_bp)
    app.register_blueprint(enfermeria_bp)

    return app
