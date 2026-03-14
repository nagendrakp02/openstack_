"""
MCP Context Manager for Multi-Agent Framework

This module provides shared context management for the multi-agent system,
enabling agents to communicate and share state through the Model Context Protocol.
"""

import json
import logging
import asyncio
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from pathlib import Path
import yaml

logger = logging.getLogger(__name__)


class ContextManager:
    """Manages shared context between agents using MCP protocol."""
    
    def __init__(self, context_file: Optional[str] = None):
        """
        Initialize the context manager.
        
        Args:
            context_file: Optional path to persist context to file
        """
        self.context_file = context_file
        self._context: Dict[str, Any] = {
            "session_id": None,
            "timestamp": None,
            "agents": {},
            "shared_state": {},
            "conversation_history": [],
            "resources": {},
            "errors": []
        }
        self._lock = asyncio.Lock()
        
        if context_file and Path(context_file).exists():
            self.load_context()
    
    async def set_session_id(self, session_id: str):
        """Set the session identifier."""
        async with self._lock:
            self._context["session_id"] = session_id
            self._context["timestamp"] = datetime.now().isoformat()
            await self._persist_context()
    
    async def update_agent_state(self, agent_name: str, state: Dict[str, Any]):
        """Update the state of a specific agent."""
        async with self._lock:
            if "agents" not in self._context:
                self._context["agents"] = {}
            
            self._context["agents"][agent_name] = {
                "state": state,
                "last_updated": datetime.now().isoformat(),
                "agent_name": agent_name
            }
            await self._persist_context()
    
    async def get_agent_state(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """Get the state of a specific agent."""
        async with self._lock:
            return self._context.get("agents", {}).get(agent_name, {}).get("state")
    
    async def update_shared_state(self, key: str, value: Any):
        """Update shared state that all agents can access."""
        async with self._lock:
            if "shared_state" not in self._context:
                self._context["shared_state"] = {}
            
            self._context["shared_state"][key] = {
                "value": value,
                "updated_at": datetime.now().isoformat()
            }
            await self._persist_context()
    
    async def get_shared_state(self, key: str) -> Optional[Any]:
        """Get a value from shared state."""
        async with self._lock:
            shared_state = self._context.get("shared_state", {})
            if key in shared_state:
                return shared_state[key]["value"]
            return None
    
    async def add_conversation_message(self, agent_name: str, message: str, message_type: str = "text"):
        """Add a message to the conversation history."""
        async with self._lock:
            if "conversation_history" not in self._context:
                self._context["conversation_history"] = []
            
            message_entry = {
                "agent": agent_name,
                "message": message,
                "type": message_type,
                "timestamp": datetime.now().isoformat()
            }
            
            self._context["conversation_history"].append(message_entry)
            
            # Keep only last 100 messages to prevent memory issues
            if len(self._context["conversation_history"]) > 100:
                self._context["conversation_history"] = self._context["conversation_history"][-100:]
            
            await self._persist_context()
    
    async def get_conversation_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get conversation history."""
        async with self._lock:
            history = self._context.get("conversation_history", [])
            if limit:
                return history[-limit:]
            return history
    
    async def update_resources(self, resource_type: str, resource_data: Dict[str, Any]):
        """Update resource tracking information."""
        async with self._lock:
            if "resources" not in self._context:
                self._context["resources"] = {}
            
            if resource_type not in self._context["resources"]:
                self._context["resources"][resource_type] = {}
            
            self._context["resources"][resource_type].update(resource_data)
            await self._persist_context()
    
    async def get_resources(self, resource_type: Optional[str] = None) -> Union[Dict[str, Any], List[str]]:
        """Get resource information."""
        async with self._lock:
            resources = self._context.get("resources", {})
            if resource_type:
                return resources.get(resource_type, {})
            return list(resources.keys())
    
    async def add_error(self, agent_name: str, error_message: str, error_details: Optional[Dict[str, Any]] = None):
        """Add an error to the error log."""
        async with self._lock:
            if "errors" not in self._context:
                self._context["errors"] = []
            
            error_entry = {
                "agent": agent_name,
                "error": error_message,
                "details": error_details or {},
                "timestamp": datetime.now().isoformat()
            }
            
            self._context["errors"].append(error_entry)
            
            # Keep only last 50 errors
            if len(self._context["errors"]) > 50:
                self._context["errors"] = self._context["errors"][-50:]
            
            await self._persist_context()
    
    async def get_errors(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get error log."""
        async with self._lock:
            errors = self._context.get("errors", [])
            if limit:
                return errors[-limit:]
            return errors
    
    async def clear_context(self):
        """Clear all context data."""
        async with self._lock:
            self._context = {
                "session_id": None,
                "timestamp": None,
                "agents": {},
                "shared_state": {},
                "conversation_history": [],
                "resources": {},
                "errors": []
            }
            await self._persist_context()
    
    async def _persist_context(self):
        """Persist context to file if configured."""
        if self.context_file:
            try:
                with open(self.context_file, 'w') as f:
                    json.dump(self._context, f, indent=2)
            except Exception as e:
                logger.error(f"Failed to persist context to {self.context_file}: {e}")
    
    def load_context(self):
        """Load context from file."""
        try:
            with open(self.context_file, 'r') as f:
                self._context = json.load(f)
            logger.info(f"Loaded context from {self.context_file}")
        except Exception as e:
            logger.error(f"Failed to load context from {self.context_file}: {e}")
            self._context = {
                "session_id": None,
                "timestamp": None,
                "agents": {},
                "shared_state": {},
                "conversation_history": [],
                "resources": {},
                "errors": []
            }
    
    def get_context_summary(self) -> Dict[str, Any]:
        """Get a summary of the current context."""
        return {
            "session_id": self._context.get("session_id"),
            "timestamp": self._context.get("timestamp"),
            "agent_count": len(self._context.get("agents", {})),
            "shared_state_keys": list(self._context.get("shared_state", {}).keys()),
            "conversation_count": len(self._context.get("conversation_history", [])),
            "resource_types": list(self._context.get("resources", {}).keys()),
            "error_count": len(self._context.get("errors", []))
        }