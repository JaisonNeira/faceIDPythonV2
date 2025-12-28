/**
 * Monolith UI - Sistema de reconocimiento facial con interfaz futurista
 * Integración con cámara en vivo y ElevenLabs
 */

let isCameraActive = false;
let recognitionInterval = null;
let hasDetectedFace = false;
let lastRecognizedPerson = null;

// Elementos del DOM
const cameraFeed = document.getElementById('cameraFeed');
const faceTracker = document.getElementById('faceTracker');
const nexus = document.getElementById('nexus');
const speechText = document.getElementById('speechText');
const waveform = document.getElementById('waveform');
const systemStatus = document.getElementById('systemStatus');
const detectionInfo = document.getElementById('detectionInfo');
const neuralMesh = document.getElementById('neuralMesh');
const startCameraBtn = document.getElementById('startCameraBtn');
const endCallBtn = document.getElementById('endCallBtn');
const callStatusMonolith = document.getElementById('callStatusMonolith');

// Crear barras de waveform
function initWaveform() {
    waveform.innerHTML = '';
    for (let i = 0; i < 20; i++) {
        const bar = document.createElement('div');
        bar.className = 'bar';
        bar.style.animationDelay = `${i * 0.05}s`;
        waveform.appendChild(bar);
    }
}

// Inicializar cámara
async function startCamera() {
    try {
        updateSystemStatus('connecting', 'Iniciando sistema de cámara...');
        
        // Mostrar feed de cámara
        cameraFeed.style.display = 'block';
        cameraFeed.src = '/api/camera/stream-recognition';
        isCameraActive = true;
        
        // Mostrar bracket de detección
        faceTracker.classList.add('active');
        
        updateSystemStatus('online', 'System Online');
        detectionInfo.textContent = 'Escaneando área...';
        neuralMesh.textContent = 'Neural Mesh: Active';
        
        // Iniciar reconocimiento automático cada 3 segundos
        recognitionInterval = setInterval(captureAndRecognize, 3000);
        
        // Actualizar botones
        startCameraBtn.style.display = 'none';
        
        speechText.textContent = 'Sistema activo. Esperando detección facial...';
        
    } catch (error) {
        console.error('Error al iniciar cámara:', error);
        updateSystemStatus('error', 'Error al iniciar cámara');
        speechText.textContent = 'Error al inicializar el sistema de cámara.';
    }
}

// Detener cámara
function stopCamera() {
    if (recognitionInterval) {
        clearInterval(recognitionInterval);
        recognitionInterval = null;
    }
    
    cameraFeed.src = '';
    cameraFeed.style.display = 'none';
    isCameraActive = false;
    
    faceTracker.classList.remove('active', 'detected');
    
    updateSystemStatus('offline', 'System Offline');
    detectionInfo.textContent = 'Sistema detenido';
    neuralMesh.textContent = 'Neural Mesh: Standby';
    
    startCameraBtn.style.display = 'inline-block';
    
    // Liberar cámara en el backend
    fetch('/api/camera/release', { method: 'POST' });
}

// Capturar y reconocer rostro
async function captureAndRecognize() {
    if (!isCameraActive) return;
    
    try {
        const response = await fetch('/api/camera/recognize-live', {
            method: 'POST'
        });
        
        const data = await response.json();
        
        if (data.success && data.result) {
            const result = data.result;
            
            if (result.recognized) {
                handleFaceDetected(result);
            } else {
                handleNoFace(result);
            }
        }
    } catch (error) {
        console.error('Error en reconocimiento:', error);
    }
}

// Manejar rostro detectado
function handleFaceDetected(result) {
    const personName = result.person.name;
    const confidence = result.confidence;
    
    // Activar bracket de detección
    faceTracker.classList.add('detected');
    
    // Animar bracket (simulación de tracking)
    const randomX = (Math.random() - 0.5) * 40;
    const randomY = (Math.random() - 0.5) * 40;
    faceTracker.style.transform = `translate(calc(-50% + ${randomX}px), calc(-50% + ${randomY}px)) scale(1.05)`;
    
    // Actualizar información
    detectionInfo.innerHTML = `<strong style="color: #d4af37;">${personName}</strong> detectado`;
    neuralMesh.innerHTML = `Confianza: <strong style="color: #00f2ff;">${confidence}%</strong>`;
    
    // Si es la primera detección, iniciar llamada
    if (!hasDetectedFace || lastRecognizedPerson !== personName) {
        hasDetectedFace = true;
        lastRecognizedPerson = personName;
        
        // Fase 1: Análisis
        speechText.textContent = `Analizando topografía facial de ${personName}...`;
        
        setTimeout(() => {
            // Fase 2: Confirmación
            speechText.textContent = `Identidad confirmada: ${personName}. Inicializando protocolo de saludo.`;
            nexus.classList.add('is-speaking');
            
            setTimeout(() => {
                // Fase 3: Iniciar llamada con ElevenLabs
                if (typeof onFaceDetected === 'function') {
                    onFaceDetected(personName);
                }
                
                speechText.style.color = '#fff';
                speechText.textContent = `Bienvenido de vuelta, ${personName}. Todos los sistemas del Monolito están funcionando a máxima eficiencia. ¿Cómo puedo asistirte hoy?`;
                
                // Mostrar botón de finalizar llamada
                endCallBtn.style.display = 'inline-block';
                
            }, 2000);
        }, 1500);
    } else {
        // Ya fue detectado antes, solo actualizar texto
        speechText.textContent = `Monitoreando presencia de ${personName}...`;
    }
}

