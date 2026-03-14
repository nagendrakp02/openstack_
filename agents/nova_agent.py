"""
Nova Agent for Multi-Agent Framework

This module provides the Nova agent that handles compute resource
management operations in OpenStack.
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
class ComputeRequest:
    """Represents a compute management request."""
    action: str
    parameters: Dict[str, Any]
    request_id: str


@dataclass
class ComputeResult:
    """Represents the result of a compute operation."""
    success: bool
    data: Optional[Dict[str, Any]]
    error: Optional[str]
    request_id: str
    execution_time: float


class NovaAgent:
    """Nova agent for compute resource management operations."""
    
    def __init__(self, 
                 agent_name: str,
                 context_manager: ContextManager,
                 config_manager: ConfigManager,
                 openstack_wrapper: OpenStackCLIWrapper):
        """
        Initialize the Nova agent.
        
        Args:
            agent_name: Name of the Nova agent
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
        self.server_cache: Dict[str, Dict[str, Any]] = {}
        self.flavor_cache: Dict[str, Dict[str, Any]] = {}
        self.keypair_cache: Dict[str, Dict[str, Any]] = {}
        self.operation_history: List[Dict[str, Any]] = []
        
        # Configuration
        self.cache_timeout = self.config_manager.get('agents.nova.cache_timeout', 300)
        self.max_concurrent_operations = self.config_manager.get('agents.nova.max_concurrent_operations', 5)
        self.server_action_timeout = self.config_manager.get('agents.nova.server_action_timeout', 600)
        
        self.logger.info(f"Nova agent initialized with name: {agent_name}")
    
    async def start(self):
        """Start the Nova agent."""
        if self.is_running:
            self.logger.warning("Nova agent is already running")
            return
        
        self.is_running = True
        await self.context_manager.update_agent_state(
            self.agent_name, 
            {"status": "running", "servers_cached": 0, "operations_completed": 0}
        )
        self.logger.info("Nova agent started")
    
    async def stop(self):
        """Stop the Nova agent."""
        self.is_running = False
        await self.context_manager.update_agent_state(
            self.agent_name, 
            {"status": "stopped", "servers_cached": len(self.server_cache),
             "operations_completed": len(self.operation_history)}
        )
        self.logger.info("Nova agent stopped")
    
    async def handle_request(self, request: ComputeRequest) -> ComputeResult:
        """
        Handle a compute management request.
        
        Args:
            request: Compute request to handle
            
        Returns:
            Compute result
        """
        if not self.is_running:
            return ComputeResult(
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
                f"nova_operation_{request.request_id}",
                {
                    "action": request.action,
                    "success": result["success"],
                    "data": result.get("data"),
                    "error": result.get("error"),
                    "execution_time": execution_time
                }
            )
            
            return ComputeResult(
                success=result["success"],
                data=result.get("data"),
                error=result.get("error"),
                request_id=request.request_id,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            self.logger.error(f"Error handling {request.action} request: {e}")
            
            return ComputeResult(
                success=False,
                data=None,
                error=str(e),
                request_id=request.request_id,
                execution_time=execution_time
            )
    
    async def _execute_action(self, request: ComputeRequest) -> Dict[str, Any]:
        """Execute the specific compute action."""
        action = request.action
        params = request.parameters
        
        if action == "list_servers":
            return await self._list_servers(**params)
        elif action == "show_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for show_server action")
            return await self._show_server(server_id)
        elif action == "create_server":
            name = params.get("name")
            image_id = params.get("image_id")
            flavor_id = params.get("flavor_id")
            network_id = params.get("network_id")
            if not name or not image_id or not flavor_id or not network_id:
                raise ValueError("name, image_id, flavor_id, and network_id are required for create_server action")
            # Pass all parameters as kwargs to the new method signature
            return await self._create_server(**params)
        elif action == "delete_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for delete_server action")
            return await self._delete_server(server_id, **params)
        elif action == "list_flavors":
            return await self._list_flavors(**params)
        elif action == "show_flavor":
            flavor_id = params.get("flavor_id")
            if not flavor_id:
                raise ValueError("flavor_id is required for show_flavor action")
            return await self._show_flavor(flavor_id)
        elif action == "create_flavor":
            name = params.get("name")
            ram = params.get("ram")
            vcpus = params.get("vcpus")
            disk = params.get("disk")
            if not name or ram is None or vcpus is None or disk is None:
                raise ValueError("name, ram, vcpus, and disk are required for create_flavor action")
            return await self._create_flavor(name, ram, vcpus, disk, **params)
        elif action == "delete_flavor":
            flavor_id = params.get("flavor_id")
            if not flavor_id:
                raise ValueError("flavor_id is required for delete_flavor action")
            return await self._delete_flavor(flavor_id)
        elif action == "list_keypairs":
            return await self._list_keypairs(**params)
        elif action == "show_keypair":
            keypair_name = params.get("keypair_name")
            if not keypair_name:
                raise ValueError("keypair_name is required for show_keypair action")
            return await self._show_keypair(keypair_name)
        elif action == "create_keypair":
            name = params.get("name")
            if not name:
                raise ValueError("name is required for create_keypair action")
            return await self._create_keypair(name, **params)
        elif action == "delete_keypair":
            keypair_name = params.get("keypair_name")
            if not keypair_name:
                raise ValueError("keypair_name is required for delete_keypair action")
            return await self._delete_keypair(keypair_name)
        elif action == "start_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for start_server action")
            return await self._start_server(server_id)
        elif action == "stop_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for stop_server action")
            return await self._stop_server(server_id)
        elif action == "restart_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for restart_server action")
            return await self._restart_server(server_id)
        elif action == "pause_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for pause_server action")
            return await self._pause_server(server_id)
        elif action == "unpause_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for unpause_server action")
            return await self._unpause_server(server_id)
        elif action == "suspend_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for suspend_server action")
            return await self._suspend_server(server_id)
        elif action == "resume_server":
            server_id = params.get("server_id")
            if not server_id:
                raise ValueError("server_id is required for resume_server action")
            return await self._resume_server(server_id)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def _list_servers(self, **kwargs) -> Dict[str, Any]:
        """List available servers."""
        self.logger.info("Listing servers")
        
        # Check cache first
        cache_key = f"list_servers_{hash(str(kwargs))}"
        if cache_key in self.server_cache:
            cached_data = self.server_cache[cache_key]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached server list")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.list_servers(**kwargs)
        
        if result.success:
            try:
                servers_data = json.loads(result.stdout)
                # Cache the result
                self.server_cache[cache_key] = {
                    "data": servers_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Found {len(servers_data)} servers")
                return {"success": True, "data": servers_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse server list JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to list servers: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _show_server(self, server_id: str) -> Dict[str, Any]:
        """Show server details."""
        self.logger.info(f"Showing server details for {server_id}")
        
        # Check cache first
        if server_id in self.server_cache:
            cached_data = self.server_cache[server_id]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached server details")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.show_server(server_id)
        
        if result.success:
            try:
                server_data = json.loads(result.stdout)
                # Cache the result
                self.server_cache[server_id] = {
                    "data": server_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Retrieved details for server {server_id}")
                return {"success": True, "data": server_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse server details JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to show server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _create_server(self, **kwargs) -> Dict[str, Any]:
        """Create a new server."""
        name = kwargs.get('name', 'test-server')
        image_id = kwargs.get('image_id')
        flavor_id = kwargs.get('flavor_id')
        network_id = kwargs.get('network_id')
        
        if not name or not image_id or not flavor_id or not network_id:
            raise ValueError("name, image_id, flavor_id, and network_id are required")
        
        self.logger.info(f"Creating server {name}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.create_server(
            name=name, 
            image_id=image_id, 
            flavor_id=flavor_id, 
            network_id=network_id
        )
        
        if result.success:
            try:
                server_data = json.loads(result.stdout)
                # Cache the new server
                if "id" in server_data:
                    self.server_cache[server_data["id"]] = {
                        "data": server_data,
                        "timestamp": asyncio.get_event_loop().time()
                    }
                self.logger.info(f"Successfully created server {name}")
                return {"success": True, "data": server_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse created server JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to create server {name}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _delete_server(self, server_id: str, **kwargs) -> Dict[str, Any]:
        """Delete a server."""
        self.logger.info(f"Deleting server {server_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.delete_server(server_id, **kwargs)
        
        if result.success:
            # Remove from cache
            if server_id in self.server_cache:
                del self.server_cache[server_id]
            self.logger.info(f"Successfully deleted server {server_id}")
            return {"success": True, "data": {"message": f"Server {server_id} deleted successfully"}}
        else:
            self.logger.error(f"Failed to delete server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _list_flavors(self, **kwargs) -> Dict[str, Any]:
        """List available flavors."""
        self.logger.info("Listing flavors")
        
        # Check cache first
        cache_key = f"list_flavors_{hash(str(kwargs))}"
        if cache_key in self.flavor_cache:
            cached_data = self.flavor_cache[cache_key]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached flavor list")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.list_flavors(**kwargs)
        
        if result.success:
            try:
                flavors_data = json.loads(result.stdout)
                # Cache the result
                self.flavor_cache[cache_key] = {
                    "data": flavors_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Found {len(flavors_data)} flavors")
                return {"success": True, "data": flavors_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse flavor list JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to list flavors: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _show_flavor(self, flavor_id: str) -> Dict[str, Any]:
        """Show flavor details."""
        self.logger.info(f"Showing flavor details for {flavor_id}")
        
        # Check cache first
        if flavor_id in self.flavor_cache:
            cached_data = self.flavor_cache[flavor_id]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached flavor details")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.show_flavor(flavor_id)
        
        if result.success:
            try:
                flavor_data = json.loads(result.stdout)
                # Cache the result
                self.flavor_cache[flavor_id] = {
                    "data": flavor_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Retrieved details for flavor {flavor_id}")
                return {"success": True, "data": flavor_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse flavor details JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to show flavor {flavor_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _create_flavor(self, name: str, ram: int, vcpus: int, disk: int, **kwargs) -> Dict[str, Any]:
        """Create a new flavor."""
        self.logger.info(f"Creating flavor {name} with {ram}MB RAM, {vcpus} VCPUs, {disk}GB disk")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.create_flavor(name, ram, vcpus, disk, **kwargs)
        
        if result.success:
            try:
                flavor_data = json.loads(result.stdout)
                # Cache the new flavor
                if "id" in flavor_data:
                    self.flavor_cache[flavor_data["id"]] = {
                        "data": flavor_data,
                        "timestamp": asyncio.get_event_loop().time()
                    }
                self.logger.info(f"Successfully created flavor {name}")
                return {"success": True, "data": flavor_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse created flavor JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to create flavor {name}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _delete_flavor(self, flavor_id: str) -> Dict[str, Any]:
        """Delete a flavor."""
        self.logger.info(f"Deleting flavor {flavor_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.delete_flavor(flavor_id)
        
        if result.success:
            # Remove from cache
            if flavor_id in self.flavor_cache:
                del self.flavor_cache[flavor_id]
            self.logger.info(f"Successfully deleted flavor {flavor_id}")
            return {"success": True, "data": {"message": f"Flavor {flavor_id} deleted successfully"}}
        else:
            self.logger.error(f"Failed to delete flavor {flavor_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _list_keypairs(self, **kwargs) -> Dict[str, Any]:
        """List available key pairs."""
        self.logger.info("Listing key pairs")
        
        # Check cache first
        cache_key = f"list_keypairs_{hash(str(kwargs))}"
        if cache_key in self.keypair_cache:
            cached_data = self.keypair_cache[cache_key]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached keypair list")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.list_keypairs(**kwargs)
        
        if result.success:
            try:
                keypairs_data = json.loads(result.stdout)
                # Cache the result
                self.keypair_cache[cache_key] = {
                    "data": keypairs_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Found {len(keypairs_data)} key pairs")
                return {"success": True, "data": keypairs_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse keypair list JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to list keypairs: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _show_keypair(self, keypair_name: str) -> Dict[str, Any]:
        """Show key pair details."""
        self.logger.info(f"Showing keypair details for {keypair_name}")
        
        # Check cache first
        if keypair_name in self.keypair_cache:
            cached_data = self.keypair_cache[keypair_name]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached keypair details")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.show_keypair(keypair_name)
        
        if result.success:
            try:
                keypair_data = json.loads(result.stdout)
                # Cache the result
                self.keypair_cache[keypair_name] = {
                    "data": keypair_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Retrieved details for keypair {keypair_name}")
                return {"success": True, "data": keypair_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse keypair details JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to show keypair {keypair_name}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _create_keypair(self, name: str, **kwargs) -> Dict[str, Any]:
        """Create a new key pair."""
        self.logger.info(f"Creating keypair {name}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.create_keypair(name, **kwargs)
        
        if result.success:
            try:
                keypair_data = json.loads(result.stdout)
                # Cache the new keypair
                self.keypair_cache[name] = {
                    "data": keypair_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Successfully created keypair {name}")
                return {"success": True, "data": keypair_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse created keypair JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to create keypair {name}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _delete_keypair(self, keypair_name: str) -> Dict[str, Any]:
        """Delete a key pair."""
        self.logger.info(f"Deleting keypair {keypair_name}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.delete_keypair(keypair_name)
        
        if result.success:
            # Remove from cache
            if keypair_name in self.keypair_cache:
                del self.keypair_cache[keypair_name]
            self.logger.info(f"Successfully deleted keypair {keypair_name}")
            return {"success": True, "data": {"message": f"Keypair {keypair_name} deleted successfully"}}
        else:
            self.logger.error(f"Failed to delete keypair {keypair_name}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _start_server(self, server_id: str) -> Dict[str, Any]:
        """Start a server."""
        self.logger.info(f"Starting server {server_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.start_server(server_id)
        
        if result.success:
            # Refresh server details to update cache
            refresh_result = await self._show_server(server_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to start server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _stop_server(self, server_id: str) -> Dict[str, Any]:
        """Stop a server."""
        self.logger.info(f"Stopping server {server_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.stop_server(server_id)
        
        if result.success:
            # Refresh server details to update cache
            refresh_result = await self._show_server(server_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to stop server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _restart_server(self, server_id: str) -> Dict[str, Any]:
        """Restart a server."""
        self.logger.info(f"Restarting server {server_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.restart_server(server_id)
        
        if result.success:
            # Refresh server details to update cache
            refresh_result = await self._show_server(server_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to restart server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _pause_server(self, server_id: str) -> Dict[str, Any]:
        """Pause a server."""
        self.logger.info(f"Pausing server {server_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.pause_server(server_id)
        
        if result.success:
            # Refresh server details to update cache
            refresh_result = await self._show_server(server_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to pause server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _unpause_server(self, server_id: str) -> Dict[str, Any]:
        """Unpause a server."""
        self.logger.info(f"Unpausing server {server_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.unpause_server(server_id)
        
        if result.success:
            # Refresh server details to update cache
            refresh_result = await self._show_server(server_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to unpause server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _suspend_server(self, server_id: str) -> Dict[str, Any]:
        """Suspend a server."""
        self.logger.info(f"Suspending server {server_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.suspend_server(server_id)
        
        if result.success:
            # Refresh server details to update cache
            refresh_result = await self._show_server(server_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to suspend server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _resume_server(self, server_id: str) -> Dict[str, Any]:
        """Resume a server."""
        self.logger.info(f"Resuming server {server_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.resume_server(server_id)
        
        if result.success:
            # Refresh server details to update cache
            refresh_result = await self._show_server(server_id)
            return refresh_result
        else:
            self.logger.error(f"Failed to resume server {server_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def get_agent_status(self) -> Dict[str, Any]:
        """Get the current status of the Nova agent."""
        return {
            "agent_name": self.agent_name,
            "is_running": self.is_running,
            "servers_cached": len(self.server_cache),
            "flavors_cached": len(self.flavor_cache),
            "keypairs_cached": len(self.keypair_cache),
            "operations_completed": len(self.operation_history),
            "recent_operations": self.operation_history[-10:] if self.operation_history else [],
            "cache_sizes": {
                "servers": len(self.server_cache),
                "flavors": len(self.flavor_cache),
                "keypairs": len(self.keypair_cache)
            }
        }
    
    def clear_cache(self):
        """Clear all caches."""
        self.server_cache.clear()
        self.flavor_cache.clear()
        self.keypair_cache.clear()
        self.logger.info("All caches cleared")
    
    async def refresh_cache(self):
        """Refresh all caches by fetching servers, flavors, and keypairs."""
        self.logger.info("Refreshing compute caches")
        await self._list_servers()
        await self._list_flavors()
        await self._list_keypairs()
        self.logger.info("Compute caches refreshed")