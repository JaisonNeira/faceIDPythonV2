/**
 * Módulo de integración con ElevenLabs
 * Maneja llamadas de voz automáticas cuando se detecta un rostro
 */

let elevenLabsConfig = null;
let conversation = null;
let isCallActive = false;
let hasDetectedFaceOnce = false;

/**
 * Inicializar configuración de ElevenLabs
 */
async function initElevenLabs() {
    try {
        const response = await fetch('/api/elevenlabs/config');
        const data = await response.json();
        
        if (data.success) {
            elevenLabsConfig = data.config;
            
            if (!elevenLabsConfig.configured) {
                console.warn('ElevenLabs no está configurado. Agrega las credenciales en config.py');
                updateCallStatus('no_configurado', 'ElevenLabs no configurado');
                return false;
            }
            
            updateCallStatus('listo', 'Sistema de voz listo');
            return true;
        }
    } catch (error) {
        console.error('Error al cargar configuración de ElevenLabs:', error);
        updateCallStatus('error', 'Error al cargar configuración');
        return false;
    }
}

/**
 * Iniciar llamada con ElevenLabs - Implementación manual con WebSocket
 */
async function startElevenLabsCall(personName = 'Usuario') {
    if (isCallActive) {
        console.log('⚠️ Ya hay una llamada activa');
        return;
    }
    
    if (!elevenLabsConfig || !elevenLabsConfig.configured) {
        console.warn('⚠️ ElevenLabs no está configurado');
        updateCallStatus('error', 'ElevenLabs no configurado');
        return;
    }
    
    try {
        updateCallStatus('conectando', 'Solicitando permisos de micrófono...');
        console.log('🎤 Solicitando permisos de micrófono...');
        
        // 1. Solicitar permisos de micrófono PRIMERO
        let stream;
        try {
            stream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    sampleRate: 44100
                } 
            });
            console.log('✅ Permisos de micrófono concedidos');
        } catch (micError) {
            console.error('❌ Error al obtener micrófono:', micError);
            updateCallStatus('error', 'Permiso de micrófono denegado');
            return;
        }
        
        updateCallStatus('conectando', 'Obteniendo URL de conexión...');
        console.log('🔗 Obteniendo URL firmada...');
        
        // 2. Obtener URL firmada
        const signedUrl = await getSignedUrl();
        
        if (!signedUrl) {
            stream.getTracks().forEach(track => track.stop());
            throw new Error('No se pudo obtener URL firmada');
        }
        
        console.log('✅ URL firmada obtenida');
        updateCallStatus('conectando', 'Conectando con ElevenLabs...');
        
        // 3. Conectar WebSocket
        conversation = new WebSocket(signedUrl);
        conversation.binaryType = 'arraybuffer';
        
        // Variables para manejo de audio
        let audioContext = null;
        let audioQueue = [];
        let isPlaying = false;
        
        conversation.onopen = async () => {
            isCallActive = true;
            updateCallStatus('conectado', `🎙️ Conversación activa con ${personName}`);
            console.log('✅ WebSocket conectado - Audio bidireccional activo');
            
            // Nota: El idioma debe estar configurado en el agente desde el dashboard de ElevenLabs
            // No intentamos sobrescribirlo aquí porque algunos agentes no lo permiten
            
            // Configurar Web Audio API para capturar micrófono
            audioContext = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });
            const source = audioContext.createMediaStreamSource(stream);
            const processor = audioContext.createScriptProcessor(2048, 1, 1);
            
            source.connect(processor);
            processor.connect(audioContext.destination);
            
            // Enviar audio del micrófono al WebSocket como JSON
            processor.onaudioprocess = (e) => {
                if (conversation && conversation.readyState === WebSocket.OPEN) {
                    const inputData = e.inputBuffer.getChannelData(0);
                    const pcmData = floatTo16BitPCM(inputData);
                    
                    // Convertir a base64
                    const base64Audio = arrayBufferToBase64(pcmData);
                    
                    // Enviar como mensaje JSON
                    const message = {
                        user_audio_chunk: base64Audio
                    };
                    
                    conversation.send(JSON.stringify(message));
                }
            };
            
            addTranscriptMessage('system', `🎤 Llamada iniciada con ${personName}. Puedes hablar ahora.`);
        };
        
        conversation.onmessage = async (event) => {
            try {
                // Verificar si es audio binario directo
                if (event.data instanceof ArrayBuffer || event.data instanceof Blob) {
                    console.log('🔊 Audio binario recibido');
                    const audioData = event.data instanceof Blob ? await event.data.arrayBuffer() : event.data;
                    audioQueue.push(audioData);
                    
                    if (!isPlaying) {
                        playAudioQueue();
                    }
                    return;
                }
                
                // Parsear mensaje JSON
                const message = JSON.parse(event.data);
                console.log('📨 Mensaje recibido:', message);
                
                // Log de tipos de mensaje para debug
                if (message.type) {
                    console.log(`📋 Tipo de mensaje: ${message.type}`);
                }
                
                // Procesar audio del agente (viene como type: 'audio')
                if (message.type === 'audio' && message.audio_event) {
                    console.log('📦 Estructura audio_event:', Object.keys(message.audio_event));
                    
                    // Extraer el chunk de audio del audio_event
                    const audioChunk = message.audio_event.audio_base_64 || 
                                      message.audio_event.chunk || 
                                      message.audio_event.audio;
                    
                    if (audioChunk) {
                        console.log(`🔊 Audio chunk recibido (${audioChunk.length} caracteres base64)`);
                        
                        try {
                            // Decodificar base64 a ArrayBuffer
                            const audioData = base64ToArrayBuffer(audioChunk);
                            console.log(`✅ Decodificado a ${audioData.byteLength} bytes`);
                            
                            audioQueue.push(audioData);
                            
                            // Reproducir si no está reproduciendo
                            if (!isPlaying) {
                                playAudioQueue();
                            }
                        } catch (e) {
                            console.error('❌ Error al decodificar base64:', e);
                            console.log('Primeros 100 caracteres:', audioChunk.substring(0, 100));
                        }
                    } else {
                        console.warn('⚠️ audio_event sin chunk de audio');
                        console.log('Campos disponibles:', message.audio_event);
                    }
                }
                
                // Procesar transcripción
                if (message.transcript || message.text || message.message) {
                    const content = message.transcript || message.text || message.message;
                    const role = message.role === 'user' || message.source === 'user' ? 'user' : 'agent';
                    console.log(`💬 Transcripción (${role}): ${content}`);
                    addTranscriptMessage(role, content);
                }
                
                // Procesar otros tipos de mensajes
                handleCallMessage(message);
                
            } catch (error) {
                console.error('❌ Error al procesar mensaje:', error);
                console.log('Datos raw:', event.data);
            }
        };
        
        // Función para reproducir cola de audio
        async function playAudioQueue() {
            if (audioQueue.length === 0) {
                isPlaying = false;
                updateCallStatus('conectado', '🎤 Escuchando...');
                return;
            }
            
            isPlaying = true;
            const audioData = audioQueue.shift();
            
            try {
                console.log(`🔊 Intentando reproducir audio (${audioData.byteLength} bytes)...`);
                
                // Crear contexto de audio
                const playContext = new (window.AudioContext || window.webkitAudioContext)();
                console.log(`🎵 AudioContext: ${playContext.sampleRate}Hz`);
                
                let audioBuffer;
                
                try {
                    // Intentar decodificar como formato estándar (MP3, Opus, etc.)
                    audioBuffer = await playContext.decodeAudioData(audioData.slice(0));
                    console.log(`✅ Audio decodificado (formato estándar)`);
                } catch (decodeError) {
                    // Si falla, asumir que es PCM crudo de 16-bit
                    console.log('⚙️ Decodificación estándar falló, procesando como PCM 16-bit...');
                    audioBuffer = decodePCM16ToAudioBuffer(audioData, playContext);
                    console.log(`✅ Audio convertido desde PCM 16-bit`);
                }
                
                console.log(`   - Duración: ${audioBuffer.duration.toFixed(2)}s`);
                console.log(`   - Canales: ${audioBuffer.numberOfChannels}`);
                console.log(`   - Sample Rate: ${audioBuffer.sampleRate}Hz`);
                
                // Crear y configurar source
                const source = playContext.createBufferSource();
                source.buffer = audioBuffer;
                source.connect(playContext.destination);
                
                source.onended = () => {
                    console.log('✅ Reproducción completada');
                    playAudioQueue(); // Reproducir siguiente en cola
                };
                
                source.start(0);
                console.log('▶️ Reproduciendo respuesta del agente...');
                updateCallStatus('conectado', '🔊 Agente hablando...');
                
            } catch (error) {
                console.error('❌ Error fatal al reproducir audio:');
                console.error('   Tipo:', error.name);
                console.error('   Mensaje:', error.message);
                
                // Intentar con el siguiente
                isPlaying = false;
                playAudioQueue();
            }
        }
        
        // Decodificar PCM 16-bit a AudioBuffer
        function decodePCM16ToAudioBuffer(arrayBuffer, audioContext) {
            // ElevenLabs envía PCM 16-bit mono a 16000 Hz
            const sampleRate = 16000;
            const numberOfChannels = 1;
            
            // Convertir ArrayBuffer a Int16Array
            const pcmData = new Int16Array(arrayBuffer);
            const numberOfSamples = pcmData.length;
            
            console.log(`   - Samples: ${numberOfSamples}`);
            console.log(`   - Duración estimada: ${(numberOfSamples / sampleRate).toFixed(2)}s`);
            
            // Crear AudioBuffer
            const audioBuffer = audioContext.createBuffer(
                numberOfChannels,
                numberOfSamples,
                sampleRate
            );
            
            // Convertir PCM16 (-32768 a 32767) a Float32 (-1.0 a 1.0)
            const channelData = audioBuffer.getChannelData(0);
            for (let i = 0; i < numberOfSamples; i++) {
                channelData[i] = pcmData[i] / 32768.0;
            }
            
            return audioBuffer;
        }
        
        conversation.onerror = (error) => {
            console.error('❌ Error en WebSocket:', error);
            updateCallStatus('error', 'Error en la conexión');
            
            // Limpiar recursos
            if (audioContext) {
                audioContext.close();
            }
            stream.getTracks().forEach(track => track.stop());
        };
        
        conversation.onclose = () => {
            isCallActive = false;
            updateCallStatus('desconectado', 'Conversación finalizada');
            console.log('🔴 WebSocket cerrado');
            
            // Limpiar recursos
            if (audioContext) {
                audioContext.close();
            }
            stream.getTracks().forEach(track => track.stop());
            audioQueue = [];
            
            addTranscriptMessage('system', 'Llamada finalizada');
        };
        
    } catch (error) {
        console.error('❌ Error al iniciar conversación:', error);
        updateCallStatus('error', `Error: ${error.message}`);
        isCallActive = false;
    }
}

