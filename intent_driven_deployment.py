#!/usr/bin/env python3
"""
Intent-Driven OpenStack Deployment System

This module provides a natural language interface for deploying infrastructure
on OpenStack. Users can provide natural language prompts describing their
infrastructure requirements, and the system will automatically interpret
the intent and deploy the requested resources.
"""

import asyncio
import re
import json
import logging
import argparse
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path

from main import MultiAgentFramework
from utils.logger import setup_logging, get_logger
from agents.orchestrator import OrchestratorAgent
from agents.glance_agent import ImageRequest
from agents.neutron_agent import NetworkRequest
from agents.nova_agent import ComputeRequest

logger = get_logger(__name__)


class IntentExtractor:
    """Extract deployment parameters from natural language prompts."""
    
    def __init__(self):
        # Common image patterns
        self.image_patterns = {
            'ubuntu': r'ubuntu|Ubuntu|UBUNTU',
            'centos': r'centos|CentOS|CENTOS',
            'fedora': r'fedora|Fedora|FEDORA',
            'debian': r'debian|Debian|DEBIAN',
            'cirros': r'cirros|CirrOS|CIRROS',
            'windows': r'windows|Windows|WINDOWS'
        }
        
        # Common flavor patterns
        self.flavor_patterns = {
            'tiny': r'm1\.tiny|m1\.t1|tiny',
            'small': r'm1\.small|m1\.s1|small',
            'medium': r'm1\.medium|m1\.m1|medium',
            'large': r'm1\.large|m1\.l1|large',
            'xlarge': r'm1\.xlarge|m1\.xl1|xlarge'
        }
        
        # Common network patterns
        self.network_patterns = {
            'private': r'private|Private|PRIVATE',
            'public': r'public|Public|PUBLIC',
            'management': r'management|Management|MANAGEMENT'
        }
    
    def extract_parameters(self, prompt: str) -> Dict[str, Any]:
        """
        Extract deployment parameters from natural language prompt.
        
        Args:
            prompt: Natural language deployment request
            
        Returns:
            Dictionary of extracted parameters
        """
        prompt_lower = prompt.lower()
        
        # Extract VM count
        vm_count = self._extract_vm_count(prompt_lower)
        
        # Extract VM name
        vm_name = self._extract_vm_name(prompt_lower)
        
        # Extract image
        image = self._extract_image(prompt_lower)
        
        # Extract flavor
        flavor = self._extract_flavor(prompt_lower)
        
        # Extract network
        network = self._extract_network(prompt_lower)
        
        # Extract subnet
        subnet = self._extract_subnet(prompt_lower)
        
        # Extract floating IP requirement
        floating_ip = self._extract_floating_ip(prompt_lower)
        
        # Extract security group
        security_group = self._extract_security_group(prompt_lower)
        
        # Extract region
        region = self._extract_region(prompt_lower)
        
        parameters = {
            'vm_count': vm_count,
            'vm_name': vm_name,
            'image': image,
            'flavor': flavor,
            'network': network,
            'subnet': subnet,
            'floating_ip': floating_ip,
            'security_group': security_group,
            'region': region,
            'original_prompt': prompt
        }
        
        logger.info(f"Extracted parameters: {parameters}")
        return parameters
    
    def _extract_vm_count(self, prompt: str) -> int:
        """Extract number of VMs to deploy."""
        # Check for digits first
        digits = re.findall(r'\d+', prompt)
        if digits:
            return int(digits[0])
        
        # Look for explicit number words
        number_words = {
            'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10
        }
        
        # Check for number words
        for word, count in number_words.items():
            if word in prompt:
                return count
        
        # Default to 1 (most common case)
        return 1
    
    def _extract_vm_name(self, prompt: str) -> Optional[str]:
        """Extract VM name from prompt."""
        # Look for patterns like "named X", "called X", "X server"
        patterns = [
            r'named\s+(\w+)',
            r'called\s+(\w+)',
            r'(\w+)\s+server',
            r'(\w+)\s+vm',
            r'(\w+)\s+machine'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, prompt)
            if match:
                return match.group(1)
        
        # Generate default name based on context
        if 'ubuntu' in prompt:
            return 'ubuntu-vm'
        elif 'centos' in prompt:
            return 'centos-vm'
        elif 'fedora' in prompt:
            return 'fedora-vm'
        else:
            return 'test-vm'
    
    def _extract_image(self, prompt: str) -> Optional[str]:
        """Extract image name from prompt."""
        for image_type, pattern in self.image_patterns.items():
            if re.search(pattern, prompt):
                return image_type
        
        # Look for specific image names
        image_names = re.findall(r'["\']([^"\']+)["\']', prompt)
        if image_names:
            return image_names[0]
        
        return None
    
    def _extract_flavor(self, prompt: str) -> Optional[str]:
        """Extract flavor from prompt."""
        # Flavor mapping for OpenStack compatibility
        flavor_map = {
            'tiny': 'm1.tiny',
            'small': 'm1.small',
            'medium': 'm1.medium',
            'large': 'm1.large',
            'xlarge': 'm1.xlarge'
        }
        
        # Check for mapped flavors
        for flavor_type, pattern in self.flavor_patterns.items():
            if re.search(pattern, prompt):
                return flavor_map.get(flavor_type, flavor_type)
        
        # Look for specific flavor names
        flavor_names = re.findall(r'flavor\s+(\w+)', prompt)
        if flavor_names:
            flavor = flavor_names[0]
            # Map common short forms to full OpenStack names
            return flavor_map.get(flavor, flavor)
        
        return None
    
    def _extract_network(self, prompt: str) -> Optional[str]:
        """Extract network name from prompt."""
        # Look for "network named X" pattern
        named_match = re.search(r'network named (\w+)', prompt)
        if named_match:
            return named_match.group(1)
        
        # Look for "network called X" pattern
        called_match = re.search(r'network called (\w+)', prompt)
        if called_match:
            return called_match.group(1)
        
        # Look for specific network names
        network_names = re.findall(r'network\s+(\w+)', prompt)
        if network_names:
            return network_names[0]
        
        # Look for network types
        for network_type, pattern in self.network_patterns.items():
            if re.search(pattern, prompt):
                return network_type  # Use the network type directly, not with -net suffix
        
        return 'private'
    
    def _extract_subnet(self, prompt: str) -> Optional[str]:
        """Extract subnet CIDR from prompt."""
        # Look for CIDR notation
        cidr_pattern = r'\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d{1,2})\b'
        matches = re.findall(cidr_pattern, prompt)
        if matches:
            return matches[0]
        
        # Default subnet
        return '192.168.100.0/24'
    
    def _extract_floating_ip(self, prompt: str) -> bool:
        """Extract floating IP requirement from prompt."""
        floating_ip_keywords = [
            'floating ip', 'public ip', 'external ip', 'assign ip',
            'floating-ip', 'public-ip', 'external-ip'
        ]
        
        for keyword in floating_ip_keywords:
            if keyword in prompt:
                return True
        
        return False
    
    def _extract_security_group(self, prompt: str) -> Optional[str]:
        """Extract security group from prompt."""
        # Look for specific security group names
        sg_names = re.findall(r'security\s+group\s+(\w+)', prompt)
        if sg_names:
            return sg_names[0]
        
        # Default security group
        return 'default'
    
    def _extract_region(self, prompt: str) -> Optional[str]:
        """Extract region from prompt."""
        # Look for specific region names
        region_names = re.findall(r'region\s+(\w+)', prompt)
        if region_names:
            return region_names[0]
        
        return None


