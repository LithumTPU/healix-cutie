"""
Configuration Manager - Handles reading, writing, and clearing config.json file.
"""
import os
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class ConfigManager:
    """Manages application configuration stored in config.json."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize ConfigManager.
        
        Args:
            config_path: Path to config.json file. Defaults to 'config.json' in backend root.
        """
        if config_path is None:
            # Get backend root directory (parent of services directory)
            backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(backend_root, 'config.json')
        
        self.config_path = config_path
        logger.info(f"ConfigManager initialized with path: {self.config_path}")
    
    def read(self) -> Optional[Dict[str, Any]]:
        """
        Read configuration from config.json.
        
        Returns:
            Configuration dictionary or None if file doesn't exist
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                logger.info(f"Config read successfully from {self.config_path}")
                return data
            else:
                logger.info(f"Config file not found at {self.config_path}")
                return None
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file: {e}")
            raise ValueError(f"Invalid JSON in config file: {e}")
        except Exception as e:
            logger.error(f"Failed to read config: {e}")
            raise
    
    def write(self, config: Dict[str, Any]) -> None:
        """
        Write configuration to config.json.
        
        Args:
            config: Configuration dictionary to write
        """
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Config written successfully to {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to write config: {e}")
            raise
    
    def clear(self) -> None:
        """
        Delete the config.json file.
        """
        try:
            if os.path.exists(self.config_path):
                os.remove(self.config_path)
                logger.info(f"Config file deleted: {self.config_path}")
            else:
                logger.info(f"Config file does not exist: {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to clear config: {e}")
            raise

# Global instance
config_manager = ConfigManager()

