# Sistema de Reconocimiento Facial con Gestión Laboral

Sistema web completo de reconocimiento facial usando OpenCV, que incluye gestión de asistencia, horarios laborales y tareas.

## Características

- ✅ Reconocimiento facial en tiempo real con cámara web
- ✅ Registro con múltiples imágenes (5+) para mayor precisión
- ✅ Sistema de captura automática con temporizador
- ✅ Embeddings promediados para mejor reconocimiento
- ✅ Gestión de rostros (agregar, listar, eliminar)
- ✅ Registro automático de asistencia
- ✅ Horarios laborales personalizados
- ✅ Gestión de tareas diarias y pendientes
- ✅ Dashboard personalizado al reconocer un rostro
- ✅ API REST completa

---

## Instalación Rápida

### 1. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 2. Ejecutar
```bash
python run.py
```

### 3. Abrir navegador
```
http://localhost:5000
```

---

## Uso

### Reconocimiento con Cámara
1. Click **"Iniciar Cámara"** → Ver stream en tiempo real
2. Click **"Capturar y Reconocer"** → Ver dashboard con:
   - Horario laboral
   - Tareas del día
   - Tareas pendientes
   - Registro de asistencia

### Registrar Nueva Persona
1. Ingresar nombre de la persona
2. Click **"Iniciar Captura Múltiple (5+ fotos)"**
3. El sistema capturará automáticamente 5 imágenes con cuenta regresiva (3 segundos entre cada captura)
4. Revisar las imágenes capturadas en la vista previa
5. Click **"Registrar Persona"**
6. La persona quedará registrada con múltiples imágenes para mejor reconocimiento

---

## Tecnologías

- **Backend**: Flask 3.0
- **Reconocimiento**: OpenCV + Haar Cascades
- **Base de Datos**: SQLite
- **Frontend**: HTML/CSS/JavaScript

---

## Estructura

```
FaceID/
├── app/
│   ├── models/database.py          # SQLite + modelos
│   ├── services/
│   │   ├── face_recognition_service.py
│   │   └── storage_service.py
│   └── routes/
│       ├── face_routes.py
│       ├── camera_routes.py
│       └── web_routes.py
├── static/
│   ├── css/styles.css
│   └── js/app.js
├── templates/index.html
├── data/
│   ├── faces/
│   └── faces.db
├── config.py
├── run.py
└── requirements.txt
```

---

## API REST

### Personas (Múltiples Imágenes - Recomendado)
```bash
GET    /api/persons            # Listar personas
POST   /api/persons            # Registrar persona con 5+ imágenes
GET    /api/persons/<id>       # Obtener detalles de persona
DELETE /api/persons/<id>       # Eliminar persona
POST   /api/persons/<id>/images  # Agregar más imágenes a persona
```

### Reconocimiento
```bash
POST   /api/recognize          # Reconocer rostro desde archivo
```

### Cámara
```bash
GET  /api/camera/stream-recognition  # Stream con nombres
POST /api/camera/recognize-live      # Capturar + reconocer
POST /api/camera/capture              # Capturar imagen
GET  /api/camera/status               # Estado cámara
```

---

## Configuración

Editar `config.py`:

```python
FACE_RECOGNITION_TOLERANCE = 0.3  # Umbral (0.25-0.35)
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # Tamaño máximo archivo
```

---

## Gestión de Tareas (Python)

```python
from app.models.database import TaskModel, FaceModel
import json

# Configurar horario
schedule = {"start": "09:00", "end": "18:00"}
FaceModel.update_work_schedule(1, json.dumps(schedule))

# Agregar tarea
TaskModel.create(
    person_id=1,
    title="Revisar código",
    priority="alta",
    due_date="2024-12-18"
)
```

---

## Solución de Problemas

**No detecta rostro**: Verifica iluminación y que esté de frente
**Cámara no funciona**: Verifica permisos y que no esté en uso
**Lento**: Reduce resolución en `camera_routes.py`

---

## Seguridad

⚠️ MVP para desarrollo. Para producción implementar:
- Autenticación JWT
- Rate limiting
- HTTPS

---

**Versión**: 2.0.0 (Multi-Image Recognition + OpenCV + Gestión Laboral)

---

## Notas sobre Reconocimiento Multi-Imagen

El sistema utiliza registro con múltiples imágenes por persona para máxima precisión:

- **Mínimo requerido**: 5 imágenes por persona
- **Captura automática**: El sistema captura las 5 imágenes secuencialmente con cuenta regresiva
- **Ventajas**:
  - Mayor precisión en diferentes ángulos y condiciones de iluminación
  - Promedio de embeddings para mejor generalización
  - Reducción de falsos positivos y negativos
  - Reconocimiento más robusto en tiempo real
- **Almacenamiento**: Las imágenes se guardan en carpetas individuales: `data/faces/{nombre_persona}/image_01.jpg, image_02.jpg, ...`
- **Vista de personas**: La lista muestra la primera imagen de cada persona y el total de imágenes registradas
