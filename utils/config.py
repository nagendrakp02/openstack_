"""
Configuration Management for Multi-Agent Framework

This module provides configuration management for the MCP-Enabled
Multi-Agent Framework, including OpenStack credentials and agent settings.
"""

import os
import json
import yaml
from typing import Dict, Any, Optional, Union
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages configuration for the multi-agent framework."""
    
    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file
        self._config: Dict[str, Any] = {}
        self._load_config()
    
    def _load_config(self):
        """Load configuration from file and environment variables."""
        # Load from file if specified
        if self.config_file and Path(self.config_file).exists():
            try:
                with open(self.config_file, 'r') as f:
                    if self.config_file.endswith('.yaml') or self.config_file.endswith('.yml'):
                        self._config = yaml.safe_load(f) or {}
                    else:
                        self._config = json.load(f)
                logger.info(f"Loaded configuration from {self.config_file}")
            except Exception as e:
                logger.warning(f"Failed to load config from {self.config_file}: {e}")
                self._config = {}
        else:
            self._config = {}
        
        # Override with environment variables
        self._load_from_env()
    
    def _load_from_env(self):
        """Load configuration from environment variables."""
        env_mapping = {
            'OS_AUTH_URL': ('openstack', 'auth_url'),
            'OS_USERNAME': ('openstack', 'username'),
            'OS_PASSWORD': ('openstack', 'password'),
            'OS_PROJECT_NAME': ('openstack', 'project_name'),
            'OS_PROJECT_DOMAIN_NAME': ('openstack', 'project_domain_name'),
            'OS_USER_DOMAIN_NAME': ('openstack', 'user_domain_name'),
            'OS_REGION_NAME': ('openstack', 'region_name'),
            'MCP_HOST': ('mcp', 'host'),
            'MCP_PORT': ('mcp', 'port'),
            'LOG_LEVEL': ('logging', 'level'),
            'LOG_FILE': ('logging', 'file'),
        }
        
        for env_var, config_path in env_mapping.items():
            value = os.getenv(env_var)
            if value:
                self._set_nested_value(self._config, config_path, value)
    
    def _set_nested_value(self, config: Dict[str, Any], path: tuple, value: Any):
        """Set a nested configuration value."""
        current = config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[path[-1]] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.
        
        Args:
            key: Configuration key (dot notation supported)
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split('.')
        current = self._config
        
        try:
            for k in keys:
                current = current[k]
            return current
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any):
        """
        Set a configuration value.
        
        Args:
            key: Configuration key (dot notation supported)
            value: Value to set
        """
        keys = key.split('.')
        current = self._config
        
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        current[keys[-1]] = value
    
    def get_openstack_config(self) -> Dict[str, Any]:
        """Get OpenStack configuration."""
        return self.get('openstack', {})
    
    def get_mcp_config(self) -> Dict[str, Any]:
        """Get MCP configuration."""
        return self.get('mcp', {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self.get('logging', {})
    
    def get_agent_config(self, agent_name: str) -> Dict[str, Any]:
        """Get agent-specific configuration."""
        return self.get(f'agents.{agent_name}', {})
    
    def save_config(self, config_file: Optional[str] = None):
        """
        Save configuration to file.
        
        Args:
            config_file: File to save to (uses instance config_file if not provided)
        """
        save_file = config_file or self.config_file
        if not save_file:
            raise ValueError("No configuration file specified")
        
        try:
            with open(save_file, 'w') as f:
                if save_file.endswith('.yaml') or save_file.endswith('.yml'):
                    yaml.dump(self._config, f, default_flow_style=False)
                else:
                    json.dump(self._config, f, indent=2)
            logger.info(f"Configuration saved to {save_file}")
        except Exception as e:
            logger.error(f"Failed to save configuration to {save_file}: {e}")
            raise
    
    def update_from_dict(self, config_dict: Dict[str, Any]):
        """Update configuration from dictionary."""
        self._merge_dict(self._config, config_dict)
    
    def _merge_dict(self, target: Dict[str, Any], source: Dict[str, Any]):
        """Recursively merge source dict into target dict."""
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self._merge_dict(target[key], value)
            else:
                target[key] = value
    
    def validate_config(self) -> bool:
        """Validate configuration."""
        required_keys = ['openstack.auth_url', 'openstack.username', 'openstack.password']
        
        for key in required_keys:
            if not self.get(key):
                logger.error(f"Missing required configuration: {key}")
                return False
        
        return True
    
    def get_config_summary(self) -> Dict[str, Any]:
        """Get configuration summary for logging."""
        return {
            'openstack': {
                'auth_url': self.get('openstack.auth_url', 'Not set'),
                'username': self.get('openstack.username', 'Not set'),
                'project_name': self.get('openstack.project_name', 'Not set'),
                'region_name': self.get('openstack.region_name', 'Not set'),
            },
            'mcp': {
                'host': self.get('mcp.host', 'localhost'),
                'port': self.get('mcp.port', 8765),
            },
            'logging': {
                'level': self.get('logging.level', 'INFO'),
                'file': self.get('logging.file', 'Not set'),
            }
        }


class OpenStackConfig:
    """OpenStack-specific configuration."""
    
    def __init__(self, config_manager: ConfigManager):
        """
        Initialize OpenStack configuration.
        
        Args:
            config_manager: Configuration manager instance
        """
        self.config_manager = config_manager
    
    def get_credentials(self) -> Dict[str, str]:
        """Get OpenStack credentials."""
        return {
            'auth_url': self.config_manager.get('openstack.auth_url'),
            'username': self.config_manager.get('openstack.username'),
            'password': self.config_manager.get('openstack.password'),
            'project_name': self.config_manager.get('openstack.project_name'),
            'project_domain_name': self.config_manager.get('openstack.project_domain_name', 'default'),
            'user_domain_name': self.config_manager.get('openstack.user_domain_name', 'default'),
            'region_name': self.config_manager.get('openstack.region_name'),
        }
    
    def get_timeout(self) -> int:
        """Get command timeout."""
        return self.config_manager.get('openstack.timeout', 300)
    
    def get_default_flavor(self) -> str:
        """Get default flavor."""
        return self.config_manager.get('openstack.default_flavor', 'm1.small')
    
    def get_default_network(self) -> str:
        """Get default network."""
        return self.config_manager.get('openstack.default_network', 'private')
    
    def get_security_groups(self) -> list:
        """Get default security groups."""
        return self.config_manager.get('openstack.security_groups', ['default'])


class AgentConfig:
    """Agent-specific configuration."""
    
    def __init__(self, config_manager: ConfigManager, agent_name: str):
        """
        Initialize agent configuration.
        
        Args:
            config_manager: Configuration manager instance
            agent_name: Name of the agent
        """
        self.config_manager = config_manager
        self.agent_name = agent_name
    
    def get_prompt_template(self) -> str:
        """Get agent prompt template."""
        return self.config_manager.get(f'agents.{self.agent_name}.prompt_template', '')
    
    def get_model_config(self) -> Dict[str, Any]:
        """Get model configuration."""
        return self.config_manager.get(f'agents.{self.agent_name}.model', {})
    
    def get_capabilities(self) -> list:
        """Get agent capabilities."""
        return self.config_manager.get(f'agents.{self.agent_name}.capabilities', [])
    
    def get_timeout(self) -> int:
        """Get agent timeout."""
        return self.config_manager.get(f'agents.{self.agent_name}.timeout', 60)
    
    def get_retry_attempts(self) -> int:
        """Get retry attempts."""
        return self.config_manager.get(f'agents.{self.agent_name}.retry_attempts', 3)


# Default configuration template
DEFAULT_CONFIG = {
    "openstack": {
        "auth_url": "https://your-openstack-auth-url:5000/v3",
        "username": "your-username",
        "password": "your-password",
        "project_name": "your-project-name",
        "project_domain_name": "default",
        "user_domain_name": "default",
        "region_name": "RegionOne",
        "timeout": 300,
        "default_flavor": "m1.small",
        "default_network": "private",
        "security_groups": ["default"]
    },
    "mcp": {
        "host": "localhost",
        "port": 8765,
        "context_file": "context.json"
    },
    "logging": {
        "level": "INFO",
        "file": "multi_agent_framework.log"
    },
    "agents": {
        "orchestrator": {
            "prompt_template": "You are an orchestrator agent...",
            "model": {
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "your-api-key"
            },
            "capabilities": ["orchestration", "coordination"],
            "timeout": 60,
            "retry_attempts": 3
        },
        "glance": {
            "prompt_template": "You are a Glance agent...",
            "model": {
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "your-api-key"
            },
            "capabilities": ["image_management"],
            "timeout": 60,
            "retry_attempts": 3
        },
        "neutron": {
            "prompt_template": "You are a Neutron agent...",
            "model": {
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "your-api-key"
            },
            "capabilities": ["network_management"],
            "timeout": 60,
            "retry_attempts": 3
        },
        "nova": {
            "prompt_template": "You are a Nova agent...",
            "model": {
                "provider": "openai",
                "model": "gpt-4",
                "api_key": "your-api-key"
            },
            "capabilities": ["compute_management"],
            "timeout": 60,
            "retry_attempts": 3
        }
    }
}


def create_default_config(config_file: str = "config.yaml"):
    """
    Create a default configuration file.
    
    Args:
        config_file: Path to configuration file
    """
    try:
        with open(config_file, 'w') as f:
            yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False)
        logger.info(f"Default configuration created at {config_file}")
        logger.info("Please update the configuration with your OpenStack credentials and settings.")
    except Exception as e:
        logger.error(f"Failed to create default configuration: {e}")
        raise