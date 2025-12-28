"""
Rutas para integración con ElevenLabs
"""
from flask import Blueprint, jsonify
from config import Config

bp = Blueprint('elevenlabs', __name__, url_prefix='/api/elevenlabs')


@bp.route('/config', methods=['GET'])
def get_config():
    """
    Obtener configuración de ElevenLabs para el frontend
    """
    return jsonify({
        'success': True,
        'config': {
            'api_key': Config.ELEVENLABS_API_KEY,
            'agent_id': Config.ELEVENLABS_AGENT_ID,
            'auto_call_enabled': Config.AUTO_CALL_ON_DETECTION,
            'configured': Config.ELEVENLABS_API_KEY != 'tu_api_key_aqui' and 
                         Config.ELEVENLABS_AGENT_ID != 'tu_agent_id_aqui'
        }
    })