// Manejar cuando no hay rostro
function handleNoFace(result) {
    faceTracker.classList.remove('detected');
    faceTracker.style.transform = 'translate(-50%, -50%) scale(1)';
    
    if (result.error && result.error.includes('No se detectó')) {
        detectionInfo.textContent = 'Escaneando área...';
        neuralMesh.textContent = 'Neural Mesh: Searching';
    }
}

// Actualizar estado del sistema
function updateSystemStatus(status, message) {
    systemStatus.textContent = message;
    systemStatus.className = 'status-active';
    
    // Cambiar color según estado
    switch(status) {
        case 'online':
            systemStatus.style.color = '#00f2ff';
            break;
        case 'connecting':
            systemStatus.style.color = '#d4af37';
            break;
        case 'error':
            systemStatus.style.color = '#ff4444';
            break;
        case 'offline':
            systemStatus.style.color = '#666';
            break;
    }
}

// Sobrescribir funciones de ElevenLabs para integración
const originalUpdateCallStatus = window.updateCallStatus;
window.updateCallStatus = function(status, message) {
    if (originalUpdateCallStatus) {
        originalUpdateCallStatus(status, message);
    }
    
    // Actualizar UI del monolito
    callStatusMonolith.textContent = message;
    
    if (status === 'conectado') {
        nexus.classList.add('is-speaking');
        callStatusMonolith.style.color = '#00f2ff';
    } else if (status === 'desconectado') {
        nexus.classList.remove('is-speaking');
        callStatusMonolith.style.color = '#666';
        speechText.style.color = '#aaa';
        endCallBtn.style.display = 'none';
    } else if (status === 'error') {
        callStatusMonolith.style.color = '#ff4444';
    }
};

// Sobrescribir addTranscriptMessage para mostrar en el monolito
const originalAddTranscriptMessage = window.addTranscriptMessage;
window.addTranscriptMessage = function(role, content) {
    if (originalAddTranscriptMessage) {
        originalAddTranscriptMessage(role, content);
    }
    
    // Actualizar texto del agente
    if (role === 'agent') {
        speechText.style.color = '#fff';
        speechText.textContent = content;
        nexus.classList.add('is-speaking');
        
        // Quitar animación después de un tiempo
        setTimeout(() => {
            nexus.classList.remove('is-speaking');
        }, 3000);
    } else if (role === 'user') {
        // Opcional: mostrar lo que dijo el usuario
        console.log('Usuario:', content);
    }
};

// Finalizar llamada
function endCall() {
    if (typeof endElevenLabsCall === 'function') {
        endElevenLabsCall();
    }
    
    nexus.classList.remove('is-speaking');
    speechText.style.color = '#aaa';
    speechText.textContent = 'Llamada finalizada. Sistema en espera.';
    endCallBtn.style.display = 'none';
}

// Event listeners
startCameraBtn.addEventListener('click', startCamera);
endCallBtn.addEventListener('click', endCall);

// Parallax sutil del monolito
document.addEventListener('mousemove', (e) => {
    const moveX = (e.clientX - window.innerWidth / 2) * 0.005;
    const moveY = (e.clientY - window.innerHeight / 2) * 0.005;
    document.querySelector('.monolith').style.transform = `rotateY(${moveX}deg) rotateX(${-moveY}deg)`;
});

// Inicialización
document.addEventListener('DOMContentLoaded', function() {
    initWaveform();
    
    // Inicializar ElevenLabs
    if (typeof initElevenLabs === 'function') {
        initElevenLabs();
    }
});

// Limpiar al cerrar
window.addEventListener('beforeunload', () => {
    if (isCameraActive) {
        stopCamera();
    }
});
