/**
 * Aplicación de Reconocimiento Facial - Frontend
 * Maneja toda la interacción con el usuario y comunicación con el backend
 */

// Cargar rostros al cargar la página
document.addEventListener('DOMContentLoaded', function() {
    loadPersons();
    setupFormHandlers();
    setupImagePreviews();
});

/**
 * Configurar manejadores de eventos para formularios
 */
function setupFormHandlers() {
    // Formulario de reconocimiento
    document.getElementById('recognitionForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        await recognizeFace();
    });
}

/**
 * Configurar previsualizaciones de imágenes
 */
function setupImagePreviews() {
    // Preview para reconocimiento
    document.getElementById('recognizeImage').addEventListener('change', (e) => {
        previewImage(e.target, 'recognizePreview');
    });
}

/**
 * Previsualizar imagen seleccionada
 */
function previewImage(input, previewId) {
    const preview = document.getElementById(previewId);
    preview.innerHTML = '';

    if (input.files && input.files[0]) {
        const reader = new FileReader();

        reader.onload = function(e) {
            const img = document.createElement('img');
            img.src = e.target.result;
            preview.appendChild(img);
        };

        reader.readAsDataURL(input.files[0]);
    }
}

/**
 * Reconocer rostro en la imagen seleccionada
 */
async function recognizeFace() {
    const form = document.getElementById('recognitionForm');
    const resultDiv = document.getElementById('recognitionResult');
    const submitBtn = form.querySelector('button[type="submit"]');

    // Obtener imagen del formulario
    const imageInput = document.getElementById('recognizeImage');
    if (!imageInput.files || !imageInput.files[0]) {
        showResult(resultDiv, 'error', 'Por favor selecciona una imagen');
        return;
    }

    // Preparar FormData
    const formData = new FormData();
    formData.append('image', imageInput.files[0]);

    // Deshabilitar botón durante el proceso
    submitBtn.disabled = true;
    submitBtn.textContent = 'Reconociendo...';

    try {
        const response = await fetch('/api/recognize', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            const result = data.result;

            if (result.recognized) {
                // Rostro reconocido
                showResult(
                    resultDiv,
                    'success',
                    `¡Rostro reconocido!`,
                    `
                        <div class="result-details">
                            <p><strong>Persona:</strong> ${result.person.name}</p>
                            <p><strong>ID:</strong> ${result.person.id}</p>
                            <p><strong>Confianza:</strong> ${result.confidence}%</p>
                            <p><strong>Distancia:</strong> ${result.distance}</p>
                        </div>
                    `
                );
            } else {
                // Rostro no reconocido
                const errorMsg = result.error || 'Rostro no reconocido en la base de datos';
                showResult(
                    resultDiv,
                    'warning',
                    'Rostro no reconocido',
                    `
                        <div class="result-details">
                            <p>${errorMsg}</p>
                            ${result.distance ? `<p><strong>Mejor coincidencia - Distancia:</strong> ${result.distance}</p>` : ''}
                            ${result.confidence ? `<p><strong>Confianza:</strong> ${result.confidence}%</p>` : ''}
                        </div>
                    `
                );
            }
        } else {
            showResult(resultDiv, 'error', `Error: ${data.error}`);
        }
    } catch (error) {
        showResult(resultDiv, 'error', `Error de conexión: ${error.message}`);
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Reconocer Rostro';
    }
}

/**
 * Cargar y mostrar todas las personas registradas (multi-imagen y compatibilidad)
 */
