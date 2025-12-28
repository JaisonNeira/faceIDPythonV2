"""
Rutas para manejo de cámara web y video streaming
"""
from flask import Blueprint, Response, jsonify, request
import cv2
import json
import datetime
from app.services.face_recognition_service import FaceRecognitionService
from app.models.database import PersonModel, FaceModel, TaskModel, AttendanceModel

bp = Blueprint('camera', __name__, url_prefix='/api/camera')

# Variable global para la cámara (singleton)
camera = None

def get_camera():
    """Obtener instancia de cámara (singleton)"""
    global camera
    if camera is None:
        camera = cv2.VideoCapture(0)
        # Configurar resolución
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return camera


def generate_frames():
    """
    Generador de frames para video streaming
    Detecta rostros en tiempo real y dibuja rectángulos
    """
    cam = get_camera()
    face_cascade = FaceRecognitionService._get_face_cascade()

    while True:
        success, frame = cam.read()
        if not success:
            break

        # Convertir a escala de grises para detección
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detectar rostros
        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )

        # Dibujar rectángulos alrededor de rostros detectados
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            # Agregar texto
            cv2.putText(frame, 'Rostro detectado', (x, y-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        # Codificar frame a JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        # Enviar frame en formato multipart
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


def generate_frames_with_recognition():
    """
    Generador de frames con reconocimiento facial en tiempo real
    Reconoce rostros conocidos y muestra nombres
    """
    cam = get_camera()
    face_cascade = FaceRecognitionService._get_face_cascade()

    # Cargar personas conocidas con sus encodings promedio
    known_persons = PersonModel.get_all_with_encodings()

    while True:
        success, frame = cam.read()
        if not success:
            break

        # Convertir a escala de grises
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detectar rostros
        faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))

        # Procesar cada rostro detectado
        for (x, y, w, h) in faces:
            # Extraer ROI del rostro
            face_roi = gray[y:y+h, x:x+w]
            face_resized = cv2.resize(face_roi, (100, 100))
            face_normalized = cv2.equalizeHist(face_resized)
            encoding = face_normalized.flatten().astype('float32')

            # Intentar reconocer usando encodings promedio
            recognized_name = "Desconocido"
            best_distance = float('inf')

            for person in known_persons:
                distance = FaceRecognitionService.compare_faces(
                    person['avg_encoding'],
                    encoding
                )
                if distance < best_distance:
                    best_distance = distance
                    if distance <= 0.3:  # Threshold
                        recognized_name = person['name']

            # Dibujar rectángulo y nombre
            color = (0, 255, 0) if recognized_name != "Desconocido" else (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)

            # Fondo para el texto
            cv2.rectangle(frame, (x, y-30), (x+w, y), color, -1)

            # Texto con nombre
            cv2.putText(frame, recognized_name, (x+5, y-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            # Mostrar confianza
            confidence = max(0, (1 - best_distance) * 100)
            cv2.putText(frame, f'{confidence:.1f}%', (x+5, y+h+20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        # Codificar y enviar frame
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


@bp.route('/stream')
def video_stream():
    """
    Endpoint de streaming de video con detección de rostros
    Retorna stream MJPEG
    """
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@bp.route('/stream-recognition')
def video_stream_recognition():
    """
    Endpoint de streaming con reconocimiento facial en tiempo real
    Retorna stream MJPEG con nombres de personas reconocidas
    """
    return Response(
        generate_frames_with_recognition(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@bp.route('/capture', methods=['POST'])
def capture_frame():
    """
    Capturar un frame de la cámara y retornarlo como base64
    Útil para capturar foto desde la cámara
    """
    cam = get_camera()
    success, frame = cam.read()

    if not success:
        return jsonify({
            'success': False,
            'error': 'No se pudo capturar imagen de la cámara'
        }), 500

    # Codificar frame a JPEG
    ret, buffer = cv2.imencode('.jpg', frame)

    if not ret:
        return jsonify({
            'success': False,
            'error': 'Error al codificar imagen'
        }), 500

    # Convertir a base64
    import base64
    frame_base64 = base64.b64encode(buffer).decode('utf-8')

    return jsonify({
        'success': True,
        'image': f'data:image/jpeg;base64,{frame_base64}'
    })


@bp.route('/recognize-live', methods=['POST'])
def recognize_live():
    """
    Capturar frame de la cámara y reconocer rostro
    Incluye horario laboral, tareas del día y pendientes
    """
    cam = get_camera()
    success, frame = cam.read()

    if not success:
        return jsonify({
            'success': False,
            'error': 'No se pudo capturar imagen de la cámara'
        }), 500

    # Reconocer rostro en el frame capturado
    result = FaceRecognitionService.recognize_face(frame)

    # Si se reconoció, agregar información adicional
    if result.get('recognized'):
        person_id = result['person']['id']

        # Registrar asistencia automáticamente
        AttendanceModel.check_in(person_id)

        # Obtener horario laboral
        person_data = PersonModel.get_by_id(person_id)
        work_schedule = None
        if person_data and person_data.get('work_schedule'):
            try:
                work_schedule = json.loads(person_data['work_schedule'])
            except:
                pass

        # Obtener tareas del día
        today_tasks = TaskModel.get_today_tasks(person_id)

        # Obtener tareas pendientes
        pending_tasks = TaskModel.get_pending_tasks(person_id)

        # Obtener registro de asistencia del día
        attendance = AttendanceModel.get_today_attendance(person_id)

        # Agregar información adicional al resultado
        result['work_info'] = {
            'work_schedule': work_schedule or {
                'start': '09:00',
                'end': '18:00',
                'break_start': '13:00',
                'break_end': '14:00'
            },
            'today_tasks': today_tasks,
            'pending_tasks': pending_tasks,
            'attendance': {
                'check_in': attendance['check_in'] if attendance else None,
                'check_out': attendance['check_out'] if attendance else None,
                'date': str(datetime.date.today())
            }
        }

    return jsonify({
        'success': True,
        'result': result
    })


@bp.route('/status', methods=['GET'])
def camera_status():
    """
    Verificar estado de la cámara
    """
    cam = get_camera()
    is_opened = cam.isOpened()

    return jsonify({
        'success': True,
        'camera_available': is_opened,
        'camera_id': 0
    })


@bp.route('/release', methods=['POST'])
def release_camera():
    """
    Liberar la cámara (útil para cambiar de cámara o detener streaming)
    """
    global camera
    if camera is not None:
        camera.release()
        camera = None

    return jsonify({
        'success': True,
        'message': 'Cámara liberada exitosamente'
    })
