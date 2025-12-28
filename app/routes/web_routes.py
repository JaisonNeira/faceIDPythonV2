"""
Rutas para páginas web (templates)
"""
from flask import Blueprint, render_template, send_from_directory
import os
from config import Config

bp = Blueprint('web', __name__)


@bp.route('/')
def index():
    """Página principal de la aplicación"""
    return render_template('index.html')


@bp.route('/data/faces/<path:filepath>')
def serve_face_image(filepath):
    """Servir imágenes de rostros almacenadas (soporta carpetas)"""
    return send_from_directory(Config.FACES_DIR, filepath)