async function loadPersons() {
    const facesListDiv = document.getElementById('facesList');
    const facesCountSpan = document.getElementById('facesCount');

    facesListDiv.innerHTML = '<p class="empty-state">Cargando personas...</p>';

    try {
        const response = await fetch('/api/persons');
        const data = await response.json();

        if (data.success) {
            const persons = data.persons;
            facesCountSpan.textContent = persons.length;

            if (persons.length === 0) {
                facesListDiv.innerHTML = '<p class="empty-state">No hay personas registradas</p>';
                return;
            }

            // Crear grid de personas
            facesListDiv.innerHTML = persons.map(person => {
                // Obtener la primera imagen de la carpeta
                const folderName = person.folder_path.split(/[\\/]/).pop();
                const imagePath = `/data/faces/${folderName}/image_01.jpg`;

                return `
                    <div class="face-item">
                        <div class="face-image-container">
                            <img src="${imagePath}" alt="${person.name}" onerror="this.parentElement.innerHTML='<div class=\\'face-placeholder\\'>${person.name.charAt(0).toUpperCase()}</div>'">
                        </div>
                        <h4>${person.name}</h4>
                        <p class="face-id">ID: ${person.id}</p>
                        <p class="face-images">${person.image_count} imagen${person.image_count !== 1 ? 'es' : ''}</p>
                        <p class="face-date">${new Date(person.created_at).toLocaleDateString('es-ES')}</p>
                        <div class="face-actions">
                            <button class="btn btn-info btn-sm" onclick="openPersonModal(${person.id})">
                                Detalles
                            </button>
                            <button class="btn btn-danger btn-sm" onclick="deletePerson(${person.id}, '${person.name}')">
                                Eliminar
                            </button>
                        </div>
                    </div>
                `;
            }).join('');
        } else {
            facesListDiv.innerHTML = `<p class="empty-state">Error: ${data.error}</p>`;
        }
    } catch (error) {
        facesListDiv.innerHTML = `<p class="empty-state">Error de conexión: ${error.message}</p>`;
    }
}

/**
 * Eliminar una persona del sistema
 */
async function deletePerson(personId, personName) {
    if (!confirm(`¿Estás seguro de eliminar a ${personName} y todas sus imágenes?`)) {
        return;
    }

    try {
        const response = await fetch(`/api/persons/${personId}`, {
            method: 'DELETE'
        });

        const data = await response.json();

        if (data.success) {
            alert(data.message);
            loadPersons();
        } else {
            alert(`Error: ${data.error}`);
        }
    } catch (error) {
        alert(`Error de conexión: ${error.message}`);
    }
}

/**
 * Mostrar resultado en un div con estilo específico
 */
function showResult(resultDiv, type, message, details = '') {
    resultDiv.style.display = 'block';
    resultDiv.className = `result-box ${type}`;
    resultDiv.innerHTML = `
        <p>${message}</p>
        ${details}
    `;

    // Auto-ocultar después de 10 segundos (solo para mensajes de éxito)
    if (type === 'success') {
        setTimeout(() => {
            resultDiv.style.display = 'none';
        }, 10000);
    }
}

// ============================================================================
//                     FUNCIONES DE CÁMARA EN VIVO
// ============================================================================

let isCameraActive = false;

/**
 * Iniciar streaming de cámara con reconocimiento en tiempo real
 */
function startCamera() {
    const cameraFeed = document.getElementById('cameraFeed');
    const resultDiv = document.getElementById('liveRecognitionResult');

    // Mostrar feed de cámara
    cameraFeed.style.display = 'block';
    cameraFeed.src = '/api/camera/stream-recognition';
    isCameraActive = true;

    showResult(resultDiv, 'success', 'Cámara iniciada - Reconocimiento en tiempo real activo');

    return Promise.resolve();
}

/**
 * Detener streaming de cámara
 */
function stopCamera() {
    const cameraFeed = document.getElementById('cameraFeed');
    const resultDiv = document.getElementById('liveRecognitionResult');

    // Detener stream
    cameraFeed.src = '';
    cameraFeed.style.display = 'none';
    isCameraActive = false;

    // Liberar cámara en el backend
    fetch('/api/camera/release', { method: 'POST' });

    showResult(resultDiv, 'warning', 'Cámara detenida');
}

/**
 * Capturar frame actual y reconocer rostro
 */
