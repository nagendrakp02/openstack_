"""
OpenStack Commands for Multi-Agent Framework

This module provides standardized OpenStack CLI command generation
for various OpenStack services and operations.
"""

from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass


@dataclass
class OpenStackCommands:
    """OpenStack CLI command generator."""
    
    def _build_command(self, base_command: str, **kwargs) -> str:
        """Build a command with optional arguments."""
        cmd = [base_command]
        
        for key, value in kwargs.items():
            if value is not None:
                if isinstance(value, bool):
                    if value:
                        cmd.append(f"--{key}")
                elif isinstance(value, list):
                    for item in value:
                        cmd.extend([f"--{key}", str(item)])
                else:
                    cmd.extend([f"--{key}", str(value)])
        
        return " ".join(cmd)
    
    # Image Management (Glance)
    
    def list_images(self, **kwargs) -> str:
        """Generate command to list images."""
        return self._build_command("openstack image list", **kwargs)
    
    def show_image(self, image_id: str) -> str:
        """Generate command to show image details."""
        return f"openstack image show {image_id}"
    
    def create_image(self, name: str, file_path: str, **kwargs) -> str:
        """Generate command to create an image."""
        cmd = f"openstack image create --file {file_path} --disk-format qcow2 --container-format bare"
        if "public" in kwargs:
            cmd += " --public" if kwargs["public"] else " --private"
        if "protected" in kwargs:
            cmd += " --protected" if kwargs["protected"] else " --unprotected"
        return self._build_command(cmd, **{"name": name, **kwargs})
    
    def delete_image(self, image_id: str) -> str:
        """Generate command to delete an image."""
        return f"openstack image delete {image_id}"
    
    # Network Management (Neutron)
    
    def list_networks(self, **kwargs) -> str:
        """Generate command to list networks."""
        return self._build_command("openstack network list", **kwargs)
    
    def show_network(self, network_id: str) -> str:
        """Generate command to show network details."""
        return f"openstack network show {network_id}"
    
    def create_network(self, name: str, **kwargs) -> str:
        """Generate command to create a network."""
        cmd = f"openstack network create {name}"
        return self._build_command(cmd, **kwargs)
    
    def delete_network(self, network_id: str) -> str:
        """Generate command to delete a network."""
        return f"openstack network delete {network_id}"
    
    def list_subnets(self, **kwargs) -> str:
        """Generate command to list subnets."""
        return self._build_command("openstack subnet list", **kwargs)
    
    def show_subnet(self, subnet_id: str) -> str:
        """Generate command to show subnet details."""
        return f"openstack subnet show {subnet_id}"
    
    def create_subnet(self, name: str, network_id: str, subnet_range: str, **kwargs) -> str:
        """Generate command to create a subnet."""
        cmd = f"openstack subnet create --network {network_id} --subnet-range {subnet_range} {name}"
        return self._build_command(cmd, **kwargs)
    
    def delete_subnet(self, subnet_id: str) -> str:
        """Generate command to delete a subnet."""
        return f"openstack subnet delete {subnet_id}"
    
    # Compute Management (Nova)
    
    def list_servers(self, **kwargs) -> str:
        """Generate command to list servers."""
        return self._build_command("openstack server list", **kwargs)
    
    def show_server(self, server_id: str) -> str:
        """Generate command to show server details."""
        return f"openstack server show {server_id}"
    
    def create_server(self, name: str, image_id: str, flavor_id: str, network_id: str, **kwargs) -> str:
        """Generate command to create a server."""
        cmd = f"openstack server create --image {image_id} --flavor {flavor_id} --network {network_id} --wait {name}"
        return self._build_command(cmd, **kwargs)
    
    def delete_server(self, server_id: str, **kwargs) -> str:
        """Generate command to delete a server."""
        cmd = f"openstack server delete {server_id}"
        return self._build_command(cmd, **kwargs)
    
    def list_flavors(self, **kwargs) -> str:
        """Generate command to list flavors."""
        return self._build_command("openstack flavor list", **kwargs)
    
    def show_flavor(self, flavor_id: str) -> str:
        """Generate command to show flavor details."""
        return f"openstack flavor show {flavor_id}"
    
    def create_flavor(self, name: str, ram: int, vcpus: int, disk: int, **kwargs) -> str:
        """Generate command to create a flavor."""
        cmd = f"openstack flavor create --ram {ram} --vcpus {vcpus} --disk {disk} {name}"
        return self._build_command(cmd, **kwargs)
    
    def delete_flavor(self, flavor_id: str) -> str:
        """Generate command to delete a flavor."""
        return f"openstack flavor delete {flavor_id}"
    
    # Security Groups
    
    def list_security_groups(self, **kwargs) -> str:
        """Generate command to list security groups."""
        return self._build_command("openstack security group list", **kwargs)
    
    def show_security_group(self, security_group_id: str) -> str:
        """Generate command to show security group details."""
        return f"openstack security group show {security_group_id}"
    
    def create_security_group(self, name: str, description: str = "") -> str:
        """Generate command to create a security group."""
        cmd = f"openstack security group create {name}"
        if description:
            cmd += f" --description '{description}'"
        return cmd
    
    def delete_security_group(self, security_group_id: str) -> str:
        """Generate command to delete a security group."""
        return f"openstack security group delete {security_group_id}"
    
    def add_security_group_rule(self, security_group_id: str, 
                               protocol: str, port_range: str,
                               remote_ip: str = "0.0.0.0/0") -> str:
        """Generate command to add a security group rule."""
        cmd = f"openstack security group rule create --protocol {protocol} --dst-port {port_range} --remote-ip {remote_ip} {security_group_id}"
        return cmd
    
    def delete_security_group_rule(self, rule_id: str) -> str:
        """Generate command to delete a security group rule."""
        return f"openstack security group rule delete {rule_id}"
    
    # Floating IPs
    
    def list_floating_ips(self, **kwargs) -> str:
        """Generate command to list floating IPs."""
        return self._build_command("openstack floating ip list", **kwargs)
    
    def show_floating_ip(self, floating_ip_id: str) -> str:
        """Generate command to show floating IP details."""
        return f"openstack floating ip show {floating_ip_id}"
    
    def create_floating_ip(self, network_id: Optional[str] = None) -> str:
        """Generate command to create a floating IP."""
        cmd = "openstack floating ip create"
        if network_id:
            cmd += f" {network_id}"
        return cmd
    
    def delete_floating_ip(self, floating_ip_id: str) -> str:
        """Generate command to delete a floating IP."""
        return f"openstack floating ip delete {floating_ip_id}"
    
    def associate_floating_ip(self, server_id: str, floating_ip: str) -> str:
        """Generate command to associate a floating IP with a server."""
        return f"openstack server add floating ip {server_id} {floating_ip}"
    
    def disassociate_floating_ip(self, server_id: str, floating_ip: str) -> str:
        """Generate command to disassociate a floating IP from a server."""
        return f"openstack server remove floating ip {server_id} {floating_ip}"
    
    # Key Pairs
    
    def list_keypairs(self, **kwargs) -> str:
        """Generate command to list key pairs."""
        return self._build_command("openstack keypair list", **kwargs)
    
    def show_keypair(self, keypair_name: str) -> str:
        """Generate command to show key pair details."""
        return f"openstack keypair show {keypair_name}"
    
    def create_keypair(self, name: str, public_key: Optional[str] = None) -> str:
        """Generate command to create a key pair."""
        cmd = f"openstack keypair create {name}"
        if public_key:
            cmd += f" --public-key {public_key}"
        return cmd
    
    def delete_keypair(self, keypair_name: str) -> str:
        """Generate command to delete a key pair."""
        return f"openstack keypair delete {keypair_name}"
    
    # Heat Orchestration
    
    def list_stacks(self, **kwargs) -> str:
        """Generate command to list stacks."""
        return self._build_command("openstack stack list", **kwargs)
    
    def show_stack(self, stack_id: str) -> str:
        """Generate command to show stack details."""
        return f"openstack stack show {stack_id}"
    
    def create_stack(self, name: str, template_file: str, **kwargs) -> str:
        """Generate command to create a stack."""
        cmd = f"openstack stack create --template {template_file} {name}"
        return self._build_command(cmd, **kwargs)
    
    def delete_stack(self, stack_id: str) -> str:
        """Generate command to delete a stack."""
        return f"openstack stack delete {stack_id}"
    
    def update_stack(self, stack_id: str, template_file: str, **kwargs) -> str:
        """Generate command to update a stack."""
        cmd = f"openstack stack update --template {template_file} {stack_id}"
        return self._build_command(cmd, **kwargs)
    
    def show_stack_resources(self, stack_id: str, **kwargs) -> str:
        """Generate command to show stack resources."""
        return self._build_command(f"openstack stack resource list {stack_id}", **kwargs)
    
    # Volume Management (Cinder)
    
    def list_volumes(self, **kwargs) -> str:
        """Generate command to list volumes."""
        return self._build_command("openstack volume list", **kwargs)
    
    def show_volume(self, volume_id: str) -> str:
        """Generate command to show volume details."""
        return f"openstack volume show {volume_id}"
    
    def create_volume(self, name: str, size: int, **kwargs) -> str:
        """Generate command to create a volume."""
        cmd = f"openstack volume create --size {size} {name}"
        return self._build_command(cmd, **kwargs)
    
    def delete_volume(self, volume_id: str) -> str:
        """Generate command to delete a volume."""
        return f"openstack volume delete {volume_id}"
    
    def attach_volume(self, server_id: str, volume_id: str, device: Optional[str] = None) -> str:
        """Generate command to attach a volume to a server."""
        cmd = f"openstack server add volume {server_id} {volume_id}"
        if device:
            cmd += f" --device {device}"
        return cmd
    
    def detach_volume(self, server_id: str, volume_id: str) -> str:
        """Generate command to detach a volume from a server."""
        return f"openstack server remove volume {server_id} {volume_id}"
    
    # Project and User Management
    
    def list_projects(self, **kwargs) -> str:
        """Generate command to list projects."""
        return self._build_command("openstack project list", **kwargs)
    
    def show_project(self, project_id: str) -> str:
        """Generate command to show project details."""
        return f"openstack project show {project_id}"
    
    def list_users(self, **kwargs) -> str:
        """Generate command to list users."""
        return self._build_command("openstack user list", **kwargs)
    
    def show_user(self, user_id: str) -> str:
        """Generate command to show user details."""
        return f"openstack user show {user_id}"
    
    # Common utility commands
    
    def get_quotas(self, project_id: Optional[str] = None) -> str:
        """Generate command to get quotas."""
        cmd = "openstack quota show"
        if project_id:
            cmd += f" {project_id}"
        return cmd
    
    def set_quota(self, project_id: str, resource: str, value: int) -> str:
        """Generate command to set a quota."""
        return f"openstack quota set --{resource} {value} {project_id}"
    
    def list_availability_zones(self) -> str:
        """Generate command to list availability zones."""
        return "openstack availability zone list"
    
    def list_services(self) -> str:
        """Generate command to list services."""
        return "openstack service list"
    
    def list_endpoints(self) -> str:
        """Generate command to list endpoints."""
        return "openstack endpoint list"
    
    # Server actions
    
    def start_server(self, server_id: str) -> str:
        """Generate command to start a server."""
        return f"openstack server start {server_id}"
    
    def stop_server(self, server_id: str) -> str:
        """Generate command to stop a server."""
        return f"openstack server stop {server_id}"
    
    def restart_server(self, server_id: str) -> str:
        """Generate command to restart a server."""
        return f"openstack server reboot {server_id}"
    
    def pause_server(self, server_id: str) -> str:
        """Generate command to pause a server."""
        return f"openstack server pause {server_id}"
    
    def unpause_server(self, server_id: str) -> str:
        """Generate command to unpause a server."""
        return f"openstack server unpause {server_id}"
    
    def suspend_server(self, server_id: str) -> str:
        """Generate command to suspend a server."""
        return f"openstack server suspend {server_id}"
    
    def resume_server(self, server_id: str) -> str:
        """Generate command to resume a server."""
        return f"openstack server resume {server_id}"
    
    # Image actions
    
    def set_image_property(self, image_id: str, property_name: str, value: str) -> str:
        """Generate command to set an image property."""
        return f"openstack image set --property {property_name}={value} {image_id}"
    
    def unset_image_property(self, image_id: str, property_name: str) -> str:
        """Generate command to unset an image property."""
        return f"openstack image unset --property {property_name} {image_id}"
    
    # Network actions
    
    def set_network_property(self, network_id: str, property_name: str, value: str) -> str:
        """Generate command to set a network property."""
        return f"openstack network set --{property_name} {value} {network_id}"
    
    def unset_network_property(self, network_id: str, property_name: str) -> str:
        """Generate command to unset a network property."""
        return f"openstack network unset --{property_name} {network_id}"
    
    # Server metadata
    
    def set_server_metadata(self, server_id: str, metadata: Dict[str, str]) -> str:
        """Generate command to set server metadata."""
        cmd = f"openstack server set"
        for key, value in metadata.items():
            cmd += f" --property {key}={value}"
        cmd += f" {server_id}"
        return cmd
    
    def unset_server_metadata(self, server_id: str, metadata_keys: List[str]) -> str:
        """Generate command to unset server metadata."""
        cmd = f"openstack server unset"
        for key in metadata_keys:
            cmd += f" --property {key}"
        cmd += f" {server_id}"
        return cmd