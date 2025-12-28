"""
Inicialización de la aplicación Flask
"""
from flask import Flask
from config import Config
import os

def create_app():
    """Factory pattern para crear la aplicación Flask"""
    # Especificar rutas correctas para templates y static
    template_dir = os.path.join(Config.BASE_DIR, 'templates')
    static_dir = os.path.join(Config.BASE_DIR, 'static')

    app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
    app.config.from_object(Config)

    # Inicializar directorios y configuración
    Config.init_app()

    # Registrar blueprints/rutas
    from app.routes import face_routes, web_routes, camera_routes, person_routes, elevenlabs_routes
    app.register_blueprint(face_routes.bp)
    app.register_blueprint(web_routes.bp)
    app.register_blueprint(camera_routes.bp)
    app.register_blueprint(person_routes.bp)
    app.register_blueprint(elevenlabs_routes.bp)

    # Inicializar base de datos
    from app.models.database import init_db
    init_db()

    return app
