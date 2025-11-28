"""
Configuration Blueprint - Handles configuration management routes.
"""
from flask import Blueprint, request, jsonify
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.config_manager import config_manager

logger = logging.getLogger(__name__)

config_bp = Blueprint('config', __name__, url_prefix='/config')

@config_bp.route('/read', methods=['GET'])
def config_read():
    """Read configuration from config.json."""
    try:
        config_data = config_manager.read()
        logger.info("Config read request successful")
        return jsonify({'config': config_data})
    except ValueError as e:
        logger.error(f"Invalid config file: {e}")
        return jsonify({'error': str(e)}), 500
    except Exception as e:
        logger.error(f"Failed to read config: {e}", exc_info=True)
        return jsonify({'error': 'Failed to read configuration'}), 500

@config_bp.route('/write', methods=['POST'])
def config_write():
    """Write configuration to config.json."""
    try:
        data = request.get_json(force=True)
        config = data.get('config')
        
        if not config:
            return jsonify({'error': 'no config provided'}), 400
        
        config_manager.write(config)
        logger.info("Config write request successful")
        return jsonify({'status': 'ok'})
    except ValueError as e:
        logger.error(f"Invalid config data: {e}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Failed to write config: {e}", exc_info=True)
        return jsonify({'error': 'Failed to write configuration'}), 500

@config_bp.route('/clear', methods=['POST'])
def config_clear():
    """Clear/delete config.json file."""
    try:
        config_manager.clear()
        logger.info("Config clear request successful")
        return jsonify({'status': 'ok'})
    except Exception as e:
        logger.error(f"Failed to clear config: {e}", exc_info=True)
        return jsonify({'error': 'Failed to clear configuration'}), 500

@config_bp.route('/health', methods=['GET'])
def health():
    """Health check endpoint for config service."""
    return jsonify({
        'status': 'ok',
        'message': 'Config service running'
    })

