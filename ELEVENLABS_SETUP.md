# Configuración de ElevenLabs para Llamadas Automáticas

Este documento explica cómo configurar ElevenLabs para que se inicie automáticamente una llamada de voz cuando se detecte un rostro por primera vez.

## 📋 Requisitos Previos

1. Cuenta en ElevenLabs (https://elevenlabs.io)
2. API Key de ElevenLabs
3. Agent ID de un agente conversacional de voz

## 🔑 Obtener Credenciales

### 1. API Key
1. Inicia sesión en https://elevenlabs.io
2. Ve a tu perfil/configuración
3. Copia tu API Key

### 2. Agent ID
1. Ve a la sección de "Conversational AI" o "Agents"
2. Crea un nuevo agente de VOZ (no de texto)
3. Configura el agente con:
   - Idioma: Español
   - Personalidad según tus necesidades
   - Prompt del sistema
4. Copia el Agent ID del agente creado

## ⚙️ Configuración en el Proyecto

### Opción 1: Variables de Entorno (Recomendado para Producción)

Crea un archivo `.env` en la raíz del proyecto:

```bash
ELEVENLABS_API_KEY=tu_api_key_aqui
ELEVENLABS_AGENT_ID=tu_agent_id_aqui
```

### Opción 2: Directamente en config.py (Para Desarrollo)

Abre el archivo `config.py` y busca la sección de ElevenLabs:

```python
# ============================================
# CONFIGURACIÓN DE ELEVENLABS
# ============================================
# COLOCA TUS CREDENCIALES AQUÍ:
ELEVENLABS_API_KEY = os.environ.get('ELEVENLABS_API_KEY') or 'tu_api_key_aqui'
ELEVENLABS_AGENT_ID = os.environ.get('ELEVENLABS_AGENT_ID') or 'tu_agent_id_aqui'
```

**Reemplaza:**
- `'tu_api_key_aqui'` con tu API Key real
- `'tu_agent_id_aqui'` con tu Agent ID real

**Ejemplo:**
```python
ELEVENLABS_API_KEY = os.environ.get('ELEVENLABS_API_KEY') or 'sk_1234567890abcdef'
ELEVENLABS_AGENT_ID = os.environ.get('ELEVENLABS_AGENT_ID') or 'agent_abc123xyz'
```

## 🚀 Cómo Funciona

### Flujo Automático

1. **Iniciar Cámara**: Click en "Iniciar Cámara"
2. **Capturar y Reconocer**: Click en "Capturar y Reconocer"
3. **Detección de Rostro**: Si se reconoce un rostro por primera vez
4. **Llamada Automática**: Se inicia automáticamente una llamada con ElevenLabs
5. **Conversación**: Puedes hablar con el agente de voz

### Panel de Control de Llamada

El panel muestra:
- **Estado de la llamada**: Listo, Conectando, Conectado, etc.
- **Botones de control**:
  - `Iniciar Llamada Manual`: Para iniciar llamada sin detección
  - `Finalizar Llamada`: Para terminar la llamada activa
  - `Resetear Detección`: Para permitir nueva detección automática
- **Transcripción**: Muestra los mensajes de la conversación en tiempo real

### Estados de la Llamada

- 🔵 **Listo**: Sistema configurado y listo
- 🟡 **Conectando**: Estableciendo conexión con ElevenLabs
- 🟢 **Conectado**: Llamada activa, puedes hablar
- 🔴 **Desconectado**: Sin llamada activa
- ⚠️ **Error**: Problema con la conexión
- 🟠 **No Configurado**: Faltan credenciales

## 🎛️ Configuración Avanzada

### Desactivar Llamadas Automáticas

En `config.py`, cambia:

```python
AUTO_CALL_ON_DETECTION = False  # Desactiva llamadas automáticas
```

### Personalizar el Agente

En tu dashboard de ElevenLabs, puedes configurar:
- **Prompt del sistema**: Define cómo debe comportarse el agente
- **Primera mensaje**: Qué dice el agente al iniciar
- **Voz**: Selecciona la voz que prefieras
- **Idioma**: Español u otros idiomas

**Ejemplo de Prompt:**
```
Eres un asistente virtual amigable en un sistema de reconocimiento facial.
Cuando detectes a alguien, salúdalo por su nombre y pregunta cómo puedes ayudarle.
Mantén las respuestas breves y naturales.
```

## 🔧 Solución de Problemas

### "ElevenLabs no configurado"
- Verifica que las credenciales estén correctamente colocadas en `config.py`
- Asegúrate de que no tengan espacios extra o comillas incorrectas

### "Error al iniciar llamada"
- Verifica tu conexión a internet
- Confirma que tu API Key sea válida
- Asegúrate de que el Agent ID corresponda a un agente de VOZ

### "No se detecta el micrófono"
- Permite el acceso al micrófono cuando el navegador lo solicite
- Verifica que tu micrófono esté funcionando correctamente
- Prueba en un navegador diferente (Chrome/Edge recomendados)

### La llamada se desconecta inmediatamente
- Verifica que tengas créditos suficientes en tu cuenta de ElevenLabs
- Confirma que el Agent ID sea correcto
- Revisa la consola del navegador (F12) para ver errores

## 📝 Notas Importantes

1. **Permisos del Navegador**: Debes permitir acceso al micrófono
2. **Navegadores Compatibles**: Chrome, Edge, Firefox (últimas versiones)
3. **Conexión**: Requiere conexión estable a internet
4. **Créditos**: Las llamadas consumen créditos de tu cuenta ElevenLabs
5. **Primera Detección**: La llamada solo se inicia la primera vez que se detecta un rostro (usa "Resetear Detección" para probar nuevamente)

## 🎯 Ejemplo de Uso Completo

```bash
# 1. Configurar credenciales en config.py
ELEVENLABS_API_KEY = 'sk_abc123...'
ELEVENLABS_AGENT_ID = 'agent_xyz789...'

# 2. Iniciar servidor
python run.py

# 3. Abrir navegador
http://localhost:5000

# 4. Usar el sistema
- Click "Iniciar Cámara"
- Click "Capturar y Reconocer"
- Cuando se detecte un rostro → Llamada automática
- Habla con el agente de voz
- Click "Finalizar Llamada" cuando termines
```

## 📚 Recursos Adicionales

- [Documentación ElevenLabs](https://elevenlabs.io/docs)
- [API Reference](https://elevenlabs.io/docs/api-reference)
- [Conversational AI Guide](https://elevenlabs.io/docs/conversational-ai)

## 🆘 Soporte

Si tienes problemas:
1. Revisa la consola del navegador (F12 → Console)
2. Verifica los logs del servidor Python
3. Confirma que las credenciales sean correctas
4. Asegúrate de tener créditos en ElevenLabs
