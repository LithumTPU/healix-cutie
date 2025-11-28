"""
Chatbot Blueprint - Handles chatbot API routes.
"""
from flask import Blueprint, request, jsonify
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.groq_service import groq_service

logger = logging.getLogger(__name__)

chatbot_bp = Blueprint('chatbot', __name__, url_prefix='/chatbot')

@chatbot_bp.route('/api/chat', methods=['POST', 'OPTIONS'])
def api_chat():
    """Handle chatbot chat requests."""
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        data = request.get_json(force=True)
        message = data.get('message')
        
        if not message:
            return jsonify({'error': 'no message provided'}), 400
        
        logger.info(f"Received chat message: {message[:100]}...")
        
        reply = groq_service.chat(message)
        
        logger.info(f"Sending reply: {reply[:100]}...")
        return jsonify({'reply': reply})
    
    except Exception as e:
        logger.error(f"Chat API error: {str(e)}", exc_info=True)
        return jsonify({'error': 'An error occurred processing your message'}), 500

@chatbot_bp.route('/health', methods=['GET'])
def health():
    """Health check endpoint for chatbot service."""
    is_available = groq_service.is_available()
    return jsonify({
        'status': 'ok',
        'message': 'Chatbot service is running',
        'groq_available': is_available
    })
