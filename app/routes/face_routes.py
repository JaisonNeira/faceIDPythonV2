"""
Rutas API para operaciones de reconocimiento facial
"""
from flask import Blueprint, request, jsonify
from app.services.face_recognition_service import FaceRecognitionService
from app.services.storage_service import StorageService
from app.models.database import FaceModel
import os

bp = Blueprint('api', __name__, url_prefix='/api')


@bp.route('/faces', methods=['GET'])
def get_all_faces():
    """
    Obtener lista de todos los rostros registrados

    Returns:
        JSON: Lista de rostros con información básica
    """
    try:
        faces = FaceModel.get_all()
        return jsonify({
            'success': True,
            'count': len(faces),
            'faces': faces
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/faces', methods=['POST'])
def add_face():
    """
    Agregar un nuevo rostro al sistema

    Form Data:
        - name: Nombre de la persona (requerido)
        - image: Archivo de imagen (requerido)

    Returns:
        JSON: Información del rostro agregado o error
    """
    try:
        # Validar datos del formulario
        if 'name' not in request.form:
            return jsonify({
                'success': False,
                'error': 'El campo "name" es requerido'
            }), 400

        if 'image' not in request.files:
            return jsonify({
                'success': False,
                'error': 'El campo "image" es requerido'
            }), 400

        name = request.form['name'].strip()
        image_file = request.files['image']

        # Validar nombre
        if not name:
            return jsonify({
                'success': False,
                'error': 'El nombre no puede estar vacío'
            }), 400

        # Validar archivo de imagen
        is_valid, error_msg = StorageService.validate_image_file(image_file)
        if not is_valid:
            return jsonify({
                'success': False,
                'error': error_msg
            }), 400

        # Cargar imagen como array
        image_array = StorageService.load_image_as_array(image_file)

        # Validar que contenga exactamente un rostro
        is_valid, error_msg = FaceRecognitionService.validate_single_face(image_array)
        if not is_valid:
            return jsonify({
                'success': False,
                'error': error_msg
            }), 400

        # Generar encoding facial
        encoding = FaceRecognitionService.encode_face(image_array)
        if encoding is None:
            return jsonify({
                'success': False,
                'error': 'No se pudo generar el encoding facial'
            }), 400

        # Guardar imagen en el sistema de archivos
        # Reiniciar el puntero del archivo antes de guardarlo
        image_file.seek(0)
        image_path = StorageService.save_face_image(image_file, name)

        # Guardar en base de datos
        face_id = FaceModel.create(name, image_path, encoding)

        return jsonify({
            'success': True,
            'message': f'Rostro de {name} agregado exitosamente',
            'face': {
                'id': face_id,
                'name': name,
                'image_path': image_path
            }
        }), 201

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }), 500


@bp.route('/faces/<int:face_id>', methods=['DELETE'])
def delete_face(face_id):
    """
    Eliminar un rostro del sistema

    Args:
        face_id: ID del rostro a eliminar

    Returns:
        JSON: Confirmación de eliminación o error
    """
    try:
        # Obtener información del rostro antes de eliminarlo
        face = FaceModel.get_by_id(face_id)

        if not face:
            return jsonify({
                'success': False,
                'error': f'Rostro con ID {face_id} no encontrado'
            }), 404

        # Eliminar imagen del sistema de archivos
        StorageService.delete_face_image(face['image_path'])

        # Eliminar de la base de datos
        FaceModel.delete(face_id)

        return jsonify({
            'success': True,
            'message': f'Rostro de {face["name"]} eliminado exitosamente'
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }), 500


@bp.route('/recognize', methods=['POST'])
def recognize_face():
    """
    Reconocer un rostro comparándolo con los rostros registrados

    Form Data:
        - image: Archivo de imagen (requerido)

    Returns:
        JSON: Resultado del reconocimiento con información de la persona
    """
    try:
        # Validar que se envió una imagen
        if 'image' not in request.files:
            return jsonify({
                'success': False,
                'error': 'El campo "image" es requerido'
            }), 400

        image_file = request.files['image']

        # Validar archivo de imagen
        is_valid, error_msg = StorageService.validate_image_file(image_file)
        if not is_valid:
            return jsonify({
                'success': False,
                'error': error_msg
            }), 400

        # Cargar imagen como array
        image_array = StorageService.load_image_as_array(image_file)

        # Realizar reconocimiento
        result = FaceRecognitionService.recognize_face(image_array)

        return jsonify({
            'success': True,
            'result': result
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }), 500


@bp.route('/stats', methods=['GET'])
def get_stats():
    """
    Obtener estadísticas del sistema

    Returns:
        JSON: Estadísticas generales
    """
    try:
        total_faces = FaceModel.count()

        return jsonify({
            'success': True,
            'stats': {
                'total_faces': total_faces,
                'recognition_tolerance': os.environ.get('FACE_RECOGNITION_TOLERANCE', 0.6),
                'detection_model': os.environ.get('FACE_DETECTION_MODEL', 'hog')
            }
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