async function captureAndRecognize() {
    const resultDiv = document.getElementById('liveRecognitionResult');

    try {
        const response = await fetch('/api/camera/recognize-live', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            const result = data.result;

            if (result.recognized) {
                // Iniciar llamada automática con ElevenLabs
                if (typeof onFaceDetected === 'function') {
                    onFaceDetected(result.person.name);
                }

                const workInfo = result.work_info || {};
                const schedule = workInfo.work_schedule || {};
                const todayTasks = workInfo.today_tasks || [];
                const pendingTasks = workInfo.pending_tasks || [];
                const attendance = workInfo.attendance || {};

                // Formatear tareas del día
                const todayTasksHTML = todayTasks.length > 0
                    ? todayTasks.map(task => `
                        <li class="task-item priority-${task.priority}">
                            <strong>${task.title}</strong>
                            ${task.description ? `<br><span class="task-desc">${task.description}</span>` : ''}
                            <span class="task-status">${task.status}</span>
                        </li>
                    `).join('')
                    : '<li class="empty">Sin tareas para hoy</li>';

                // Formatear pendientes
                const pendingTasksHTML = pendingTasks.length > 0
                    ? pendingTasks.map(task => `
                        <li class="task-item priority-${task.priority}">
                            <strong>${task.title}</strong>
                            ${task.due_date ? `<br><span class="task-date">Vence: ${task.due_date}</span>` : ''}
                        </li>
                    `).join('')
                    : '<li class="empty">Sin tareas pendientes</li>';

                showResult(
                    resultDiv,
                    'success',
                    `¡Bienvenido/a, ${result.person.name}!`,
                    `
                        <div class="work-dashboard">
                            <div class="result-details">
                                <p><strong>ID:</strong> ${result.person.id}</p>
                                <p><strong>Confianza:</strong> ${result.confidence}%</p>
                            </div>

                            <div class="work-schedule">
                                <h4>⏰ Horario Laboral</h4>
                                <p><strong>Entrada:</strong> ${schedule.start || '09:00'}</p>
                                <p><strong>Salida:</strong> ${schedule.end || '18:00'}</p>
                                <p><strong>Descanso:</strong> ${schedule.break_start || '13:00'} - ${schedule.break_end || '14:00'}</p>
                            </div>

                            <div class="attendance-info">
                                <h4>📅 Asistencia Hoy</h4>
                                <p><strong>Entrada registrada:</strong> ${attendance.check_in || 'Ahora'}</p>
                                ${attendance.check_out ? `<p><strong>Salida:</strong> ${attendance.check_out}</p>` : ''}
                            </div>

                            <div class="tasks-section">
                                <h4>📋 Tareas del Día (${todayTasks.length})</h4>
                                <ul class="tasks-list">${todayTasksHTML}</ul>
                            </div>

                            <div class="pending-section">
                                <h4>⏳ Pendientes (${pendingTasks.length})</h4>
                                <ul class="tasks-list">${pendingTasksHTML}</ul>
                            </div>
                        </div>
                    `
                );
            } else {
                const errorMsg = result.error || 'Rostro no reconocido';
                showResult(
                    resultDiv,
                    'warning',
                    'Rostro no reconocido',
                    `<div class="result-details"><p>${errorMsg}</p></div>`
                );
            }
        } else {
            showResult(resultDiv, 'error', `Error: ${data.error}`);
        }
    } catch (error) {
        showResult(resultDiv, 'error', `Error de conexión: ${error.message}`);
    }
}

// ==============================================
// Multi-Image Capture Functionality
// ==============================================

let multiCaptureImages = [];
let multiCaptureCountdown = null;
const MULTI_CAPTURE_MIN = 5;

async function startMultiCapture() {
    const nameInput = document.getElementById('multiPersonName');

    if (!nameInput.value.trim()) {
        alert('Por favor ingresa el nombre de la persona primero');
        nameInput.focus();
        return;
    }

    // Ensure camera is started
    if (!isCameraActive) {
        await startCamera();
        // Wait a moment for camera to stabilize
        await new Promise(resolve => setTimeout(resolve, 1000));
    }

    // Reset state
    multiCaptureImages = [];
    updateMultiCaptureUI();

    // Show progress UI
    document.getElementById('multiCaptureProgress').style.display = 'block';
    document.getElementById('cancelMultiBtn').style.display = 'inline-block';
    document.querySelector('.multi-capture-controls .btn-primary').style.display = 'none';

    // Start countdown for first capture
    startCaptureCountdown();
}

