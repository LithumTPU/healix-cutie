"""
Groq AI Service - Handles all Groq API interactions for chatbot functionality.
"""
import os
import logging
import traceback
from typing import Optional
from groq import Groq

logger = logging.getLogger(__name__)

class GroqService:
    """Service for interacting with Groq AI API."""
    
    def __init__(self):
        """Initialize Groq service with API key from environment."""
        self.api_key = os.getenv('GROQ_API_KEY')
        if not self.api_key:
            logger.warning("GROQ_API_KEY not set in environment variables")
            self.client = None
        else:
            try:
                self.client = Groq(api_key=self.api_key)
                logger.info("Groq service initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Groq client: {e}")
                self.client = None
    
    def is_available(self) -> bool:
        """Check if Groq service is available."""
        return self.client is not None
    
    def chat(self, message: str) -> str:
        """
        Process a chat message using Groq AI.
        
        Args:
            message: User's message to process
            
        Returns:
            AI-generated response or error message
        """
        if not self.is_available():
            logger.error("Groq service not available - API key missing")
            return "I'm experiencing technical difficulties. Please check the server configuration."
        
        if not message or not message.strip():
            return "Please provide a message."
        
        try:
            logger.info(f"Processing chat message: {message[:100]}...")
            
            completion = self.client.chat.completions.create(
                model='llama-3.1-8b-instant',
                messages=[
                    {
                        "role": "system",
                        "content": "You MUST answer in only 1–3 sentences. Never exceed 3 sentences. Never produce long explanations."
                    },
                    {
                        "role": "user",
                        "content": message
                    }
                ],
                temperature=1,
                max_completion_tokens=80,
                top_p=0.2,
                stream=True,
                stop=None
            )
            
            response_text = ""
            for chunk in completion:
                if chunk.choices and chunk.choices[0].delta.content:
                    response_text += chunk.choices[0].delta.content
            
            if not response_text.strip():
                response_text = "I received your message but couldn't generate a response. Please try again."
            
            logger.info(f"Chat response generated: {response_text[:100]}...")
            return response_text
            
        except Exception as e:
            error_msg = str(e)
            tb = traceback.format_exc()
            logger.error(f"Groq API error: {error_msg}")
            logger.debug(f"Traceback: {tb}")
            return "I'm experiencing some technical difficulties. Please try again in a moment."

# Global service instance
groq_service = GroqService()

