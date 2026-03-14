"""
Glance Agent for Multi-Agent Framework

This module provides the Glance agent that handles image management
operations in OpenStack.
"""

import asyncio
import json
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from pathlib import Path

from mcp.context_manager import ContextManager
from openstack.cli_wrapper import OpenStackCLIWrapper
from utils.logger import AgentLogger
from utils.config import ConfigManager

logger = logging.getLogger(__name__)


@dataclass
class ImageRequest:
    """Represents an image management request."""
    action: str
    parameters: Dict[str, Any]
    request_id: str


@dataclass
class ImageResult:
    """Represents the result of an image operation."""
    success: bool
    data: Optional[Dict[str, Any]]
    error: Optional[str]
    request_id: str
    execution_time: float


class GlanceAgent:
    """Glance agent for image management operations."""
    
    def __init__(self, 
                 agent_name: str,
                 context_manager: ContextManager,
                 config_manager: ConfigManager,
                 openstack_wrapper: OpenStackCLIWrapper):
        """
        Initialize the Glance agent.
        
        Args:
            agent_name: Name of the Glance agent
            context_manager: MCP context manager
            config_manager: Configuration manager
            openstack_wrapper: OpenStack CLI wrapper
        """
        self.agent_name = agent_name
        self.context_manager = context_manager
        self.config_manager = config_manager
        self.openstack_wrapper = openstack_wrapper
        self.logger = AgentLogger(agent_name, logger)
        
        # Agent state
        self.is_running = False
        self.image_cache: Dict[str, Dict[str, Any]] = {}
        self.operation_history: List[Dict[str, Any]] = []
        
        # Configuration
        self.cache_timeout = self.config_manager.get('agents.glance.cache_timeout', 300)
        self.max_concurrent_operations = self.config_manager.get('agents.glance.max_concurrent_operations', 5)
        
        self.logger.info(f"Glance agent initialized with name: {agent_name}")
    
    async def start(self):
        """Start the Glance agent."""
        if self.is_running:
            self.logger.warning("Glance agent is already running")
            return
        
        self.is_running = True
        await self.context_manager.update_agent_state(
            self.agent_name, 
            {"status": "running", "images_cached": 0, "operations_completed": 0}
        )
        self.logger.info("Glance agent started")
    
    async def stop(self):
        """Stop the Glance agent."""
        self.is_running = False
        await self.context_manager.update_agent_state(
            self.agent_name, 
            {"status": "stopped", "images_cached": len(self.image_cache),
             "operations_completed": len(self.operation_history)}
        )
        self.logger.info("Glance agent stopped")
    
    async def handle_request(self, request: ImageRequest) -> ImageResult:
        """
        Handle an image management request.
        
        Args:
            request: Image request to handle
            
        Returns:
            Image result
        """
        if not self.is_running:
            return ImageResult(
                success=False,
                data=None,
                error="Agent is not running",
                request_id=request.request_id,
                execution_time=0
            )
        
        start_time = asyncio.get_event_loop().time()
        
        try:
            self.logger.action(f"Handling {request.action} request", request.parameters)
            await self.context_manager.add_conversation_message(
                self.agent_name, 
                f"Processing {request.action} request with parameters: {request.parameters}"
            )
            
            # Execute the appropriate action
            result = await self._execute_action(request)
            
            execution_time = asyncio.get_event_loop().time() - start_time
            
            # Log operation
            operation_log = {
                "action": request.action,
                "parameters": request.parameters,
                "success": result["success"],
                "error": result.get("error"),
                "execution_time": execution_time,
                "timestamp": asyncio.get_event_loop().time()
            }
            self.operation_history.append(operation_log)
            
            # Update context
            await self.context_manager.update_shared_state(
                f"glance_operation_{request.request_id}",
                {
                    "action": request.action,
                    "success": result["success"],
                    "data": result.get("data"),
                    "error": result.get("error"),
                    "execution_time": execution_time
                }
            )
            
            return ImageResult(
                success=result["success"],
                data=result.get("data"),
                error=result.get("error"),
                request_id=request.request_id,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            self.logger.error(f"Error handling {request.action} request: {e}")
            
            return ImageResult(
                success=False,
                data=None,
                error=str(e),
                request_id=request.request_id,
                execution_time=execution_time
            )
    
    async def _execute_action(self, request: ImageRequest) -> Dict[str, Any]:
        """Execute the specific image action."""
        action = request.action
        params = request.parameters
        
        if action == "list_images":
            return await self._list_images(**params)
        elif action == "show_image":
            image_id = params.get("image_id")
            if not image_id:
                raise ValueError("image_id is required for show_image action")
            return await self._show_image(image_id)
        elif action == "create_image":
            name = params.get("name")
            file_path = params.get("file_path")
            if not name or not file_path:
                raise ValueError("name and file_path are required for create_image action")
            return await self._create_image(name, file_path, **params)
        elif action == "delete_image":
            image_id = params.get("image_id")
            if not image_id:
                raise ValueError("image_id is required for delete_image action")
            return await self._delete_image(image_id)
        elif action == "update_image":
            image_id = params.get("image_id")
            properties = params.get("properties", {})
            if not image_id:
                raise ValueError("image_id is required for update_image action")
            return await self._update_image(image_id, properties)
        elif action == "set_image_property":
            image_id = params.get("image_id")
            property_name = params.get("property_name")
            value = params.get("value")
            if not image_id or not property_name or value is None:
                raise ValueError("image_id, property_name, and value are required for set_image_property action")
            return await self._set_image_property(image_id, property_name, value)
        elif action == "unset_image_property":
            image_id = params.get("image_id")
            property_name = params.get("property_name")
            if not image_id or not property_name:
                raise ValueError("image_id and property_name are required for unset_image_property action")
            return await self._unset_image_property(image_id, property_name)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def _list_images(self, **kwargs) -> Dict[str, Any]:
        """List available images."""
        self.logger.info("Listing images")
        
        # Check cache first
        cache_key = f"list_images_{hash(str(kwargs))}"
        if cache_key in self.image_cache:
            cached_data = self.image_cache[cache_key]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached image list")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.list_images(**kwargs)
        
        if result.success:
            try:
                images_data = json.loads(result.stdout)
                # Cache the result
                self.image_cache[cache_key] = {
                    "data": images_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Found {len(images_data)} images")
                return {"success": True, "data": images_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse image list JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to list images: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _show_image(self, image_id: str) -> Dict[str, Any]:
        """Show image details."""
        self.logger.info(f"Showing image details for {image_id}")
        
        # Check cache first
        if image_id in self.image_cache:
            cached_data = self.image_cache[image_id]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached image details")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.show_image(image_id)
        
        if result.success:
            try:
                image_data = json.loads(result.stdout)
                # Cache the result
                self.image_cache[image_id] = {
                    "data": image_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Retrieved details for image {image_id}")
                return {"success": True, "data": image_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse image details JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to show image {image_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _create_image(self, name: str, file_path: str, **kwargs) -> Dict[str, Any]:
        """Create a new image."""
        self.logger.info(f"Creating image {name} from {file_path}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.create_image(name, file_path, **kwargs)
        
        if result.success:
            try:
                image_data = json.loads(result.stdout)
                # Cache the new image
                if "id" in image_data:
                    self.image_cache[image_data["id"]] = {
                        "data": image_data,
                        "timestamp": asyncio.get_event_loop().time()
                    }
                self.logger.info(f"Successfully created image {name}")
                return {"success": True, "data": image_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse created image JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to create image {name}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _delete_image(self, image_id: str) -> Dict[str, Any]:
        """Delete an image."""
        self.logger.info(f"Deleting image {image_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.delete_image(image_id)
        
        if result.success:
            # Remove from cache
            if image_id in self.image_cache:
                del self.image_cache[image_id]
            self.logger.info(f"Successfully deleted image {image_id}")
            return {"success": True, "data": {"message": f"Image {image_id} deleted successfully"}}
        else:
            self.logger.error(f"Failed to delete image {image_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _update_image(self, image_id: str, properties: Dict[str, Any]) -> Dict[str, Any]:
        """Update image properties."""
        self.logger.info(f"Updating image {image_id} with properties: {properties}")
        
        # For now, we'll handle this by setting individual properties
        # In a real implementation, you might want to use the update command directly
        results = []
        
        for key, value in properties.items():
            result = await self._set_image_property(image_id, key, value)
            results.append(result)
        
        # Check if all operations succeeded
        all_success = all(r["success"] for r in results)
        
        if all_success:
            # Refresh the image details
            refresh_result = await self._show_image(image_id)
            return refresh_result
        else:
            failed_ops = [r for r in results if not r["success"]]
            error_msg = f"Failed to update some properties: {[r.get('error') for r in failed_ops]}"
            return {"success": False, "error": error_msg}
    
    async def _set_image_property(self, image_id: str, property_name: str, value: str) -> Dict[str, Any]:
        """Set an image property."""
        self.logger.info(f"Setting property {property_name}={value} for image {image_id}")
        
        # Execute OpenStack command
        command = f"openstack image set --property {property_name}={value} {image_id}"
        result = await self.openstack_wrapper.execute_command(command)
        
        if result.success:
            # Refresh the image details to update cache
            refresh_result = await self._show_image(image_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to set property {property_name} for image {image_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _unset_image_property(self, image_id: str, property_name: str) -> Dict[str, Any]:
        """Unset an image property."""
        self.logger.info(f"Unsetting property {property_name} for image {image_id}")
        
        # Execute OpenStack command
        command = f"openstack image unset --property {property_name} {image_id}"
        result = await self.openstack_wrapper.execute_command(command)
        
        if result.success:
            # Refresh the image details to update cache
            refresh_result = await self._show_image(image_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to unset property {property_name} for image {image_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def get_agent_status(self) -> Dict[str, Any]:
        """Get the current status of the Glance agent."""
        return {
            "agent_name": self.agent_name,
            "is_running": self.is_running,
            "images_cached": len(self.image_cache),
            "operations_completed": len(self.operation_history),
            "recent_operations": self.operation_history[-10:] if self.operation_history else [],
            "cache_size": len(self.image_cache)
        }
    
    def clear_cache(self):
        """Clear the image cache."""
        self.image_cache.clear()
        self.logger.info("Image cache cleared")
    
    async def refresh_cache(self):
        """Refresh the image cache by fetching all images."""
        self.logger.info("Refreshing image cache")
        await self._list_images()
        self.logger.info("Image cache refreshed")