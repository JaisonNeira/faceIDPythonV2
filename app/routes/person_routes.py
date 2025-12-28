"""
Rutas para gestión de personas con múltiples imágenes
"""
from flask import Blueprint, request, jsonify
import os
from app.services.face_recognition_service import FaceRecognitionService
from app.services.storage_service import StorageService
from app.models.database import PersonModel
import numpy as np

bp = Blueprint('persons', __name__, url_prefix='/api/persons')


@bp.route('/', methods=['POST'])
def create_person():
    """
    Crear una nueva persona con múltiples imágenes
    Requiere al menos 5 imágenes para mejor precisión

    Form Data:
        - name: Nombre de la persona (requerido)
        - images: Lista de archivos de imagen (mínimo 5)

    Returns:
        JSON: Información de la persona creada
    """
    try:
        # Validar nombre
        if 'name' not in request.form:
            return jsonify({
                'success': False,
                'error': 'El campo "name" es requerido'
            }), 400

        name = request.form['name'].strip()
        if not name:
            return jsonify({
                'success': False,
                'error': 'El nombre no puede estar vacío'
            }), 400

        # Verificar si ya existe una persona con ese nombre
        existing = PersonModel.get_by_name(name)
        if existing:
            return jsonify({
                'success': False,
                'error': f'Ya existe una persona registrada con el nombre "{name}"'
            }), 400

        # Obtener imágenes
        files = request.files.getlist('images')

        if len(files) < 5:
            return jsonify({
                'success': False,
                'error': f'Se requieren al menos 5 imágenes. Recibidas: {len(files)}'
            }), 400

        # Crear carpeta para la persona
        folder_path = StorageService.create_person_folder(name)

        # Procesar cada imagen
        encodings = []
        image_paths = []

        for idx, file in enumerate(files, start=1):
            # Validar archivo
            is_valid, error_msg = StorageService.validate_image_file(file)
            if not is_valid:
                return jsonify({
                    'success': False,
                    'error': f'Imagen {idx}: {error_msg}'
                }), 400

            # Cargar imagen
            file.seek(0)  # Resetear puntero
            image_array = StorageService.load_image_as_array(file)

            # Validar que contenga un rostro
            is_valid, error_msg = FaceRecognitionService.validate_single_face(image_array)
            if not is_valid:
                return jsonify({
                    'success': False,
                    'error': f'Imagen {idx}: {error_msg}'
                }), 400

            # Recortar solo el rostro detectado
            face_crop = FaceRecognitionService.crop_face(image_array)
            if face_crop is None:
                return jsonify({
                    'success': False,
                    'error': f'Imagen {idx}: No se pudo recortar el rostro'
                }), 400

            # Generar encoding del rostro recortado
            encoding = FaceRecognitionService.encode_face(face_crop)
            if encoding is None:
                return jsonify({
                    'success': False,
                    'error': f'Imagen {idx}: No se pudo generar el encoding facial'
                }), 400

            # Guardar solo el rostro recortado
            image_path = StorageService.save_face_image_from_array(face_crop, name, idx)

            encodings.append(encoding)
            image_paths.append(image_path)

        # Calcular embedding promedio
        avg_encoding = np.mean(encodings, axis=0)

        # Crear persona en la base de datos
        person_id = PersonModel.create(name, folder_path, avg_encoding)

        # Guardar cada imagen en la BD
        for image_path, encoding in zip(image_paths, encodings):
            PersonModel.add_image(person_id, image_path, encoding)

        return jsonify({
            'success': True,
            'message': f'Persona "{name}" registrada exitosamente con {len(files)} imágenes',
            'person': {
                'id': person_id,
                'name': name,
                'folder_path': folder_path,
                'image_count': len(files)
            }
        }), 201

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }), 500


