"""
Servicio de almacenamiento de archivos
Maneja el guardado y eliminación de imágenes de rostros
"""
import os
import uuid
from werkzeug.utils import secure_filename
import cv2
import numpy as np
from config import Config


class StorageService:
    """Servicio para manejo de archivos de imágenes"""

    @staticmethod
    def allowed_file(filename: str) -> bool:
        """
        Verificar si la extensión del archivo está permitida

        Args:
            filename: Nombre del archivo

        Returns:
            True si la extensión es válida
        """
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

    @staticmethod
    def create_person_folder(person_name: str) -> str:
        """
        Crear carpeta para almacenar las imágenes de una persona

        Args:
            person_name: Nombre de la persona

        Returns:
            Ruta de la carpeta creada
        """
        safe_name = secure_filename(person_name.replace(' ', '_'))
        folder_path = os.path.join(Config.FACES_DIR, safe_name)

        # Crear carpeta si no existe
        os.makedirs(folder_path, exist_ok=True)

        return folder_path

    @staticmethod
    def save_face_image(file, person_name: str, image_number: int = None) -> str:
        """
        Guardar imagen de rostro en la carpeta de la persona

        Args:
            file: Archivo de imagen (FileStorage de Flask)
            person_name: Nombre de la persona
            image_number: Número de la imagen (opcional)

        Returns:
            Ruta completa del archivo guardado
        """
        # Obtener o crear carpeta de la persona
        folder_path = StorageService.create_person_folder(person_name)

        # Generar nombre de archivo
        original_filename = secure_filename(file.filename)
        extension = original_filename.rsplit('.', 1)[1].lower()

        if image_number is not None:
            filename = f"image_{image_number:02d}.{extension}"
        else:
            unique_id = str(uuid.uuid4())[:8]
            filename = f"image_{unique_id}.{extension}"

        # Ruta completa del archivo
        filepath = os.path.join(folder_path, filename)

        # Guardar archivo
        file.save(filepath)

        return filepath

    @staticmethod
    def save_face_image_from_array(image_array: np.ndarray, person_name: str, image_number: int) -> str:
        """
        Guardar imagen desde array numpy

        Args:
            image_array: Array de la imagen (BGR)
            person_name: Nombre de la persona
            image_number: Número de la imagen

        Returns:
            Ruta completa del archivo guardado
        """
        import cv2

        # Obtener o crear carpeta
        folder_path = StorageService.create_person_folder(person_name)

        # Nombre de archivo
        filename = f"image_{image_number:02d}.jpg"
        filepath = os.path.join(folder_path, filename)

        # Guardar imagen
        cv2.imwrite(filepath, image_array)

        return filepath

    @staticmethod
    def delete_face_image(image_path: str) -> bool:
        """
        Eliminar imagen de rostro del sistema de archivos

        Args:
            image_path: Ruta completa de la imagen

        Returns:
            True si se eliminó correctamente
        """
        try:
            if os.path.exists(image_path):
                os.remove(image_path)
                return True
            return False
        except Exception as e:
            print(f"Error al eliminar imagen: {e}")
            return False

    @staticmethod
    def load_image_as_array(image_path: str) -> np.ndarray:
        """
        Cargar imagen como array numpy para procesamiento

        Args:
            image_path: Ruta de la imagen o objeto FileStorage

        Returns:
            Array numpy en formato BGR (OpenCV)
        """
        # Si es un objeto FileStorage de Flask
        if hasattr(image_path, 'read'):
            # Leer bytes del archivo
            file_bytes = np.frombuffer(image_path.read(), np.uint8)
            # Decodificar imagen
            image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        else:
            # Cargar desde ruta
            image = cv2.imread(image_path, cv2.IMREAD_COLOR)

        if image is None:
            raise ValueError("No se pudo cargar la imagen")

        return image

    @staticmethod
    def validate_image_file(file) -> tuple[bool, str]:
        """
        Validar archivo de imagen

        Args:
            file: Archivo de imagen (FileStorage de Flask)

        Returns:
            (es_válido, mensaje_error)
        """
        if not file:
            return False, "No se proporcionó ningún archivo"

        if file.filename == '':
            return False, "Nombre de archivo vacío"

        if not StorageService.allowed_file(file.filename):
            return False, f"Extensión no permitida. Use: {', '.join(Config.ALLOWED_EXTENSIONS)}"

        return True, ""
