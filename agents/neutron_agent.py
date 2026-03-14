"""
Neutron Agent for Multi-Agent Framework

This module provides the Neutron agent that handles network management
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
class NetworkRequest:
    """Represents a network management request."""
    action: str
    parameters: Dict[str, Any]
    request_id: str


@dataclass
class NetworkResult:
    """Represents the result of a network operation."""
    success: bool
    data: Optional[Dict[str, Any]]
    error: Optional[str]
    request_id: str
    execution_time: float


class NeutronAgent:
    """Neutron agent for network management operations."""
    
    def __init__(self, 
                 agent_name: str,
                 context_manager: ContextManager,
                 config_manager: ConfigManager,
                 openstack_wrapper: OpenStackCLIWrapper):
        """
        Initialize the Neutron agent.
        
        Args:
            agent_name: Name of the Neutron agent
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
        self.network_cache: Dict[str, Dict[str, Any]] = {}
        self.subnet_cache: Dict[str, Dict[str, Any]] = {}
        self.port_cache: Dict[str, Dict[str, Any]] = {}
        self.operation_history: List[Dict[str, Any]] = []
        
        # Configuration
        self.cache_timeout = self.config_manager.get('agents.neutron.cache_timeout', 300)
        self.max_concurrent_operations = self.config_manager.get('agents.neutron.max_concurrent_operations', 5)
        
        self.logger.info(f"Neutron agent initialized with name: {agent_name}")
    
    async def start(self):
        """Start the Neutron agent."""
        if self.is_running:
            self.logger.warning("Neutron agent is already running")
            return
        
        self.is_running = True
        await self.context_manager.update_agent_state(
            self.agent_name, 
            {"status": "running", "networks_cached": 0, "operations_completed": 0}
        )
        self.logger.info("Neutron agent started")
    
    async def stop(self):
        """Stop the Neutron agent."""
        self.is_running = False
        await self.context_manager.update_agent_state(
            self.agent_name, 
            {"status": "stopped", "networks_cached": len(self.network_cache),
             "operations_completed": len(self.operation_history)}
        )
        self.logger.info("Neutron agent stopped")
    
    async def handle_request(self, request: NetworkRequest) -> NetworkResult:
        """
        Handle a network management request.
        
        Args:
            request: Network request to handle
            
        Returns:
            Network result
        """
        if not self.is_running:
            return NetworkResult(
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
                f"neutron_operation_{request.request_id}",
                {
                    "action": request.action,
                    "success": result["success"],
                    "data": result.get("data"),
                    "error": result.get("error"),
                    "execution_time": execution_time
                }
            )
            
            return NetworkResult(
                success=result["success"],
                data=result.get("data"),
                error=result.get("error"),
                request_id=request.request_id,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            self.logger.error(f"Error handling {request.action} request: {e}")
            
            return NetworkResult(
                success=False,
                data=None,
                error=str(e),
                request_id=request.request_id,
                execution_time=execution_time
            )
    
    async def _execute_action(self, request: NetworkRequest) -> Dict[str, Any]:
        """Execute the specific network action."""
        action = request.action
        params = request.parameters
        
        if action == "list_networks":
            return await self._list_networks(**params)
        elif action == "show_network":
            network_id = params.get("network_id")
            if not network_id:
                raise ValueError("network_id is required for show_network action")
            return await self._show_network(network_id)
        elif action == "create_network":
            name = params.get("name")
            if not name:
                raise ValueError("name is required for create_network action")
            # Remove 'name' from kwargs to avoid duplicate argument
            kwargs = {k: v for k, v in params.items() if k != 'name'}
            return await self._create_network(name, **kwargs)
        elif action == "delete_network":
            network_id = params.get("network_id")
            if not network_id:
                raise ValueError("network_id is required for delete_network action")
            return await self._delete_network(network_id)
        elif action == "list_subnets":
            return await self._list_subnets(**params)
        elif action == "show_subnet":
            subnet_id = params.get("subnet_id")
            if not subnet_id:
                raise ValueError("subnet_id is required for show_subnet action")
            return await self._show_subnet(subnet_id)
        elif action == "create_subnet":
            name = params.get("name")
            network_id = params.get("network_id")
            subnet_range = params.get("subnet_range")
            if not name or not network_id or not subnet_range:
                raise ValueError("name, network_id, and subnet_range are required for create_subnet action")
            # Remove 'name', 'network_id', and 'subnet_range' from kwargs to avoid duplicate arguments
            kwargs = {k: v for k, v in params.items() if k not in ['name', 'network_id', 'subnet_range']}
            return await self._create_subnet(name, network_id, subnet_range, **kwargs)
        elif action == "delete_subnet":
            subnet_id = params.get("subnet_id")
            if not subnet_id:
                raise ValueError("subnet_id is required for delete_subnet action")
            return await self._delete_subnet(subnet_id)
        elif action == "list_ports":
            return await self._list_ports(**params)
        elif action == "show_port":
            port_id = params.get("port_id")
            if not port_id:
                raise ValueError("port_id is required for show_port action")
            return await self._show_port(port_id)
        elif action == "create_port":
            network_id = params.get("network_id")
            if not network_id:
                raise ValueError("network_id is required for create_port action")
            return await self._create_port(network_id, **params)
        elif action == "delete_port":
            port_id = params.get("port_id")
            if not port_id:
                raise ValueError("port_id is required for delete_port action")
            return await self._delete_port(port_id)
        else:
            raise ValueError(f"Unknown action: {action}")
    
    async def _list_networks(self, **kwargs) -> Dict[str, Any]:
        """List available networks."""
        self.logger.info("Listing networks")
        
        # Check cache first
        cache_key = f"list_networks_{hash(str(kwargs))}"
        if cache_key in self.network_cache:
            cached_data = self.network_cache[cache_key]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached network list")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.list_networks(**kwargs)
        
        if result.success:
            try:
                networks_data = json.loads(result.stdout)
                # Cache the result
                self.network_cache[cache_key] = {
                    "data": networks_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Found {len(networks_data)} networks")
                return {"success": True, "data": networks_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse network list JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to list networks: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _show_network(self, network_id: str) -> Dict[str, Any]:
        """Show network details."""
        self.logger.info(f"Showing network details for {network_id}")
        
        # Check cache first
        if network_id in self.network_cache:
            cached_data = self.network_cache[network_id]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached network details")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.show_network(network_id)
        
        if result.success:
            try:
                network_data = json.loads(result.stdout)
                # Cache the result
                self.network_cache[network_id] = {
                    "data": network_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Retrieved details for network {network_id}")
                return {"success": True, "data": network_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse network details JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to show network {network_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _create_network(self, name: str, **kwargs) -> Dict[str, Any]:
        """Create a new network."""
        self.logger.info(f"Creating network {name}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.create_network(name, **kwargs)
        
        if result.success:
            try:
                network_data = json.loads(result.stdout)
                # Cache the new network
                if "id" in network_data:
                    self.network_cache[network_data["id"]] = {
                        "data": network_data,
                        "timestamp": asyncio.get_event_loop().time()
                    }
                self.logger.info(f"Successfully created network {name}")
                return {"success": True, "data": network_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse created network JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to create network {name}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _delete_network(self, network_id: str) -> Dict[str, Any]:
        """Delete a network."""
        self.logger.info(f"Deleting network {network_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.delete_network(network_id)
        
        if result.success:
            # Remove from cache
            if network_id in self.network_cache:
                del self.network_cache[network_id]
            self.logger.info(f"Successfully deleted network {network_id}")
            return {"success": True, "data": {"message": f"Network {network_id} deleted successfully"}}
        else:
            self.logger.error(f"Failed to delete network {network_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _list_subnets(self, **kwargs) -> Dict[str, Any]:
        """List available subnets."""
        self.logger.info("Listing subnets")
        
        # Check cache first
        cache_key = f"list_subnets_{hash(str(kwargs))}"
        if cache_key in self.subnet_cache:
            cached_data = self.subnet_cache[cache_key]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached subnet list")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.list_subnets(**kwargs)
        
        if result.success:
            try:
                subnets_data = json.loads(result.stdout)
                # Cache the result
                self.subnet_cache[cache_key] = {
                    "data": subnets_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Found {len(subnets_data)} subnets")
                return {"success": True, "data": subnets_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse subnet list JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to list subnets: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _show_subnet(self, subnet_id: str) -> Dict[str, Any]:
        """Show subnet details."""
        self.logger.info(f"Showing subnet details for {subnet_id}")
        
        # Check cache first
        if subnet_id in self.subnet_cache:
            cached_data = self.subnet_cache[subnet_id]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached subnet details")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.show_subnet(subnet_id)
        
        if result.success:
            try:
                subnet_data = json.loads(result.stdout)
                # Cache the result
                self.subnet_cache[subnet_id] = {
                    "data": subnet_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Retrieved details for subnet {subnet_id}")
                return {"success": True, "data": subnet_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse subnet details JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to show subnet {subnet_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _create_subnet(self, name: str, network_id: str, subnet_range: str, **kwargs) -> Dict[str, Any]:
        """Create a new subnet."""
        self.logger.info(f"Creating subnet {name} in network {network_id} with range {subnet_range}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.create_subnet(name, network_id, subnet_range, **kwargs)
        
        if result.success:
            try:
                subnet_data = json.loads(result.stdout)
                # Cache the new subnet
                if "id" in subnet_data:
                    self.subnet_cache[subnet_data["id"]] = {
                        "data": subnet_data,
                        "timestamp": asyncio.get_event_loop().time()
                    }
                self.logger.info(f"Successfully created subnet {name}")
                return {"success": True, "data": subnet_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse created subnet JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to create subnet {name}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _delete_subnet(self, subnet_id: str) -> Dict[str, Any]:
        """Delete a subnet."""
        self.logger.info(f"Deleting subnet {subnet_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.delete_subnet(subnet_id)
        
        if result.success:
            # Remove from cache
            if subnet_id in self.subnet_cache:
                del self.subnet_cache[subnet_id]
            self.logger.info(f"Successfully deleted subnet {subnet_id}")
            return {"success": True, "data": {"message": f"Subnet {subnet_id} deleted successfully"}}
        else:
            self.logger.error(f"Failed to delete subnet {subnet_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _list_ports(self, **kwargs) -> Dict[str, Any]:
        """List available ports."""
        self.logger.info("Listing ports")
        
        # Check cache first
        cache_key = f"list_ports_{hash(str(kwargs))}"
        if cache_key in self.port_cache:
            cached_data = self.port_cache[cache_key]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached port list")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.execute_command(f"openstack port list {' '.join([f'--{k} {v}' for k, v in kwargs.items()])}")
        
        if result.success:
            try:
                ports_data = json.loads(result.stdout)
                # Cache the result
                self.port_cache[cache_key] = {
                    "data": ports_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Found {len(ports_data)} ports")
                return {"success": True, "data": ports_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse port list JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to list ports: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _show_port(self, port_id: str) -> Dict[str, Any]:
        """Show port details."""
        self.logger.info(f"Showing port details for {port_id}")
        
        # Check cache first
        if port_id in self.port_cache:
            cached_data = self.port_cache[port_id]
            if asyncio.get_event_loop().time() - cached_data["timestamp"] < self.cache_timeout:
                self.logger.info("Returning cached port details")
                return {"success": True, "data": cached_data["data"]}
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.execute_command(f"openstack port show {port_id}")
        
        if result.success:
            try:
                port_data = json.loads(result.stdout)
                # Cache the result
                self.port_cache[port_id] = {
                    "data": port_data,
                    "timestamp": asyncio.get_event_loop().time()
                }
                self.logger.info(f"Retrieved details for port {port_id}")
                return {"success": True, "data": port_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse port details JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to show port {port_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _create_port(self, network_id: str, **kwargs) -> Dict[str, Any]:
        """Create a new port."""
        self.logger.info(f"Creating port in network {network_id}")
        
        # Build command
        cmd = f"openstack port create --network {network_id}"
        for key, value in kwargs.items():
            if isinstance(value, bool) and value:
                cmd += f" --{key}"
            elif not isinstance(value, bool):
                cmd += f" --{key} {value}"
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.execute_command(cmd)
        
        if result.success:
            try:
                port_data = json.loads(result.stdout)
                # Cache the new port
                if "id" in port_data:
                    self.port_cache[port_data["id"]] = {
                        "data": port_data,
                        "timestamp": asyncio.get_event_loop().time()
                    }
                self.logger.info(f"Successfully created port")
                return {"success": True, "data": port_data}
            except json.JSONDecodeError:
                self.logger.warning("Failed to parse created port JSON")
                return {"success": True, "data": {"output": result.stdout}}
        else:
            self.logger.error(f"Failed to create port: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def _delete_port(self, port_id: str) -> Dict[str, Any]:
        """Delete a port."""
        self.logger.info(f"Deleting port {port_id}")
        
        # Execute OpenStack command
        result = await self.openstack_wrapper.execute_command(f"openstack port delete {port_id}")
        
        if result.success:
            # Remove from cache
            if port_id in self.port_cache:
                del self.port_cache[port_id]
            self.logger.info(f"Successfully deleted port {port_id}")
            return {"success": True, "data": {"message": f"Port {port_id} deleted successfully"}}
        else:
            self.logger.error(f"Failed to delete port {port_id}: {result.stderr}")
            return {"success": False, "error": result.stderr}
    
    async def get_agent_status(self) -> Dict[str, Any]:
        """Get the current status of the Neutron agent."""
        return {
            "agent_name": self.agent_name,
            "is_running": self.is_running,
            "networks_cached": len(self.network_cache),
            "subnets_cached": len(self.subnet_cache),
            "ports_cached": len(self.port_cache),
            "operations_completed": len(self.operation_history),
            "recent_operations": self.operation_history[-10:] if self.operation_history else [],
            "cache_sizes": {
                "networks": len(self.network_cache),
                "subnets": len(self.subnet_cache),
                "ports": len(self.port_cache)
            }
        }
    
    def clear_cache(self):
        """Clear all caches."""
        self.network_cache.clear()
        self.subnet_cache.clear()
        self.port_cache.clear()
        self.logger.info("All caches cleared")
    
    async def refresh_cache(self):
        """Refresh all caches by fetching networks, subnets, and ports."""
        self.logger.info("Refreshing network caches")
        await self._list_networks()
        await self._list_subnets()
        await self._list_ports()
        self.logger.info("Network caches refreshed")