function startCaptureCountdown() {
    let countdown = 3;
    const timerElement = document.getElementById('countdownTimer');

    timerElement.textContent = countdown;

    multiCaptureCountdown = setInterval(() => {
        countdown--;
        if (countdown > 0) {
            timerElement.textContent = countdown;
        } else {
            clearInterval(multiCaptureCountdown);
            timerElement.textContent = '¡Capturando!';
            captureMultiImage();
        }
    }, 1000);
}

async function captureMultiImage() {
    try {
        const response = await fetch('/api/camera/capture', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            // Convert base64 to blob
            const base64Data = data.image.split(',')[1];
            const blob = base64ToBlob(base64Data, 'image/jpeg');

            multiCaptureImages.push({
                blob: blob,
                dataUrl: data.image
            });

            updateMultiCaptureUI();

            // Check if we need more captures
            if (multiCaptureImages.length < MULTI_CAPTURE_MIN) {
                // Wait before next capture
                setTimeout(() => {
                    startCaptureCountdown();
                }, 1000);
            } else {
                // Allow user to submit or capture more
                document.getElementById('countdownTimer').textContent = '✓ Listo para registrar';
                document.getElementById('submitMultiBtn').style.display = 'block';

                // Show option to capture more
                setTimeout(() => {
                    const timerElement = document.getElementById('countdownTimer');
                    timerElement.innerHTML = '✓ Listo para registrar<br><small style="font-size: 0.6em;">Puedes capturar más imágenes si lo deseas</small>';
                }, 500);
            }
        }
    } catch (error) {
        console.error('Error capturing image:', error);
        document.getElementById('countdownTimer').textContent = 'Error al capturar';
    }
}

function updateMultiCaptureUI() {
    const count = multiCaptureImages.length;
    const target = Math.max(MULTI_CAPTURE_MIN, multiCaptureImages.length);

    // Update counter
    document.getElementById('captureCount').textContent = count;
    document.getElementById('captureTarget').textContent = target;

    // Update progress bar
    const progress = (count / MULTI_CAPTURE_MIN) * 100;
    document.getElementById('progressFill').style.width = Math.min(progress, 100) + '%';

    // Update preview grid
    const previewGrid = document.getElementById('multiCapturePreview');
    previewGrid.innerHTML = '';

    multiCaptureImages.forEach((img, index) => {
        const imgElement = document.createElement('img');
        imgElement.src = img.dataUrl;
        imgElement.alt = `Captura ${index + 1}`;
        imgElement.title = `Imagen ${index + 1}`;
        previewGrid.appendChild(imgElement);
    });
}

function cancelMultiCapture() {
    // Clear intervals
    if (multiCaptureCountdown) {
        clearInterval(multiCaptureCountdown);
    }

    // Reset state
    multiCaptureImages = [];

    // Hide UI elements
    document.getElementById('multiCaptureProgress').style.display = 'none';
    document.getElementById('cancelMultiBtn').style.display = 'none';
    document.getElementById('submitMultiBtn').style.display = 'none';
    document.querySelector('.multi-capture-controls .btn-primary').style.display = 'inline-block';

    // Clear preview
    document.getElementById('multiCapturePreview').innerHTML = '';
    document.getElementById('countdownTimer').textContent = '';
}

// Handle multi-person form submission
document.getElementById('addPersonForm').addEventListener('submit', async (e) => {
    e.preventDefault();

    const nameInput = document.getElementById('multiPersonName');
    const resultDiv = document.getElementById('addPersonResult');
    const submitBtn = document.getElementById('submitMultiBtn');

    if (multiCaptureImages.length < MULTI_CAPTURE_MIN) {
        showResult(resultDiv, 'error', `Se requieren al menos ${MULTI_CAPTURE_MIN} imágenes. Actualmente tienes ${multiCaptureImages.length}.`);
        return;
    }

    // Create FormData
    const formData = new FormData();
    formData.append('name', nameInput.value.trim());

    // Add all captured images
    multiCaptureImages.forEach((img, index) => {
        formData.append('images', img.blob, `image_${index + 1}.jpg`);
    });

    // Disable button
    submitBtn.disabled = true;
    submitBtn.textContent = 'Registrando...';

    try {
        const response = await fetch('/api/persons', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            showResult(resultDiv, 'success', data.message);

            // Reset form
            document.getElementById('addPersonForm').reset();
            cancelMultiCapture();

            // Reload persons list
            setTimeout(() => {
                loadPersons();
            }, 500);
        } else {
            showResult(resultDiv, 'error', `Error: ${data.error}`);
        }
    } catch (error) {
        showResult(resultDiv, 'error', `Error de conexión: ${error.message}`);
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Registrar Persona';
    }
});

