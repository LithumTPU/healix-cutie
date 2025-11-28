"""
Healix Backend - Main Flask application.
Consolidates chatbot, configuration, and email services into a unified backend.
"""
import os
import logging
# FIX: Added 'request' to the import list to resolve NameError in legacy_chat route.
from flask import Flask, jsonify, CORS, request
import sys
import os

# Ensure we can import from blueprints and services
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blueprints.chatbot_bp import chatbot_bp
from blueprints.config_bp import config_bp
from blueprints.email_bp import email_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    
    # Enable CORS for all routes
    CORS(app)
    
    # Register blueprints
    app.register_blueprint(chatbot_bp)
    app.register_blueprint(config_bp)
    app.register_blueprint(email_bp)
    
    # Backward compatibility routes for frontend
    # Frontend expects /api/chat, /api/config/*, /api/email-service/*
    @app.route('/api/chat', methods=['POST', 'OPTIONS'])
    def legacy_chat():
        """Legacy chatbot endpoint for frontend compatibility."""
        if request.method == 'OPTIONS':
            return '', 200
        from services.groq_service import groq_service
        try:
            # Force=True allows application/json content type even without explicit header
            data = request.get_json(force=True) 
            message = data.get('message')
            if not message:
                return jsonify({'error': 'no message provided'}), 400
            reply = groq_service.chat(message)
            return jsonify({'reply': reply})
        except Exception as e:
            logger.error(f"Legacy chat API error: {str(e)}", exc_info=True)
            return jsonify({'error': 'An error occurred processing your message'}), 500
    
    # Backward compatibility routes - import functions directly
    from blueprints.config_bp import config_read, config_write, config_clear
    from blueprints.email_bp import email_service_status, email_service_enable, email_service_disable, email_service_send_now, email_service_send_test
    
    @app.route('/api/config/read', methods=['GET'])
    def legacy_config_read():
        """Legacy config read endpoint."""
        return config_read()
    
    @app.route('/api/config/write', methods=['POST'])
    def legacy_config_write():
        """Legacy config write endpoint."""
        return config_write()
    
    @app.route('/api/config/clear', methods=['POST'])
    def legacy_config_clear():
        """Legacy config clear endpoint."""
        return config_clear()
    
    @app.route('/api/email-service/status', methods=['GET'])
    def legacy_email_status():
        """Legacy email service status endpoint."""
        return email_service_status()
    
    @app.route('/api/email-service/enable', methods=['POST'])
    def legacy_email_enable():
        """Legacy email service enable endpoint."""
        return email_service_enable()
    
    @app.route('/api/email-service/disable', methods=['POST'])
    def legacy_email_disable():
        """Legacy email service disable endpoint."""
        return email_service_disable()
    
    @app.route('/api/email-service/send-now', methods=['POST'])
    def legacy_email_send_now():
        """Legacy email service send-now endpoint."""
        from blueprints.email_bp import email_service_send_now
        return email_service_send_now()
    
    @app.route('/api/email-service/send-test', methods=['POST'])
    def legacy_email_send_test():
        """Legacy email service send-test endpoint."""
        return email_service_send_test()
    
    # Aggregated health check endpoint
    @app.route('/health', methods=['GET'])
    def health():
        """Aggregated health check for all services."""
        from services.groq_service import groq_service
        from blueprints.email_bp import email_thread
        
        is_email_running = email_thread is not None and email_thread.is_alive()
        
        return jsonify({
            'status': 'ok',
            'message': 'Healix backend is running',
            'services': {
                'chatbot': {
                    'status': 'ok',
                    'groq_available': groq_service.is_available()
                },
                'config': {
                    'status': 'ok'
                },
                'email': {
                    'status': 'ok',
                    'enabled': is_email_running
                }
            }
        })
    
    # Root endpoint
    @app.route('/', methods=['GET'])
    def root():
        """Root endpoint."""
        return jsonify({
            'message': 'Healix Backend API',
            'version': '1.0.0',
            'endpoints': {
                'health': '/health',
                'chatbot': '/chatbot/api/chat',
                'config': '/config/read, /config/write, /config/clear',
                'email': '/email/service/status, /email/service/enable, /email/service/disable'
            }
        })
    
    logger.info("Flask application created successfully")
    return app

# Create the app instance
app = create_app()

if __name__ == '__main__':
    port = int(os.getenv('PORT', 8080))
    logger.info(f"Starting Healix Backend on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)