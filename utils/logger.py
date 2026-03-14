"""
Logging Configuration for Multi-Agent Framework

This module provides centralized logging configuration for the entire
MCP-Enabled Multi-Agent Framework.
"""

import logging
import sys
from typing import Optional, Dict
# import colorlog


def setup_logging(level: str = "INFO", log_file: Optional[str] = None) -> logging.Logger:
    """
    Set up logging configuration for the application.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file to write logs to
    
    Returns:
        Configured logger instance
    """
    # Convert string level to logging constant
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(numeric_level)
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)-8s [%(name)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_file:
        file_formatter = logging.Formatter(
            '[%(asctime)s] %(levelname)-8s [%(name)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the specified name.
    
    Args:
        name: Name of the logger
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


class AgentLogger:
    """Enhanced logger for agent-specific logging."""
    
    def __init__(self, agent_name: str, logger: Optional[logging.Logger] = None):
        """
        Initialize agent logger.
        
        Args:
            agent_name: Name of the agent
            logger: Optional parent logger
        """
        self.agent_name = agent_name
        self.logger = logger or get_logger(f"agent.{agent_name}")
    
    def debug(self, message: str, **kwargs):
        """Log debug message with agent context."""
        self.logger.debug(f"[{self.agent_name}] {message}", **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message with agent context."""
        self.logger.info(f"[{self.agent_name}] {message}", **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message with agent context."""
        self.logger.warning(f"[{self.agent_name}] {message}", **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message with agent context."""
        self.logger.error(f"[{self.agent_name}] {message}", **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message with agent context."""
        self.logger.critical(f"[{self.agent_name}] {message}", **kwargs)
    
    def action(self, action: str, details: Optional[Dict] = None):
        """Log agent action."""
        details_str = f" - {details}" if details else ""
        self.info(f"Action: {action}{details_str}")
    
    def state_change(self, old_state: str, new_state: str, details: Optional[Dict] = None):
        """Log agent state change."""
        details_str = f" - {details}" if details else ""
        self.info(f"State change: {old_state} -> {new_state}{details_str}")
    
    def communication(self, target_agent: str, message: str):
        """Log agent communication."""
        self.debug(f"Communication to {target_agent}: {message}")
    
    def resource_operation(self, operation: str, resource_type: str, resource_id: str, success: bool):
        """Log resource operation."""
        status = "SUCCESS" if success else "FAILED"
        self.info(f"Resource {operation} {resource_type}:{resource_id} - {status}")
    
    def context_update(self, key: str, value: str):
        """Log context update."""
        self.debug(f"Context update: {key} = {value}")