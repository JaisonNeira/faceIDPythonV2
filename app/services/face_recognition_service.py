"""
Servicio de reconocimiento facial usando OpenCV
Utiliza Haar Cascades para detección y LBPH para reconocimiento
Soporta reconocimiento basado en múltiples imágenes por persona
"""
import cv2
import numpy as np
from typing import List, Optional, Dict, Tuple
from config import Config
from app.models.database import PersonModel


class FaceRecognitionService:
    """Servicio para operaciones de reconocimiento facial con OpenCV"""

    # Inicializar detector de rostros Haar Cascade
    _face_cascade = None

    @classmethod
    def _get_face_cascade(cls):
        """Obtener clasificador Haar Cascade (lazy loading)"""
        if cls._face_cascade is None:
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            cls._face_cascade = cv2.CascadeClassifier(cascade_path)
        return cls._face_cascade

    @staticmethod
    def crop_face(image_array: np.ndarray, margin_percent: float = 0.2) -> Optional[np.ndarray]:
        """
        Recortar solo la región del rostro detectado con un margen adicional

        Args:
            image_array: Array numpy de la imagen (BGR de OpenCV)
            margin_percent: Porcentaje de margen adicional alrededor del rostro (0.2 = 20%)

        Returns:
            Array numpy con solo el rostro recortado o None si no se detecta
        """
        # Convertir a escala de grises
        if len(image_array.shape) == 3:
            gray = cv2.cvtColor(image_array, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_array
            image_array = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

        # Mejorar contraste para mejor detección
        gray = cv2.equalizeHist(gray)

        # Detectar rostros
        face_cascade = FaceRecognitionService._get_face_cascade()
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=4,
            minSize=(30, 30),
            flags=cv2.CASCADE_SCALE_IMAGE
        )

        if len(faces) == 0:
            return None

        # Tomar el primer rostro detectado (el más grande generalmente)
        (x, y, w, h) = faces[0]

        # Calcular margen adicional
        margin_x = int(w * margin_percent)
        margin_y = int(h * margin_percent)

        # Ajustar coordenadas con margen, asegurando que no salgan de la imagen
        img_height, img_width = image_array.shape[:2]
        x1 = max(0, x - margin_x)
        y1 = max(0, y - margin_y)
        x2 = min(img_width, x + w + margin_x)
        y2 = min(img_height, y + h + margin_y)

        # Recortar rostro con margen
        face_crop = image_array[y1:y2, x1:x2]

        return face_crop

    @staticmethod
    def encode_face(image_array: np.ndarray) -> Optional[np.ndarray]:
        """
        Generar características faciales a partir de una imagen

        Args:
            image_array: Array numpy de la imagen (BGR de OpenCV)

        Returns:
            Array numpy con características del rostro o None si no se detecta
        """
        # Convertir a escala de grises
        if len(image_array.shape) == 3:
            gray = cv2.cvtColor(image_array, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_array

        # Mejorar contraste para mejor detección
        gray = cv2.equalizeHist(gray)

        # Detectar rostros con parámetros optimizados
        face_cascade = FaceRecognitionService._get_face_cascade()
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=4,
            minSize=(30, 30),
            flags=cv2.CASCADE_SCALE_IMAGE
        )

        if len(faces) == 0:
            return None

        # Tomar el primer rostro detectado
        (x, y, w, h) = faces[0]
        face_roi = gray[y:y+h, x:x+w]

        # Redimensionar a tamaño estándar (100x100)
        face_resized = cv2.resize(face_roi, (100, 100))

        # Normalizar para mejor comparación
        face_normalized = cv2.equalizeHist(face_resized)

        # Retornar como descriptor aplanado
        return face_normalized.flatten().astype(np.float32)

    @staticmethod
    def compare_faces(known_encoding: np.ndarray, unknown_encoding: np.ndarray) -> float:
        """
        Calcular similitud entre dos descriptores faciales

        Args:
            known_encoding: Descriptor del rostro conocido
            unknown_encoding: Descriptor del rostro a comparar

        Returns:
            Distancia normalizada (menor = más similar)
        """
        # Asegurar que ambos encodings sean del mismo tamaño
        if known_encoding.shape != unknown_encoding.shape:
            return float('inf')

        # Calcular distancia euclidiana
        distance = np.linalg.norm(known_encoding - unknown_encoding)

        # Normalizar al rango 0-1
        max_distance = np.sqrt(len(known_encoding) * (255**2))
        normalized_distance = distance / max_distance

        return float(normalized_distance)

    @staticmethod
    def recognize_face(image_array: np.ndarray) -> Dict:
        """
        Reconocer un rostro comparándolo con todos los rostros registrados

        Args:
            image_array: Array numpy de la imagen a reconocer

        Returns:
            Diccionario con resultado:
            {
                'recognized': bool,
                'person': {id, name} o None,
                'confidence': float (0-100),
                'distance': float
            }
        """
        # 1. Generar encoding del rostro desconocido
        unknown_encoding = FaceRecognitionService.encode_face(image_array)

        if unknown_encoding is None:
            return {
                'recognized': False,
                'person': None,
                'confidence': 0.0,
                'distance': None,
                'error': 'No se detectó ningún rostro en la imagen'
            }

        # 2. Obtener todas las personas conocidas con sus encodings promedio
        known_persons = PersonModel.get_all_with_encodings()

        if not known_persons:
            return {
                'recognized': False,
                'person': None,
                'confidence': 0.0,
                'distance': None,
                'error': 'No hay personas registradas en el sistema'
            }

        # 3. Comparar con cada persona conocida y encontrar el mejor match
        best_match = None
        best_distance = float('inf')

        for person in known_persons:
            # Usar el encoding promedio de todas las imágenes de la persona
            distance = FaceRecognitionService.compare_faces(
                person['avg_encoding'],
                unknown_encoding
            )

            if distance < best_distance:
                best_distance = distance
                best_match = person

        # 4. Determinar si el mejor match supera el umbral de confianza
        # Para OpenCV usamos un threshold más bajo (0.3 es bueno)
        threshold = getattr(Config, 'FACE_RECOGNITION_TOLERANCE', 0.3)
        is_recognized = best_distance <= threshold

        # Calcular porcentaje de confianza
        if best_distance < threshold:
            confidence = max(0, min(100, (1 - (best_distance / threshold)) * 100))
        else:
            confidence = 0.0

        result = {
            'recognized': is_recognized,
            'person': {
                'id': best_match['id'],
                'name': best_match['name']
            } if is_recognized else None,
            'confidence': round(confidence, 2),
            'distance': round(best_distance, 4)
        }

        return result

    @staticmethod
    def detect_faces_count(image_array: np.ndarray) -> int:
        """
        Contar el número de rostros en una imagen

        Args:
            image_array: Array numpy de la imagen (BGR)

        Returns:
            Número de rostros detectados
        """
        if len(image_array.shape) == 3:
            gray = cv2.cvtColor(image_array, cv2.COLOR_BGR2GRAY)
        else:
            gray = image_array

        # Mejorar contraste para mejor detección
        gray = cv2.equalizeHist(gray)

        face_cascade = FaceRecognitionService._get_face_cascade()
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=4,
            minSize=(30, 30),
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        return len(faces)

    @staticmethod
    def validate_single_face(image_array: np.ndarray) -> Tuple[bool, Optional[str]]:
        """
        Validar que una imagen contiene exactamente un rostro

        Args:
            image_array: Array numpy de la imagen

        Returns:
            (es_válida, mensaje_error)
        """
        faces_count = FaceRecognitionService.detect_faces_count(image_array)

        if faces_count == 0:
            return False, "No se detectó ningún rostro en la imagen"
        elif faces_count > 1:
            return False, f"Se detectaron {faces_count} rostros. Por favor, usa una imagen con un solo rostro"
        else:
            return True, None