@bp.route('/<int:person_id>/images', methods=['POST'])
def add_images_to_person(person_id):
    """
    Agregar más imágenes a una persona existente

    Args:
        person_id: ID de la persona

    Form Data:
        - images: Lista de archivos de imagen

    Returns:
        JSON: Confirmación y nuevo conteo de imágenes
    """
    try:
        # Verificar que la persona existe
        person = PersonModel.get_by_id(person_id)
        if not person:
            return jsonify({
                'success': False,
                'error': f'Persona con ID {person_id} no encontrada'
            }), 404

        # Obtener imágenes
        files = request.files.getlist('images')

        if not files:
            return jsonify({
                'success': False,
                'error': 'No se proporcionaron imágenes'
            }), 400

        # Procesar cada imagen
        encodings = []
        image_paths = []
        current_count = person['image_count']

        for idx, file in enumerate(files, start=current_count + 1):
            # Validar archivo
            is_valid, error_msg = StorageService.validate_image_file(file)
            if not is_valid:
                continue  # Saltar imágenes inválidas

            # Cargar y validar imagen
            file.seek(0)
            image_array = StorageService.load_image_as_array(file)

            is_valid, error_msg = FaceRecognitionService.validate_single_face(image_array)
            if not is_valid:
                continue

            # Recortar solo el rostro detectado
            face_crop = FaceRecognitionService.crop_face(image_array)
            if face_crop is None:
                continue

            # Generar encoding del rostro recortado
            encoding = FaceRecognitionService.encode_face(face_crop)
            if encoding is None:
                continue

            # Guardar solo el rostro recortado
            image_path = StorageService.save_face_image_from_array(face_crop, person['name'], idx)

            encodings.append(encoding)
            image_paths.append(image_path)

        if not encodings:
            return jsonify({
                'success': False,
                'error': 'Ninguna imagen válida fue procesada'
            }), 400

        # Guardar en BD
        for image_path, encoding in zip(image_paths, encodings):
            PersonModel.add_image(person_id, image_path, encoding)

        # Recalcular embedding promedio
        PersonModel.update_avg_encoding(person_id)

        return jsonify({
            'success': True,
            'message': f'{len(encodings)} imágenes agregadas exitosamente',
            'images_added': len(encodings),
            'total_images': current_count + len(encodings)
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }), 500


@bp.route('/', methods=['GET'])
def get_all_persons():
    """Obtener lista de todas las personas registradas"""
    try:
        persons = PersonModel.get_all()
        return jsonify({
            'success': True,
            'count': len(persons),
            'persons': persons
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/<int:person_id>', methods=['GET'])
def get_person(person_id):
    """Obtener información detallada de una persona"""
    try:
        person = PersonModel.get_by_id(person_id)
        if not person:
            return jsonify({
                'success': False,
                'error': f'Persona con ID {person_id} no encontrada'
            }), 404

        # Obtener todas las imágenes
        images = PersonModel.get_person_images(person_id)

        return jsonify({
            'success': True,
            'person': {
                'id': person['id'],
                'name': person['name'],
                'folder_path': person['folder_path'],
                'image_count': person['image_count'],
                'created_at': person['created_at'],
                'images': [img['image_path'] for img in images]
            }
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/<int:person_id>', methods=['DELETE'])
def delete_person(person_id):
    """Eliminar una persona y todas sus imágenes"""
    try:
        person = PersonModel.get_by_id(person_id)
        if not person:
            return jsonify({
                'success': False,
                'error': f'Persona con ID {person_id} no encontrada'
            }), 404

        # Eliminar carpeta con imágenes
        import shutil
        if os.path.exists(person['folder_path']):
            shutil.rmtree(person['folder_path'])

        # Eliminar de BD
        PersonModel.delete(person_id)

        return jsonify({
            'success': True,
            'message': f'Persona "{person["name"]}" eliminada exitosamente'
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }), 500


@bp.route('/<int:person_id>/images', methods=['DELETE'])
def delete_person_image(person_id):
    """Eliminar una imagen específica de una persona"""
    try:
        person = PersonModel.get_by_id(person_id)
        if not person:
            return jsonify({
                'success': False,
                'error': f'Persona con ID {person_id} no encontrada'
            }), 404

        # Obtener ruta de la imagen del body
        data = request.get_json()
        image_path = data.get('image_path')

        if not image_path:
            return jsonify({
                'success': False,
                'error': 'Se requiere image_path'
            }), 400

        # Verificar que la imagen existe en la BD
        images = PersonModel.get_person_images(person_id)
        image_exists = any(img['image_path'] == image_path for img in images)

        if not image_exists:
            return jsonify({
                'success': False,
                'error': 'Imagen no encontrada'
            }), 404

        # No permitir eliminar si solo tiene una imagen
        if len(images) <= 1:
            return jsonify({
                'success': False,
                'error': 'No se puede eliminar la última imagen. La persona debe tener al menos una imagen.'
            }), 400

        # Eliminar archivo físico
        if os.path.exists(image_path):
            os.remove(image_path)

        # Eliminar de BD
        PersonModel.delete_image(person_id, image_path)

        # Recalcular embedding promedio
        PersonModel.update_avg_encoding(person_id)

        return jsonify({
            'success': True,
            'message': 'Imagen eliminada exitosamente'
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error interno: {str(e)}'
        }), 500