/**
 * Convertir Float32Array a PCM16
 */
function floatTo16BitPCM(float32Array) {
    const buffer = new ArrayBuffer(float32Array.length * 2);
    const view = new DataView(buffer);
    let offset = 0;
    
    for (let i = 0; i < float32Array.length; i++, offset += 2) {
        const s = Math.max(-1, Math.min(1, float32Array[i]));
        view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
    }
    
    return buffer;
}

/**
 * Convertir ArrayBuffer a Base64
 */
function arrayBufferToBase64(buffer) {
    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let i = 0; i < bytes.byteLength; i++) {
        binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
}

/**
 * Convertir Base64 a ArrayBuffer
 */
function base64ToArrayBuffer(base64) {
    const binaryString = atob(base64);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
    }
    return bytes.buffer;
}

/**
 * Obtener URL firmada de ElevenLabs
 */
async function getSignedUrl() {
    try {
        // La URL correcta para conversational AI es /v1/convai/conversation/get_signed_url
        const response = await fetch(`https://api.elevenlabs.io/v1/convai/conversation/get_signed_url?agent_id=${elevenLabsConfig.agent_id}`, {
            method: 'GET',
            headers: {
                'xi-api-key': elevenLabsConfig.api_key
            }
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            console.error('Error de API:', errorData);
            throw new Error(`Error ${response.status}: ${errorData.detail || 'Error al obtener URL firmada'}`);
        }
        
        const data = await response.json();
        console.log('URL firmada obtenida:', data);
        return data.signed_url;
    } catch (error) {
        console.error('Error al obtener URL firmada:', error);
        updateCallStatus('error', `Error: ${error.message}`);
        return null;
    }
}

/**
 * Finalizar llamada
 */
function endElevenLabsCall() {
    if (conversation && isCallActive) {
        console.log('🔴 Finalizando conversación...');
        conversation.close();
        conversation = null;
        isCallActive = false;
        updateCallStatus('desconectado', 'Llamada finalizada');
        console.log('✅ Conversación finalizada');
    }
}

/**
 * Manejar mensajes de la llamada
 */
function handleCallMessage(message) {
    console.log('Mensaje recibido:', message);
    
    // Agregar al transcript si es un mensaje de texto
    if (message.type === 'transcript' || message.message) {
        const content = message.message || message.text;
        const role = message.source === 'user' ? 'user' : 'agent';
        addTranscriptMessage(role, content);
    }
}

/**
 * Actualizar estado de la llamada en la UI
 */
function updateCallStatus(status, message) {
    const statusDiv = document.getElementById('callStatus');
    const statusText = document.getElementById('callStatusText');
    
    if (statusDiv && statusText) {
        statusDiv.className = 'call-status ' + status;
        statusText.textContent = message;
        
        // Actualizar botones
        const startBtn = document.getElementById('startCallBtn');
        const endBtn = document.getElementById('endCallBtn');
        
        if (startBtn && endBtn) {
            if (status === 'conectado') {
                startBtn.style.display = 'none';
                endBtn.style.display = 'inline-block';
            } else {
                startBtn.style.display = 'inline-block';
                endBtn.style.display = 'none';
            }
        }
    }
}

/**
 * Agregar mensaje al transcript
 */
function addTranscriptMessage(role, content) {
    const transcriptDiv = document.getElementById('callTranscript');
    
    if (transcriptDiv) {
        const messageDiv = document.createElement('div');
        messageDiv.className = 'transcript-message ' + role;
        
        const time = new Date().toLocaleTimeString('es-ES', { 
            hour: '2-digit', 
            minute: '2-digit' 
        });
        
        messageDiv.innerHTML = `
            <div class="message-header">
                <strong>${role === 'user' ? 'Usuario' : role === 'agent' ? 'Agente' : 'Sistema'}</strong>
                <span class="message-time">${time}</span>
            </div>
            <div class="message-content">${content}</div>
        `;
        
        transcriptDiv.appendChild(messageDiv);
        transcriptDiv.scrollTop = transcriptDiv.scrollHeight;
    }
}

/**
 * Manejar detección de rostro (llamar desde app.js)
 */
function onFaceDetected(personName) {
    // Solo iniciar llamada la primera vez que se detecta un rostro
    if (!hasDetectedFaceOnce && elevenLabsConfig && elevenLabsConfig.auto_call_enabled) {
        hasDetectedFaceOnce = true;
        console.log(`Rostro detectado por primera vez: ${personName}. Iniciando llamada...`);
        
        // Esperar 1 segundo antes de iniciar la llamada
        setTimeout(() => {
            startElevenLabsCall(personName);
        }, 1000);
    }
}

/**
 * Resetear estado de detección (para testing)
 */
function resetDetectionState() {
    hasDetectedFaceOnce = false;
    console.log('Estado de detección reseteado');
}

// Inicializar al cargar la página
document.addEventListener('DOMContentLoaded', function() {
    initElevenLabs();
});