// Helper function to convert base64 to blob
function base64ToBlob(base64, mimeType) {
    const byteCharacters = atob(base64);
    const byteNumbers = new Array(byteCharacters.length);

    for (let i = 0; i < byteCharacters.length; i++) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
    }

    const byteArray = new Uint8Array(byteNumbers);
    return new Blob([byteArray], { type: mimeType });
}

// ==============================================
// Person Details Modal Functionality
// ==============================================

let currentPersonId = null;
let modalCaptureImages = [];
let modalCaptureCountdown = null;

async function openPersonModal(personId) {
    currentPersonId = personId;
    const modal = document.getElementById('personModal');

    // Mostrar modal
    modal.style.display = 'block';

    // Limpiar estado previo
    modalCaptureImages = [];
    document.getElementById('modalCapturePreview').innerHTML = '';
    document.getElementById('modalCaptureProgress').style.display = 'none';
    document.getElementById('modalSubmitBtn').style.display = 'none';
    document.getElementById('modalAddResult').style.display = 'none';

    try {
        // Cargar detalles de la persona
        const response = await fetch(`/api/persons/${personId}`);
        const data = await response.json();

        if (data.success) {
            const person = data.person;

            // Actualizar información del modal
            document.getElementById('modalPersonName').textContent = person.name;
            document.getElementById('modalPersonId').textContent = person.id;
            document.getElementById('modalImageCount').textContent = person.image_count;
            document.getElementById('modalCreatedAt').textContent = new Date(person.created_at).toLocaleDateString('es-ES');

            // Cargar imágenes
            loadPersonImages(person);
        } else {
            alert('Error al cargar detalles: ' + data.error);
            closePersonModal();
        }
    } catch (error) {
        alert('Error de conexión: ' + error.message);
        closePersonModal();
    }
}

function loadPersonImages(person) {
    const imagesGrid = document.getElementById('modalImagesGrid');
    const folderName = person.folder_path.split(/[\\/]/).pop();

    if (!person.images || person.images.length === 0) {
        imagesGrid.innerHTML = '<p class="empty-state">No hay imágenes</p>';
        return;
    }

    imagesGrid.innerHTML = person.images.map((imagePath, index) => {
        const filename = imagePath.split(/[\\/]/).pop();
        const fullPath = `/data/faces/${folderName}/${filename}`;

        return `
            <div class="modal-image-item">
                <img src="${fullPath}" alt="Imagen ${index + 1}">
                <div class="image-actions">
                    <span class="image-number">Imagen ${index + 1}</span>
                    <button class="btn btn-danger btn-xs" onclick="deletePersonImage(${person.id}, '${imagePath}', ${index + 1})">
                        Eliminar
                    </button>
                </div>
            </div>
        `;
    }).join('');
}

async function deletePersonImage(personId, imagePath, imageNumber) {
    if (!confirm(`¿Estás seguro de eliminar la imagen ${imageNumber}?`)) {
        return;
    }

    try {
        const response = await fetch(`/api/persons/${personId}/images`, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ image_path: imagePath })
        });

        const data = await response.json();

        if (data.success) {
            // Recargar detalles del modal
            openPersonModal(personId);
            // Recargar lista de personas
            loadPersons();
        } else {
            alert('Error: ' + data.error);
        }
    } catch (error) {
        alert('Error de conexión: ' + error.message);
    }
}

function closePersonModal() {
    document.getElementById('personModal').style.display = 'none';
    currentPersonId = null;

    // Limpiar captura si está activa
    if (modalCaptureCountdown) {
        clearInterval(modalCaptureCountdown);
    }
    modalCaptureImages = [];
}

