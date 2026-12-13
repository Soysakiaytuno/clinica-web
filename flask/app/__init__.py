from flask import Flask
from app.config import Config
from app.modelos import db
from app.vista.health_rutas import health_bp


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    app.register_blueprint(health_bp)

    return app
