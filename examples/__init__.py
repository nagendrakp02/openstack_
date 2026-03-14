"""
Examples package for MCP-Enabled Multi-Agent Framework

This package contains example usage patterns and demonstration scripts
for the multi-agent framework.
"""

__version__ = "1.0.0"
__author__ = "Multi-Agent Framework Team"

# Import main example functions for easy access
from .basic_usage import (
    basic_framework_usage,
    agent_direct_usage,
    simple_workflow_example,
    error_handling_example,
    caching_example
)

from .demo import FrameworkDemo

__all__ = [
    'basic_framework_usage',
    'agent_direct_usage', 
    'simple_workflow_example',
    'error_handling_example',
    'caching_example',
    'FrameworkDemo'
]