// Captura de imágenes en el modal
async function startModalMultiCapture() {
    // Asegurar que la cámara esté activa
    if (!isCameraActive) {
        await startCamera();
        await new Promise(resolve => setTimeout(resolve, 1000));
    }

    // Resetear estado
    modalCaptureImages = [];
    document.getElementById('modalCapturePreview').innerHTML = '';

    // Mostrar UI de progreso
    document.getElementById('modalCaptureProgress').style.display = 'block';
    document.getElementById('modalCancelBtn').style.display = 'inline-block';
    document.querySelector('.add-images-controls .btn-primary').style.display = 'none';

    // Iniciar captura
    startModalCaptureCountdown();
}

function startModalCaptureCountdown() {
    let countdown = 3;
    const timerElement = document.getElementById('modalCountdownTimer');

    timerElement.textContent = countdown;

    modalCaptureCountdown = setInterval(() => {
        countdown--;
        if (countdown > 0) {
            timerElement.textContent = countdown;
        } else {
            clearInterval(modalCaptureCountdown);
            timerElement.textContent = '¡Capturando!';
            captureModalImage();
        }
    }, 1000);
}

async function captureModalImage() {
    try {
        const response = await fetch('/api/camera/capture', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {
            const base64Data = data.image.split(',')[1];
            const blob = base64ToBlob(base64Data, 'image/jpeg');

            modalCaptureImages.push({
                blob: blob,
                dataUrl: data.image
            });

            updateModalCaptureUI();

            // Mostrar botón de guardar
            document.getElementById('modalSubmitBtn').style.display = 'block';
            document.getElementById('modalCountdownTimer').textContent = '¡Listo! Puedes capturar más o guardar';
        }
    } catch (error) {
        console.error('Error capturing image:', error);
        document.getElementById('modalCountdownTimer').textContent = 'Error al capturar';
    }
}

function updateModalCaptureUI() {
    const count = modalCaptureImages.length;
    document.getElementById('modalCaptureCount').textContent = count;

    const previewGrid = document.getElementById('modalCapturePreview');
    previewGrid.innerHTML = modalCaptureImages.map((img, index) => {
        return `<img src="${img.dataUrl}" alt="Captura ${index + 1}" title="Imagen ${index + 1}">`;
    }).join('');
}

function cancelModalCapture() {
    if (modalCaptureCountdown) {
        clearInterval(modalCaptureCountdown);
    }

    modalCaptureImages = [];
    document.getElementById('modalCaptureProgress').style.display = 'none';
    document.getElementById('modalCancelBtn').style.display = 'none';
    document.getElementById('modalSubmitBtn').style.display = 'none';
    document.querySelector('.add-images-controls .btn-primary').style.display = 'inline-block';
    document.getElementById('modalCapturePreview').innerHTML = '';
    document.getElementById('modalCountdownTimer').textContent = '';
}

async function submitModalImages() {
    if (modalCaptureImages.length === 0) {
        alert('No hay imágenes para guardar');
        return;
    }

    const resultDiv = document.getElementById('modalAddResult');
    const submitBtn = document.getElementById('modalSubmitBtn');

    // Crear FormData
    const formData = new FormData();
    modalCaptureImages.forEach((img, index) => {
        formData.append('images', img.blob, `image_${index + 1}.jpg`);
    });

    submitBtn.disabled = true;
    submitBtn.textContent = 'Guardando...';

    try {
        const response = await fetch(`/api/persons/${currentPersonId}/images`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            showResult(resultDiv, 'success', data.message);

            // Limpiar captura
            cancelModalCapture();

            // Recargar detalles
            setTimeout(() => {
                openPersonModal(currentPersonId);
                loadPersons();
            }, 500);
        } else {
            showResult(resultDiv, 'error', 'Error: ' + data.error);
        }
    } catch (error) {
        showResult(resultDiv, 'error', 'Error de conexión: ' + error.message);
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Guardar Nuevas Imágenes';
    }
}

// Cerrar modal al hacer clic fuera
window.onclick = function(event) {
    const modal = document.getElementById('personModal');
    if (event.target === modal) {
        closePersonModal();
    }
}
