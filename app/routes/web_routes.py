"""
Rutas para páginas web (templates)
"""
from flask import Blueprint, render_template, send_from_directory
import os
from config import Config

bp = Blueprint('web', __name__)


@bp.route('/')
def home():
    """Página de inicio con selección de interfaz"""
    return render_template('home.html')


@bp.route('/classic')
def classic():
    """Interfaz clásica de la aplicación"""
    return render_template('index.html')


@bp.route('/monolith')
def monolith():
    """Interfaz futurista Monolith para reconocimiento facial"""
    return render_template('monolith.html')


@bp.route('/data/faces/<path:filepath>')
def serve_face_image(filepath):
    """Servir imágenes de rostros almacenadas (soporta carpetas)"""
    return send_from_directory(Config.FACES_DIR, filepath)
