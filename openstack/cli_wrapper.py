"""
OpenStack CLI Wrapper for Multi-Agent Framework

This module provides a wrapper around OpenStack CLI commands,
enabling agents to interact with OpenStack resources through
standardized interfaces.
"""

import subprocess
import json
import logging
import asyncio
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from pathlib import Path
import shlex
import time

from .commands import OpenStackCommands

logger = logging.getLogger(__name__)


@dataclass
class CommandResult:
    """Represents the result of an OpenStack CLI command."""
    success: bool
    stdout: str
    stderr: str
    return_code: int
    command: str
    execution_time: float


class OpenStackCLIWrapper:
    """Wrapper for OpenStack CLI commands."""
    
    def __init__(self, 
                 auth_url: Optional[str] = None,
                 username: Optional[str] = None,
                 password: Optional[str] = None,
                 project_name: Optional[str] = None,
                 project_domain_name: str = "default",
                 user_domain_name: str = "default",
                 region_name: Optional[str] = None,
                 timeout: int = 300):
        """
        Initialize the OpenStack CLI wrapper.
        
        Args:
            auth_url: OpenStack authentication URL
            username: OpenStack username
            password: OpenStack password
            project_name: OpenStack project name
            project_domain_name: Project domain name (default: "default")
            user_domain_name: User domain name (default: "default")
            region_name: OpenStack region name
            timeout: Command timeout in seconds (default: 300)
        """
        self.auth_url = auth_url
        self.username = username
        self.password = password
        self.project_name = project_name
        self.project_domain_name = project_domain_name
        self.user_domain_name = user_domain_name
        self.region_name = region_name
        self.timeout = timeout
        self.commands = OpenStackCommands()
        
        # Environment variables for OpenStack CLI
        self.env = self._build_env()
    
    def _build_env(self) -> Dict[str, str]:
        """Build environment variables for OpenStack CLI."""
        env = {}
        
        if self.auth_url:
            env["OS_AUTH_URL"] = self.auth_url
        if self.username:
            env["OS_USERNAME"] = self.username
        if self.password:
            env["OS_PASSWORD"] = self.password
        if self.project_name:
            env["OS_PROJECT_NAME"] = self.project_name
        if self.project_domain_name:
            env["OS_PROJECT_DOMAIN_NAME"] = self.project_domain_name
        if self.user_domain_name:
            env["OS_USER_DOMAIN_NAME"] = self.user_domain_name
        if self.region_name:
            env["OS_REGION_NAME"] = self.region_name
        
        # Add existing environment variables
        import os
        env.update(os.environ)
        
        return env
    
    def update_credentials(self, **kwargs):
        """Update OpenStack credentials."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.env = self._build_env()
    
    async def execute_command(self, command: str, 
                            parse_json: bool = True,
                            timeout: Optional[int] = None) -> CommandResult:
        """
        Execute an OpenStack CLI command.
        
        Args:
            command: The OpenStack CLI command to execute
            parse_json: Whether to parse JSON output (default: True)
            timeout: Command timeout in seconds (optional, uses instance timeout if not provided)
        
        Returns:
            CommandResult containing the execution result
        """
        start_time = time.time()
        timeout = timeout or self.timeout
        
        logger.debug(f"Executing command: {command}")
        
        try:
            # Use asyncio.create_subprocess_exec for better control
            process = await asyncio.create_subprocess_exec(
                *shlex.split(command),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=self.env
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                raise TimeoutError(f"Command timed out after {timeout} seconds")
            
            execution_time = time.time() - start_time
            stdout_str = stdout.decode('utf-8', errors='ignore')
            stderr_str = stderr.decode('utf-8', errors='ignore')
            
            result = CommandResult(
                success=process.returncode == 0,
                stdout=stdout_str,
                stderr=stderr_str,
                return_code=process.returncode,
                command=command,
                execution_time=execution_time
            )
            
            if result.success:
                logger.debug(f"Command succeeded: {command}")
            else:
                logger.warning(f"Command failed: {command}, stderr: {stderr_str}")
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Error executing command {command}: {e}")
            return CommandResult(
                success=False,
                stdout="",
                stderr=str(e),
                return_code=-1,
                command=command,
                execution_time=execution_time
            )
    
    def _parse_json_output(self, output: str) -> Union[Dict[str, Any], List[Any], str]:
        """Parse JSON output from OpenStack CLI commands."""
        if not output.strip():
            return {}
        
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            # If not valid JSON, return as string
            return output.strip()
    
    # Image Management (Glance)
    
    async def list_images(self, **kwargs) -> CommandResult:
        """List available images."""
        command = self.commands.list_images(**kwargs)
        # Ensure JSON output format
        if "-f json" not in command:
            command = command.replace("openstack image list", "openstack image list -f json")
        return await self.execute_command(command)
    
    async def show_image(self, image_id: str) -> CommandResult:
        """Show image details."""
        command = self.commands.show_image(image_id)
        return await self.execute_command(command)
    
    async def create_image(self, name: str, file_path: str, **kwargs) -> CommandResult:
        """Create a new image."""
        command = self.commands.create_image(name, file_path, **kwargs)
        return await self.execute_command(command)
    
    async def delete_image(self, image_id: str) -> CommandResult:
        """Delete an image."""
        command = self.commands.delete_image(image_id)
        return await self.execute_command(command)
    
    # Network Management (Neutron)
    
    async def list_networks(self, **kwargs) -> CommandResult:
        """List available networks."""
        command = self.commands.list_networks(**kwargs)
        # Ensure JSON output format
        if "-f json" not in command:
            command = command.replace("openstack network list", "openstack network list -f json")
        return await self.execute_command(command)
    
    async def show_network(self, network_id: str) -> CommandResult:
        """Show network details."""
        command = self.commands.show_network(network_id)
        return await self.execute_command(command)
    
    async def create_network(self, name: str, **kwargs) -> CommandResult:
        """Create a new network."""
        command = self.commands.create_network(name, **kwargs)
        return await self.execute_command(command)
    
    async def delete_network(self, network_id: str) -> CommandResult:
        """Delete a network."""
        command = self.commands.delete_network(network_id)
        return await self.execute_command(command)
    
    async def list_subnets(self, **kwargs) -> CommandResult:
        """List available subnets."""
        command = self.commands.list_subnets(**kwargs)
        # Ensure JSON output format
        if "-f json" not in command:
            command = command.replace("openstack subnet list", "openstack subnet list -f json")
        return await self.execute_command(command)
    
    async def create_subnet(self, name: str, network_id: str, subnet_range: str, **kwargs) -> CommandResult:
        """Create a new subnet."""
        command = self.commands.create_subnet(name, network_id, subnet_range, **kwargs)
        return await self.execute_command(command)
    
    # Compute Management (Nova)
    
    async def list_servers(self, **kwargs) -> CommandResult:
        """List available servers."""
        command = self.commands.list_servers(**kwargs)
        return await self.execute_command(command)
    
    async def show_server(self, server_id: str) -> CommandResult:
        """Show server details."""
        command = self.commands.show_server(server_id)
        return await self.execute_command(command)
    
    async def create_server(self, **kwargs) -> CommandResult:
        """Create a new server."""
        name = kwargs.pop('name', None)
        image_id = kwargs.pop('image_id', None)
        flavor_id = kwargs.pop('flavor_id', None)
        network_id = kwargs.pop('network_id', None)
        
        if not name or not image_id or not flavor_id or not network_id:
            raise ValueError("name, image_id, flavor_id, and network_id are required")
        
        command = self.commands.create_server(name, image_id, flavor_id, network_id, **kwargs)
        return await self.execute_command(command)
    
    async def delete_server(self, server_id: str, **kwargs) -> CommandResult:
        """Delete a server."""
        command = self.commands.delete_server(server_id, **kwargs)
        return await self.execute_command(command)
    
    async def list_flavors(self, **kwargs) -> CommandResult:
        """List available flavors."""
        command = self.commands.list_flavors(**kwargs)
        return await self.execute_command(command)
    
    async def show_flavor(self, flavor_id: str) -> CommandResult:
        """Show flavor details."""
        command = self.commands.show_flavor(flavor_id)
        return await self.execute_command(command)
    
    # Security Groups
    
    async def list_security_groups(self, **kwargs) -> CommandResult:
        """List available security groups."""
        command = self.commands.list_security_groups(**kwargs)
        return await self.execute_command(command)
    
    async def create_security_group(self, name: str, description: str = "") -> CommandResult:
        """Create a new security group."""
        command = self.commands.create_security_group(name, description)
        return await self.execute_command(command)
    
    async def delete_security_group(self, security_group_id: str) -> CommandResult:
        """Delete a security group."""
        command = self.commands.delete_security_group(security_group_id)
        return await self.execute_command(command)
    
    async def add_security_group_rule(self, security_group_id: str, 
                                    protocol: str, port_range: str,
                                    remote_ip: str = "0.0.0.0/0") -> CommandResult:
        """Add a rule to a security group."""
        command = self.commands.add_security_group_rule(
            security_group_id, protocol, port_range, remote_ip
        )
        return await self.execute_command(command)
    
    # Floating IPs
    
    async def list_floating_ips(self, **kwargs) -> CommandResult:
        """List available floating IPs."""
        command = self.commands.list_floating_ips(**kwargs)
        return await self.execute_command(command)
    
    async def create_floating_ip(self, network_id: Optional[str] = None) -> CommandResult:
        """Create a new floating IP."""
        command = self.commands.create_floating_ip(network_id)
        return await self.execute_command(command)
    
    async def delete_floating_ip(self, floating_ip_id: str) -> CommandResult:
        """Delete a floating IP."""
        command = self.commands.delete_floating_ip(floating_ip_id)
        return await self.execute_command(command)
    
    async def associate_floating_ip(self, server_id: str, floating_ip: str) -> CommandResult:
        """Associate a floating IP with a server."""
        command = self.commands.associate_floating_ip(server_id, floating_ip)
        return await self.execute_command(command)
    
    async def disassociate_floating_ip(self, server_id: str, floating_ip: str) -> CommandResult:
        """Disassociate a floating IP from a server."""
        command = self.commands.disassociate_floating_ip(server_id, floating_ip)
        return await self.execute_command(command)
    
    # Heat Orchestration
    
    async def list_stacks(self, **kwargs) -> CommandResult:
        """List available stacks."""
        command = self.commands.list_stacks(**kwargs)
        return await self.execute_command(command)
    
    async def show_stack(self, stack_id: str) -> CommandResult:
        """Show stack details."""
        command = self.commands.show_stack(stack_id)
        return await self.execute_command(command)
    
    async def create_stack(self, name: str, template_file: str, **kwargs) -> CommandResult:
        """Create a new stack."""
        command = self.commands.create_stack(name, template_file, **kwargs)
        return await self.execute_command(command)
    
    async def delete_stack(self, stack_id: str) -> CommandResult:
        """Delete a stack."""
        command = self.commands.delete_stack(stack_id)
        return await self.execute_command(command)
    
    async def update_stack(self, stack_id: str, template_file: str, **kwargs) -> CommandResult:
        """Update an existing stack."""
        command = self.commands.update_stack(stack_id, template_file, **kwargs)
        return await self.execute_command(command)
    
    # Utility methods
    
    async def validate_command(self, command: str) -> bool:
        """Validate if a command is valid OpenStack CLI command."""
        try:
            result = await self.execute_command(f"{command} --help", parse_json=False)
            return result.success
        except:
            return False
    
    async def get_openstack_version(self) -> CommandResult:
        """Get OpenStack client version."""
        command = "openstack --version"
        return await self.execute_command(command, parse_json=False)
    
    async def check_authentication(self) -> CommandResult:
        """Check if authentication is working."""
        command = "openstack token issue"
        return await self.execute_command(command)