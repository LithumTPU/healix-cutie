"""
Email Service Blueprint - Handles email service control and operations.
"""
from flask import Blueprint, request, jsonify
import threading
import time
import logging
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.email_service import email_service
from services.config_manager import config_manager

logger = logging.getLogger(__name__)

email_bp = Blueprint('email', __name__, url_prefix='/email')

# Global state for email service background thread
email_thread = None
stop_event = threading.Event()
service_lock = threading.Lock()

def run_email_continuously():
    """Background thread that runs email_healix continuously until stop_event is set."""
    logger.info("[EMAIL_WORKER] Started continuous email loop")
    while not stop_event.is_set():
        try:
            email_service.process_email_alerts()
            logger.info("[EMAIL_WORKER] Email alerts sent successfully")
        except Exception as e:
            logger.error(f"[EMAIL_WORKER] Error: {e}", exc_info=True)
        
        # Small sleep to prevent CPU spike
        time.sleep(1)
    
    logger.info("[EMAIL_WORKER] Email service stopped")

@email_bp.route('/service/status', methods=['GET'])
def email_service_status():
    """Get current status of the email service."""
    is_running = email_thread is not None and email_thread.is_alive()
    return jsonify({
        'enabled': is_running,
        'message': 'Email alerts are ' + ('enabled' if is_running else 'disabled')
    })

@email_bp.route('/service/enable', methods=['POST'])
def email_service_enable():
    """Enable the email alert service."""
    global email_thread, stop_event
    
    with service_lock:
        # Check if already running
        if email_thread is not None and email_thread.is_alive():
            return jsonify({
                'status': 'already_enabled',
                'message': 'Email service is already running'
            }), 200
        
        # Clear stop event and start new thread
        stop_event.clear()
        email_thread = threading.Thread(target=run_email_continuously, daemon=True)
        email_thread.start()
        
        logger.info("[EMAIL_SERVER] Email service enabled")
        return jsonify({
            'status': 'success',
            'message': 'Email service enabled'
        }), 200

@email_bp.route('/service/disable', methods=['POST'])
def email_service_disable():
    """Disable the email alert service."""
    global email_thread, stop_event
    
    with service_lock:
        # Signal thread to stop
        stop_event.set()
        
        # Wait for thread to finish (max 2 seconds)
        if email_thread is not None and email_thread.is_alive():
            email_thread.join(timeout=2)
        
        email_thread = None
        logger.info("[EMAIL_SERVER] Email service disabled")
        return jsonify({
            'status': 'success',
            'message': 'Email service disabled'
        }), 200

@email_bp.route('/service/send-now', methods=['POST'])
def email_service_send_now():
    """Manually trigger email alert generation immediately."""
    try:
        email_service.process_email_alerts()
        logger.info("[EMAIL_SERVER] Manual email alert triggered")
        return jsonify({
            'status': 'success',
            'message': 'Email alerts sent'
        }), 200
    except Exception as e:
        logger.error(f"[EMAIL_SERVER] Error sending emails: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': 'Failed to send email alerts'
        }), 500

@email_bp.route('/service/send-test', methods=['POST'])
def email_service_send_test():
    """Send a one-off test email to configured recipient(s)."""
    try:
        config = config_manager.read()
        
        if not config:
            return jsonify({
                'status': 'error',
                'message': 'Missing configuration'
            }), 500
        
        ok = email_service.send_test_email(config)
        if ok:
            logger.info("[EMAIL_SERVER] Test email sent")
            return jsonify({
                'status': 'success',
                'message': 'Test email sent'
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to send test email'
            }), 500
    except Exception as e:
        logger.error(f"[EMAIL_SERVER] Error in send-test: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': 'Failed to send test email'
        }), 500

@email_bp.route('/health', methods=['GET'])
def health():
    """Health check endpoint for email service."""
    is_running = email_thread is not None and email_thread.is_alive()
    return jsonify({
        'status': 'ok',
        'message': 'Email server running',
        'email_service_enabled': is_running
    })

