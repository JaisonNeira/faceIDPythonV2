"""
Configuración centralizada de la aplicación
"""
import os

class Config:
    # Directorio base del proyecto
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))

    # Directorio para almacenar imágenes de rostros
    FACES_DIR = os.path.join(BASE_DIR, 'data', 'faces')

    # Base de datos SQLite
    DATABASE_PATH = os.path.join(BASE_DIR, 'data', 'faces.db')

    # Configuración de reconocimiento facial con OpenCV
    FACE_RECOGNITION_TOLERANCE = 0.3  # Umbral de similitud para OpenCV (menor = más estricto)
    # Nota: Con OpenCV, valores típicos: 0.25-0.35 (más bajo que face_recognition)

    # Configuración de Flask
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload

    # Extensiones de imagen permitidas
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

    # ============================================
    # CONFIGURACIÓN DE ELEVENLABS
    # ============================================
    # COLOCA TUS CREDENCIALES AQUÍ:
    ELEVENLABS_API_KEY = os.environ.get('ELEVENLABS_API_KEY') or 'sk_334f4c02929bbcabac2f4a89453eeb30a8a87255a92a8f9a'
    ELEVENLABS_AGENT_ID = os.environ.get('ELEVENLABS_AGENT_ID') or 'agent_6301kdc92f8hfsx87qcgm6pv7cbc'
    
    # Configuración de llamada automática
    AUTO_CALL_ON_DETECTION = True  # Cambiar a False para desactivar llamadas automáticas

    @staticmethod
    def init_app():
        """Inicializar directorios necesarios"""
        os.makedirs(Config.FACES_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
