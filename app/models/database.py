"""
Módulo de persistencia con SQLite
Maneja el almacenamiento de información de rostros y sus embeddings
"""
import sqlite3
import pickle
import numpy as np
from typing import List, Optional, Dict
from config import Config


class Database:
    """Clase para manejar operaciones de base de datos"""

    @staticmethod
    def get_connection():
        """Crear conexión a la base de datos"""
        conn = sqlite3.connect(Config.DATABASE_PATH)
        conn.row_factory = sqlite3.Row  # Permite acceso por nombre de columna
        return conn

    @staticmethod
    def execute_query(query: str, params: tuple = ()):
        """Ejecutar una consulta SQL"""
        conn = Database.get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        conn.close()

    @staticmethod
    def fetch_one(query: str, params: tuple = ()) -> Optional[Dict]:
        """Obtener un registro"""
        conn = Database.get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def fetch_all(query: str, params: tuple = ()) -> List[Dict]:
        """Obtener múltiples registros"""
        conn = Database.get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]


def init_db():
    """
    Inicializar la base de datos y crear tablas si no existen

    Estructura de la tabla persons:
    - id: Identificador único autoincremental
    - name: Nombre de la persona
    - folder_path: Ruta de la carpeta con todas las imágenes
    - avg_encoding: Embedding promedio de todas las imágenes (pickle)
    - work_schedule: Horario laboral (JSON)
    - image_count: Número de imágenes registradas
    - created_at: Timestamp de creación
    """
    conn = Database.get_connection()
    cursor = conn.cursor()

    # Tabla de personas (antes "faces")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS persons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            folder_path TEXT NOT NULL,
            avg_encoding BLOB NOT NULL,
            work_schedule TEXT,
            image_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Tabla de imágenes individuales por persona
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS person_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL,
            image_path TEXT NOT NULL,
            encoding BLOB NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE
        )
    ''')

    # Tabla de tareas diarias
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            priority TEXT DEFAULT 'media',
            status TEXT DEFAULT 'pendiente',
            due_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE
        )
    ''')

    # Tabla de registro de asistencia
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person_id INTEGER NOT NULL,
            check_in TIMESTAMP,
            check_out TIMESTAMP,
            date DATE DEFAULT (date('now')),
            FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE
        )
    ''')

    conn.commit()
    conn.close()


class PersonModel:
    """Modelo para operaciones CRUD de personas con múltiples imágenes"""

    @staticmethod
    def create(name: str, folder_path: str, avg_encoding) -> int:
        """
        Crear una nueva persona

        Args:
            name: Nombre de la persona
            folder_path: Ruta de la carpeta con las imágenes
            avg_encoding: Array numpy con el embedding promedio

        Returns:
            ID del registro creado
        """
        encoding_blob = pickle.dumps(avg_encoding)

        conn = Database.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO persons (name, folder_path, avg_encoding) VALUES (?, ?, ?)',
            (name, folder_path, encoding_blob)
        )
        person_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return person_id

    @staticmethod
    def add_image(person_id: int, image_path: str, encoding) -> int:
        """
        Agregar una imagen a una persona existente

        Args:
            person_id: ID de la persona
            image_path: Ruta de la imagen
            encoding: Embedding de la imagen

        Returns:
            ID de la imagen agregada
        """
        encoding_blob = pickle.dumps(encoding)

        conn = Database.get_connection()
        cursor = conn.cursor()

        # Insertar imagen
        cursor.execute(
            'INSERT INTO person_images (person_id, image_path, encoding) VALUES (?, ?, ?)',
            (person_id, image_path, encoding_blob)
        )
        image_id = cursor.lastrowid

        # Actualizar contador de imágenes
        cursor.execute(
            'UPDATE persons SET image_count = image_count + 1 WHERE id = ?',
            (person_id,)
        )

        conn.commit()
        conn.close()

        return image_id

    @staticmethod
    def update_avg_encoding(person_id: int):
        """
        Recalcular y actualizar el embedding promedio de una persona

        Args:
            person_id: ID de la persona
        """
        # Obtener todos los encodings de la persona
        images = PersonModel.get_person_images(person_id)

        if not images:
            return

        # Calcular promedio
        encodings = [pickle.loads(img['encoding']) for img in images]
        avg_encoding = np.mean(encodings, axis=0)

        # Actualizar en BD
        encoding_blob = pickle.dumps(avg_encoding)
        Database.execute_query(
            'UPDATE persons SET avg_encoding = ? WHERE id = ?',
            (encoding_blob, person_id)
        )

    @staticmethod
    def get_all() -> List[Dict]:
        """Obtener todas las personas registradas"""
        query = '''
            SELECT id, name, folder_path, image_count, created_at
            FROM persons
            ORDER BY created_at DESC
        '''
        return Database.fetch_all(query)

    @staticmethod
    def get_by_id(person_id: int) -> Optional[Dict]:
        """Obtener una persona por ID"""
        query = '''
            SELECT id, name, folder_path, avg_encoding, work_schedule, image_count, created_at
            FROM persons
            WHERE id = ?
        '''
        person = Database.fetch_one(query, (person_id,))

        if person and person['avg_encoding']:
            person['avg_encoding'] = pickle.loads(person['avg_encoding'])

        return person

    @staticmethod
    def get_by_name(name: str) -> Optional[Dict]:
        """Obtener una persona por nombre"""
        query = 'SELECT id, name, folder_path, image_count FROM persons WHERE name = ?'
        return Database.fetch_one(query, (name,))

    @staticmethod
    def get_all_with_encodings() -> List[Dict]:
        """Obtener todas las personas con sus embeddings (para reconocimiento)"""
        query = 'SELECT id, name, folder_path, avg_encoding FROM persons'
        persons = Database.fetch_all(query)

        for person in persons:
            if person['avg_encoding']:
                person['avg_encoding'] = pickle.loads(person['avg_encoding'])

        return persons

    @staticmethod
    def get_person_images(person_id: int) -> List[Dict]:
        """Obtener todas las imágenes de una persona"""
        query = '''
            SELECT id, image_path, encoding, created_at
            FROM person_images
            WHERE person_id = ?
            ORDER BY created_at ASC
        '''
        return Database.fetch_all(query, (person_id,))

    @staticmethod
    def delete(person_id: int) -> bool:
        """Eliminar una persona y todas sus imágenes"""
        person = PersonModel.get_by_id(person_id)
        if not person:
            return False

        Database.execute_query('DELETE FROM persons WHERE id = ?', (person_id,))
        return True

    @staticmethod
    def delete_image(person_id: int, image_path: str) -> bool:
        """Eliminar una imagen específica de una persona"""
        Database.execute_query(
            'DELETE FROM person_images WHERE person_id = ? AND image_path = ?',
            (person_id, image_path)
        )

        # Actualizar contador de imágenes
        Database.execute_query(
            'UPDATE persons SET image_count = image_count - 1 WHERE id = ?',
            (person_id,)
        )
        return True

    @staticmethod
    def count() -> int:
        """Obtener el número total de personas registradas"""
        conn = Database.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM persons')
        result = cursor.fetchone()
        conn.close()
        return result['count'] if result else 0

    @staticmethod
    def update_work_schedule(person_id: int, schedule: str) -> bool:
        """Actualizar horario laboral de una persona"""
        Database.execute_query(
            'UPDATE persons SET work_schedule = ? WHERE id = ?',
            (schedule, person_id)
        )
        return True


# Mantener compatibilidad con código existente
class FaceModel:
    """Alias para PersonModel (compatibilidad)"""

    @staticmethod
    def create(name: str, image_path: str, encoding) -> int:
        """Método de compatibilidad - usar PersonModel en su lugar"""
        return PersonModel.create(name, image_path, encoding)

    @staticmethod
    def get_all() -> List[Dict]:
        return PersonModel.get_all()

    @staticmethod
    def get_by_id(face_id: int) -> Optional[Dict]:
        return PersonModel.get_by_id(face_id)

    @staticmethod
    def get_all_with_encodings() -> List[Dict]:
        persons = PersonModel.get_all_with_encodings()
        # Renombrar avg_encoding a encoding para compatibilidad
        for person in persons:
            if 'avg_encoding' in person:
                person['encoding'] = person['avg_encoding']
        return persons

    @staticmethod
    def delete(face_id: int) -> bool:
        return PersonModel.delete(face_id)

    @staticmethod
    def count() -> int:
        return PersonModel.count()

    @staticmethod
    def update_work_schedule(face_id: int, schedule: str) -> bool:
        return PersonModel.update_work_schedule(face_id, schedule)

    @staticmethod
    def create(name: str, image_path: str, encoding) -> int:
        """
        Crear un nuevo registro de rostro

        Args:
            name: Nombre de la persona
            image_path: Ruta de la imagen
            encoding: Array numpy del embedding facial

        Returns:
            ID del registro creado
        """
        encoding_blob = pickle.dumps(encoding)

        conn = Database.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO faces (name, image_path, encoding) VALUES (?, ?, ?)',
            (name, image_path, encoding_blob)
        )
        face_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return face_id

    @staticmethod
    def get_all() -> List[Dict]:
        """
        Obtener todos los rostros registrados

        Returns:
            Lista de diccionarios con información de rostros (sin encoding)
        """
        query = 'SELECT id, name, image_path, created_at FROM faces ORDER BY created_at DESC'
        return Database.fetch_all(query)

    @staticmethod
    def get_by_id(face_id: int) -> Optional[Dict]:
        """
        Obtener un rostro por ID

        Args:
            face_id: ID del rostro

        Returns:
            Diccionario con información del rostro o None
        """
        query = 'SELECT id, name, image_path, encoding, created_at FROM faces WHERE id = ?'
        face = Database.fetch_one(query, (face_id,))

        if face and face['encoding']:
            face['encoding'] = pickle.loads(face['encoding'])

        return face

    @staticmethod
    def get_all_with_encodings() -> List[Dict]:
        """
        Obtener todos los rostros con sus embeddings (para reconocimiento)

        Returns:
            Lista de diccionarios con información completa incluyendo encodings
        """
        query = 'SELECT id, name, image_path, encoding FROM faces'
        faces = Database.fetch_all(query)

        for face in faces:
            if face['encoding']:
                face['encoding'] = pickle.loads(face['encoding'])

        return faces

    @staticmethod
    def delete(face_id: int) -> bool:
        """
        Eliminar un rostro por ID

        Args:
            face_id: ID del rostro a eliminar

        Returns:
            True si se eliminó, False si no existía
        """
        face = FaceModel.get_by_id(face_id)
        if not face:
            return False

        Database.execute_query('DELETE FROM faces WHERE id = ?', (face_id,))
        return True

    @staticmethod
    def count() -> int:
        """Obtener el número total de rostros registrados"""
        conn = Database.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM faces')
        result = cursor.fetchone()
        conn.close()
        return result['count'] if result else 0

    @staticmethod
    def update_work_schedule(face_id: int, schedule: str) -> bool:
        """Actualizar horario laboral de una persona"""
        Database.execute_query(
            'UPDATE faces SET work_schedule = ? WHERE id = ?',
            (schedule, face_id)
        )
        return True


class TaskModel:
    """Modelo para operaciones CRUD de tareas"""

    @staticmethod
    def create(person_id: int, title: str, description: str = '', priority: str = 'media', due_date: str = None) -> int:
        """Crear nueva tarea"""
        conn = Database.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO tasks (person_id, title, description, priority, due_date) VALUES (?, ?, ?, ?, ?)',
            (person_id, title, description, priority, due_date)
        )
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id

    @staticmethod
    def get_tasks_by_person(person_id: int, status: str = None) -> List[Dict]:
        """Obtener tareas de una persona"""
        if status:
            query = '''
                SELECT id, title, description, priority, status, due_date, created_at
                FROM tasks
                WHERE person_id = ? AND status = ?
                ORDER BY priority DESC, due_date ASC
            '''
            return Database.fetch_all(query, (person_id, status))
        else:
            query = '''
                SELECT id, title, description, priority, status, due_date, created_at
                FROM tasks
                WHERE person_id = ?
                ORDER BY priority DESC, due_date ASC
            '''
            return Database.fetch_all(query, (person_id,))

    @staticmethod
    def get_today_tasks(person_id: int) -> List[Dict]:
        """Obtener tareas del día para una persona"""
        query = '''
            SELECT id, title, description, priority, status, due_date
            FROM tasks
            WHERE person_id = ? AND date(due_date) = date('now')
            ORDER BY priority DESC
        '''
        return Database.fetch_all(query, (person_id,))

    @staticmethod
    def get_pending_tasks(person_id: int) -> List[Dict]:
        """Obtener tareas pendientes de una persona"""
        return TaskModel.get_tasks_by_person(person_id, 'pendiente')

    @staticmethod
    def update_status(task_id: int, status: str) -> bool:
        """Actualizar estado de una tarea"""
        Database.execute_query(
            'UPDATE tasks SET status = ? WHERE id = ?',
            (status, task_id)
        )
        return True

    @staticmethod
    def delete(task_id: int) -> bool:
        """Eliminar una tarea"""
        Database.execute_query('DELETE FROM tasks WHERE id = ?', (task_id,))
        return True


class AttendanceModel:
    """Modelo para registro de asistencia"""

    @staticmethod
    def check_in(person_id: int) -> int:
        """Registrar entrada"""
        import datetime

        conn = Database.get_connection()
        cursor = conn.cursor()

        # Verificar si ya tiene check-in hoy
        today = datetime.date.today()
        cursor.execute(
            'SELECT id FROM attendance WHERE person_id = ? AND date = ?',
            (person_id, today)
        )
        existing = cursor.fetchone()

        if existing:
            # Actualizar check-in
            cursor.execute(
                'UPDATE attendance SET check_in = datetime("now", "localtime") WHERE id = ?',
                (existing['id'],)
            )
            attendance_id = existing['id']
        else:
            # Crear nuevo registro
            cursor.execute(
                'INSERT INTO attendance (person_id, check_in, date) VALUES (?, datetime("now", "localtime"), ?)',
                (person_id, today)
            )
            attendance_id = cursor.lastrowid

        conn.commit()
        conn.close()
        return attendance_id

    @staticmethod
    def check_out(person_id: int) -> bool:
        """Registrar salida"""
        import datetime

        today = datetime.date.today()
        Database.execute_query(
            'UPDATE attendance SET check_out = datetime("now", "localtime") WHERE person_id = ? AND date = ?',
            (person_id, today)
        )
        return True

    @staticmethod
    def get_today_attendance(person_id: int) -> Optional[Dict]:
        """Obtener registro de asistencia del día"""
        import datetime

        today = datetime.date.today()
        query = '''
            SELECT id, check_in, check_out, date
            FROM attendance
            WHERE person_id = ? AND date = ?
        '''
        return Database.fetch_one(query, (person_id, today))