class IntentDrivenOrchestrator:
    """Orchestrates intent-driven infrastructure deployment."""
    
    def __init__(self, framework: MultiAgentFramework):
        """
        Initialize intent-driven orchestrator.
        
        Args:
            framework: Multi-Agent Framework instance
        """
        self.framework = framework
        self.intent_extractor = IntentExtractor()
        self.logger = logger
    
    async def deploy_from_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        Deploy infrastructure from natural language prompt.
        
        Args:
            prompt: Natural language deployment request
            
        Returns:
            Deployment results
        """
        self.logger.info(f"Processing deployment prompt: {prompt}")
        
        # Extract parameters from prompt
        parameters = self.intent_extractor.extract_parameters(prompt)
        
        # Store parameters in MCP context
        await self.framework.context_server.context_manager.update_shared_state(
            'deployment_parameters', parameters
        )
        
        self.logger.info("Starting intent-driven deployment workflow...")
        
        try:
            # Step 1: Image Discovery and Validation
            image_result = await self._discover_and_validate_image(parameters)
            if not image_result['success']:
                return {
                    'success': False,
                    'error': f"Image validation failed: {image_result['error']}",
                    'parameters': parameters
                }
            
            # Step 2: Network Setup
            network_result = await self._setup_network(parameters)
            if not network_result['success']:
                return {
                    'success': False,
                    'error': f"Network setup failed: {network_result['error']}",
                    'parameters': parameters
                }
            
            # Step 3: VM Deployment
            vm_result = await self._deploy_vms(parameters, image_result['image_id'], network_result['network_id'])
            
            # Compile results
            deployment_result = {
                'success': vm_result['success'],
                'parameters': parameters,
                'image_result': image_result,
                'network_result': network_result,
                'vm_result': vm_result,
                'summary': {
                    'vm_count_requested': parameters['vm_count'],
                    'vm_count_deployed': len(vm_result.get('deployed_vms', [])),
                    'network_created': network_result['network_created'],
                    'floating_ip_assigned': parameters['floating_ip']
                }
            }
            
            self.logger.info(f"Deployment completed: {deployment_result}")
            return deployment_result
            
        except Exception as e:
            self.logger.error(f"Deployment failed with exception: {e}")
            return {
                'success': False,
                'error': str(e),
                'parameters': parameters
            }
    
    async def _discover_and_validate_image(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Discover and validate the requested image."""
        self.logger.info("Step 1: Discovering and validating image...")
        
        glance = self.framework.get_agent("glance")
        if not glance:
            return {'success': False, 'error': 'Glance agent not available'}
        
        # List available images
        images_result = await glance.handle_request(ImageRequest(
            action="list_images",
            parameters={},
            request_id="intent_image_discovery"
        ))
        
        if not images_result.success:
            return {'success': False, 'error': f"Failed to list images: {images_result.error}"}
        
        # Handle image data - the OpenStack CLI might return different formats
        available_images = []
        if images_result.data:
            if isinstance(images_result.data, list):
                available_images = images_result.data
            elif isinstance(images_result.data, dict):
                # Handle single image or different format
                available_images = [images_result.data]
            else:
                # Try to parse as string or other format
                self.logger.warning(f"Unexpected image data format: {type(images_result.data)}")
                available_images = []
        
        # Find matching image
        requested_image = parameters.get('image')
        if not requested_image:
            # Use first available image as default
            if available_images:
                matching_image = available_images[0]
                self.logger.info(f"No specific image requested, using default: {matching_image.get('Name', matching_image.get('name', 'Unknown'))}")
                image_id = matching_image.get('ID', matching_image.get('id', ''))
                image_name = matching_image.get('Name', matching_image.get('name', ''))
            else:
                self.logger.warning("No images available, using default cirros image")
                image_id = 'cirros-0.5.2-x86_64-disk'
                image_name = 'cirros-0.5.2-x86_64-disk'
        else:
            # Find matching image
            matching_image = None
            for img in available_images:
                img_name = img.get('Name', img.get('name', '')).lower()
                if requested_image.lower() in img_name:
                    matching_image = img
                    break
            
            if not matching_image:
                # Try partial matching
                for img in available_images:
                    img_name = img.get('Name', img.get('name', '')).lower()
                    if any(keyword in img_name for keyword in [requested_image.lower()]):
                        matching_image = img
                        break
            
            if not matching_image:
                if available_images:
                    self.logger.warning(f"Requested image '{requested_image}' not found. Using default image instead.")
                    matching_image = available_images[0]
                    image_id = matching_image.get('ID', matching_image.get('id', ''))
                    image_name = matching_image.get('Name', matching_image.get('name', ''))
                else:
                    self.logger.warning(f"No images found for '{requested_image}', using default")
                    image_id = 'cirros-0.5.2-x86_64-disk'
                    image_name = 'cirros-0.5.2-x86_64-disk'
        
        self.logger.info(f"Selected image: {image_name} (ID: {image_id})")
        
        return {
            'success': True,
            'image_id': image_id,
            'image_name': image_name,
            'image_details': {'Name': image_name, 'ID': image_id}
        }
    
    async def _setup_network(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Setup network infrastructure."""
        self.logger.info("Step 2: Setting up network infrastructure...")
        
        neutron = self.framework.get_agent("neutron")
        if not neutron:
            return {'success': False, 'error': 'Neutron agent not available'}
        
        network_name = parameters.get('network', 'private-net')
        subnet_cidr = parameters.get('subnet', '192.168.100.0/24')
        
        # Check if network already exists
        networks_result = await neutron.handle_request(NetworkRequest(
            action="list_networks",
            parameters={},
            request_id="intent_network_check"
        ))
        
        if not networks_result.success:
            return {'success': False, 'error': f"Failed to list networks: {networks_result.error}"}
        
        existing_networks = networks_result.data if isinstance(networks_result.data, list) else []
        existing_network = None
        
        for net in existing_networks:
            if net.get('Name', net.get('name', '')) == network_name:
                existing_network = net
                break
        
        if existing_network:
            self.logger.info(f"Using existing network: {network_name}")
            network_id = existing_network.get('ID', existing_network.get('id', ''))
            network_created = False
        else:
            # Create new network
            self.logger.info(f"Creating new network: {network_name}")
            create_result = await neutron.handle_request(NetworkRequest(
                action="create_network",
                parameters={"name": network_name},
                request_id="intent_network_create"
            ))
            
            if not create_result.success:
                return {'success': False, 'error': f"Failed to create network: {create_result.error}"}
            
            network_id = create_result.data.get('ID', create_result.data.get('id', ''))
            network_created = True
            self.logger.info(f"Created network: {network_name} (ID: {network_id})")
            
            # If network creation failed to return ID, use network name as fallback
            if not network_id:
                network_id = network_name
                self.logger.warning(f"Network creation returned empty ID, using name as fallback: {network_id}")
        
        # Check if subnet exists for this network
        subnets_result = await neutron.handle_request(NetworkRequest(
            action="list_subnets",
            parameters={},
            request_id="intent_subnet_check"
        ))
        
        if not subnets_result.success:
            return {'success': False, 'error': f"Failed to list subnets: {subnets_result.error}"}
        
        existing_subnets = subnets_result.data if isinstance(subnets_result.data, list) else []
        existing_subnet = None
        
        # Look for existing subnet on this network
        for subnet in existing_subnets:
            # Check if subnet belongs to this network (by ID or name)
            subnet_network_id = subnet.get('Network', '')
            subnet_network_name = subnet.get('Network Name', '')
            
            if (subnet_network_id == network_id or 
                subnet_network_name == network_name or
                subnet_network_name == network_name):
                existing_subnet = subnet
                break
        
        if existing_subnet:
            self.logger.info(f"Using existing subnet: {existing_subnet.get('Name', existing_subnet.get('name', 'Unknown'))}")
            subnet_id = existing_subnet.get('ID', existing_subnet.get('id', ''))
            subnet_name = existing_subnet.get('Name', existing_subnet.get('name', ''))
        else:
            # Create subnet only if none exists
            self.logger.info(f"Creating subnet: {subnet_cidr} for network {network_name}")
            subnet_name = f"{network_name}-subnet"
            
            create_subnet_result = await neutron.handle_request(NetworkRequest(
                action="create_subnet",
                parameters={
                    "name": subnet_name,
                    "network_id": network_id,
                    "subnet_range": subnet_cidr
                },
                request_id="intent_subnet_create"
            ))
            
            if not create_subnet_result.success:
                return {'success': False, 'error': f"Failed to create subnet: {create_subnet_result.error}"}
            
            self.logger.info(f"Created subnet: {subnet_name}")
            subnet_id = create_subnet_result.data.get('ID', create_subnet_result.data.get('id', ''))
        
        # Handle floating IP if requested
        floating_ip_info = None
        if parameters.get('floating_ip', False):
            self.logger.info("Setting up floating IP...")
            # This would typically involve creating a router and external network
            # For simplicity, we'll note the requirement
            floating_ip_info = {'required': True, 'assigned': False}
        
        return {
            'success': True,
            'network_id': network_id,
            'network_name': network_name,
            'network_created': network_created,
            'subnet_cidr': subnet_cidr,
            'subnet_id': subnet_id,
            'subnet_name': subnet_name,
            'floating_ip': floating_ip_info
        }
    
    async def _deploy_vms(self, parameters: Dict[str, Any], image_id: str, network_id: str) -> Dict[str, Any]:
        """Deploy virtual machines."""
        self.logger.info("Step 3: Deploying virtual machines...")
        
        nova = self.framework.get_agent("nova")
        if not nova:
            return {'success': False, 'error': 'Nova agent not available'}
        
        vm_count = parameters.get('vm_count', 1)
        vm_name_base = parameters.get('vm_name', 'test-vm')
        flavor = parameters.get('flavor', 'm1.tiny')
        
        deployed_vms = []
        
        for i in range(vm_count):
            # Generate unique VM name
            if vm_count == 1:
                vm_name = vm_name_base
            else:
                vm_name = f"{vm_name_base}-{i+1}"
            
            self.logger.info(f"Deploying VM {i+1}/{vm_count}: {vm_name}")
            
            # Create server
            create_result = await nova.handle_request(ComputeRequest(
                action="create_server",
                parameters={
                    "name": vm_name,
                    "image_id": image_id,
                    "flavor_id": flavor,
                    "network_id": network_id
                },
                request_id=f"intent_vm_create_{i+1}"
            ))
            
            if create_result.success:
                deployed_vms.append({
                    'name': vm_name,
                    'status': 'created',
                    'details': create_result.data
                })
                self.logger.info(f"Successfully deployed VM: {vm_name}")
            else:
                self.logger.error(f"Failed to deploy VM {vm_name}: {create_result.error}")
                # Continue with other VMs even if one fails
        
        return {
            'success': len(deployed_vms) > 0,
            'deployed_vms': deployed_vms,
            'vm_count_requested': vm_count,
            'vm_count_successful': len(deployed_vms)
        }


async def main():
    """Main entry point for intent-driven deployment."""
    parser = argparse.ArgumentParser(description="Intent-Driven OpenStack Deployment System")
    parser.add_argument("--config", "-c", help="Configuration file path", default="config.yaml")
    parser.add_argument("--prompt", "-p", help="Deployment prompt (for testing)")
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(level="INFO")
    
    # Initialize framework
    framework = MultiAgentFramework(args.config)
    
    try:
        # Start framework
        success = await framework.start()
        if not success:
            logger.error("Failed to start framework")
            return
        
        logger.info("Intent-Driven OpenStack Deployment System started")
        logger.info("Type 'exit' to quit")
        
        # Initialize orchestrator
        orchestrator = IntentDrivenOrchestrator(framework)
        
        if args.prompt:
            # Process single prompt from command line
            logger.info(f"Processing prompt: {args.prompt}")
            result = await orchestrator.deploy_from_prompt(args.prompt)
            print(f"\nDeployment Result: {json.dumps(result, indent=2)}")
        else:
            # Interactive mode
            while True:
                try:
                    prompt = input("\nEnter deployment request (or 'exit' to quit): ").strip()
                    
                    if prompt.lower() == 'exit':
                        break
                    
                    if not prompt:
                        print("Please enter a valid deployment request.")
                        continue
                    
                    # Deploy from prompt
                    result = await orchestrator.deploy_from_prompt(prompt)
                    
                    # Display results
                    print(f"\n{'='*60}")
                    print("DEPLOYMENT RESULTS")
                    print(f"{'='*60}")
                    print(f"Success: {result['success']}")
                    
                    if result['success']:
                        print(f"VMs Requested: {result['summary']['vm_count_requested']}")
                        print(f"VMs Deployed: {result['summary']['vm_count_deployed']}")
                        print(f"Network Created: {result['summary']['network_created']}")
                        print(f"Floating IP: {result['summary']['floating_ip_assigned']}")
                        
                        if 'deployed_vms' in result['vm_result']:
                            print("\nDeployed VMs:")
                            for vm in result['vm_result']['deployed_vms']:
                                print(f"  - {vm['name']}: {vm['status']}")
                    else:
                        print(f"Error: {result.get('error', 'Unknown error')}")
                    
                    print(f"{'='*60}")
                    
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    logger.error(f"Error processing prompt: {e}")
                    print(f"Error: {e}")
        
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Framework error: {e}")
    finally:
        await framework.stop()
        logger.info("Framework shutdown complete")


if __name__ == "__main__":
    asyncio.run(main())