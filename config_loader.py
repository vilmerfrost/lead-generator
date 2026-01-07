import yaml
import os
from pathlib import Path

class Config:
    """Configuration loader and accessor for the lead generation system."""
    
    def __init__(self, config_path='config.yaml'):
        self.config_path = Path(config_path)
        self.config = self._load_config()
    
    def _load_config(self):
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # Override with environment variables if they exist
        if 'OPENAI_API_KEY' in os.environ:
            config['api_keys']['openai'] = os.environ['OPENAI_API_KEY']
        if 'HUNTER_API_KEY' in os.environ:
            config['api_keys']['hunter_io'] = os.environ['HUNTER_API_KEY']
        
        return config
    
    def get(self, *keys, default=None):
        """
        Get a configuration value using dot notation.
        Example: config.get('email', 'sender')
        """
        value = self.config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value
    
    @property
    def email_config(self):
        """Get email configuration."""
        return self.config.get('email', {})
    
    @property
    def scraping_config(self):
        """Get scraping configuration."""
        return self.config.get('scraping', {})
    
    @property
    def sources_config(self):
        """Get sources configuration."""
        return self.config.get('sources', {})
    
    @property
    def ai_config(self):
        """Get AI configuration."""
        return self.config.get('ai', {})
    
    @property
    def filters_config(self):
        """Get filters configuration."""
        return self.config.get('filters', {})
    
    @property
    def api_keys(self):
        """Get API keys."""
        return self.config.get('api_keys', {})
    
    @property
    def output_config(self):
        """Get output configuration."""
        return self.config.get('output', {})

# Global config instance
_config = None

def get_config(config_path='config.yaml'):
    """Get or create the global configuration instance."""
    global _config
    if _config is None:
        _config = Config(config_path)
    return _config

