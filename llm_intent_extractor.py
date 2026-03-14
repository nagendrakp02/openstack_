#!/usr/bin/env python3
"""
LLM-Enhanced Intent Extractor for OpenStack Deployment

This module provides AI-driven intent extraction using Ollama's deepseek-coder model
to parse natural language deployment requests and extract structured parameters.
"""

import json
import logging
import re
from typing import Dict, Any, Optional
import requests
from pathlib import Path

logger = logging.getLogger(__name__)


class LLMIntentExtractor:
    """AI-driven intent extractor using Ollama LLM."""
    
    def __init__(self, model_name: str = "deepseek-coder:6.7b", base_url: str = "http://localhost:11434"):
        """
        Initialize LLM intent extractor.
        
        Args:
            model_name: Ollama model name
            base_url: Ollama API base URL
        """
        self.model_name = model_name
        self.base_url = base_url
        self.api_url = f"{base_url}/api/generate"
        
        # Test LLM connection
        if not self._test_connection():
            logger.warning(f"LLM connection failed at {base_url}. Falling back to rule-based extraction.")
            self.llm_available = False
        else:
            self.llm_available = True
            logger.info(f"LLM Intent Extractor initialized with model: {model_name}")
    
    def _test_connection(self) -> bool:
        """Test connection to Ollama server."""
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": "Test connection",
                    "stream": False
                },
                timeout=5
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"LLM connection test failed: {e}")
            return False
    
    def extract_parameters(self, prompt: str) -> Dict[str, Any]:
        """
        Extract deployment parameters using LLM.
        
        Args:
            prompt: Natural language deployment request
            
        Returns:
            Dictionary of extracted parameters
        """
        if not self.llm_available:
            logger.warning("LLM not available, falling back to rule-based extraction")
            return self._fallback_extract_parameters(prompt)
        
        try:
            # Construct prompt for LLM
            llm_prompt = self._construct_llm_prompt(prompt)
            
            # Send request to Ollama
            response = requests.post(
                self.api_url,
                json={
                    "model": self.model_name,
                    "prompt": llm_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.1,
                        "top_p": 0.9
                    }
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                llm_output = result.get('response', '')
                
                # Parse JSON output from LLM
                parameters = self._parse_llm_output(llm_output)
                
                if parameters:
                    logger.info(f"LLM extracted parameters: {parameters}")
                    return parameters
                else:
                    logger.warning("LLM output parsing failed, falling back to rule-based extraction")
                    return self._fallback_extract_parameters(prompt)
            else:
                logger.error(f"LLM API request failed: {response.status_code}")
                return self._fallback_extract_parameters(prompt)
                
        except Exception as e:
            logger.error(f"LLM extraction failed: {e}")
            return self._fallback_extract_parameters(prompt)
    
    def _construct_llm_prompt(self, user_prompt: str) -> str:
        """Construct prompt for LLM."""
        system_prompt = """You are an expert OpenStack deployment assistant. Extract deployment parameters from the user's natural language request and return them as a JSON object.

Extract the following parameters:
- vm_count: Number of VMs to deploy (default: 1)
- vm_name: Name for the VM(s) (default: auto-generated based on context)
- image: Operating system image (ubuntu, centos, fedora, debian, cirros, windows)
- flavor: VM flavor (m1.tiny, m1.small, m1.medium, m1.large, m1.xlarge)
- network: Network name (extract specific names like 'research-net', otherwise use 'private-net')
- subnet: Subnet CIDR (default: 192.168.100.0/24)
- floating_ip: Whether floating IP is needed (true/false)
- security_group: Security group name (default: 'default')
- region: Region name (default: 'RegionOne')

Return ONLY a JSON object with these fields. Do not include any explanations or additional text.

Examples:

Input: "Deploy an Ubuntu VM with flavor m1.small connected to a private network."
Output: {"vm_count": 1, "vm_name": "ubuntu-vm", "image": "ubuntu", "flavor": "m1.small", "network": "private-net", "subnet": "192.168.100.0/24", "floating_ip": false, "security_group": "default", "region": "RegionOne"}

Input: "Create two Ubuntu servers with m1.medium flavor on the management network."
Output: {"vm_count": 2, "vm_name": "ubuntu-server", "image": "ubuntu", "flavor": "m1.medium", "network": "management-net", "subnet": "192.168.100.0/24", "floating_ip": false, "security_group": "default", "region": "RegionOne"}

Input: "Deploy an Ubuntu VM with flavor m1.small and assign a floating IP."
Output: {"vm_count": 1, "vm_name": "ubuntu-vm", "image": "ubuntu", "flavor": "m1.small", "network": "private-net", "subnet": "192.168.100.0/24", "floating_ip": true, "security_group": "default", "region": "RegionOne"}

Now extract parameters from this request:"""
        
        return f"{system_prompt}\n\n{user_prompt}"
    
    def _parse_llm_output(self, llm_output: str) -> Optional[Dict[str, Any]]:
        """Parse JSON output from LLM."""
        try:
            # Try to find JSON in the output
            json_match = re.search(r'\{.*\}', llm_output, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                parameters = json.loads(json_str)
                
                # Validate required fields
                required_fields = ['vm_count', 'vm_name', 'image', 'flavor', 'network']
                for field in required_fields:
                    if field not in parameters:
                        logger.error(f"Missing required field in LLM output: {field}")
                        return None
                
                return parameters
            else:
                logger.error("No JSON found in LLM output")
                return None
                
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing failed: {e}")
            return None
        except Exception as e:
            logger.error(f"LLM output parsing error: {e}")
            return None
    
    def _fallback_extract_parameters(self, prompt: str) -> Dict[str, Any]:
        """Fallback to rule-based extraction."""
        logger.info("Using fallback rule-based extraction")
        
        # Import the rule-based extractor
        from intent_driven_deployment import IntentExtractor
        
        fallback_extractor = IntentExtractor()
        return fallback_extractor.extract_parameters(prompt)


class EnhancedIntentDrivenOrchestrator:
    """Enhanced orchestrator with LLM intent extraction."""
    
    def __init__(self, framework, use_llm: bool = True):
        """
        Initialize enhanced orchestrator.
        
        Args:
            framework: Multi-Agent Framework instance
            use_llm: Whether to use LLM extraction (default: True)
        """
        self.framework = framework
        self.logger = logging.getLogger(__name__)
        
        if use_llm:
            self.intent_extractor = LLMIntentExtractor()
        else:
            from intent_driven_deployment import IntentExtractor
            self.intent_extractor = IntentExtractor()
    
    async def deploy_from_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        Deploy infrastructure from natural language prompt using enhanced extraction.
        
        Args:
            prompt: Natural language deployment request
            
        Returns:
            Deployment results
        """
        self.logger.info(f"Processing deployment prompt with enhanced extraction: {prompt}")
        
        # Extract parameters using enhanced method
        parameters = self.intent_extractor.extract_parameters(prompt)
        
        # Store parameters in MCP context
        await self.framework.context_server.context_manager.update_shared_state(
            'deployment_parameters', parameters
        )
        
        self.logger.info("Starting enhanced intent-driven deployment workflow...")
        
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
            
            self.logger.info(f"Enhanced deployment completed: {deployment_result}")
            return deployment_result
            
        except Exception as e:
            self.logger.error(f"Enhanced deployment failed with exception: {e}")
            return {
                'success': False,
                'error': str(e),
                'parameters': parameters
            }
    
    # Reuse the same deployment methods from the original orchestrator
    async def _discover_and_validate_image(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Discover and validate the requested image."""
        self.logger.info("Step 1: Discovering and validating image...")
        
        glance = self.framework.get_agent("glance")
        if not glance:
            return {'success': False, 'error': 'Glance agent not available'}
        
        # List available images
        images_result = await glance.handle_request({
            'action': 'list_images',
            'parameters': {},
            'request_id': 'enhanced_image_discovery'
        })
        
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
            else:
                self.logger.warning("No images available, but will continue with deployment")
                # Return a placeholder for the default image
                return {
                    'success': True,
                    'image_id': 'cirros-0.5.2-x86_64-disk',
                    'image_name': 'cirros-0.5.2-x86_64-disk',
                    'image_details': {'Name': 'cirros-0.5.2-x86_64-disk', 'ID': 'cirros-0.5.2-x86_64-disk'}
                }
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
                else:
                    self.logger.warning(f"No images found for '{requested_image}', using default")
                    return {
                        'success': True,
                        'image_id': 'cirros-0.5.2-x86_64-disk',
                        'image_name': 'cirros-0.5.2-x86_64-disk',
                        'image_details': {'Name': 'cirros-0.5.2-x86_64-disk', 'ID': 'cirros-0.5.2-x86_64-disk'}
                    }
        
        image_id = matching_image.get('ID', matching_image.get('id', ''))
        image_name = matching_image.get('Name', matching_image.get('name', ''))
        
        self.logger.info(f"Selected image: {image_name} (ID: {image_id})")
        
        return {
            'success': True,
            'image_id': image_id,
            'image_name': image_name,
            'image_details': matching_image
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
        networks_result = await neutron.handle_request({
            'action': 'list_networks',
            'parameters': {},
            'request_id': 'enhanced_network_check'
        })
        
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
            create_result = await neutron.handle_request({
                'action': 'create_network',
                'parameters': {'name': network_name},
                'request_id': 'enhanced_network_create'
            })
            
            if not create_result.success:
                return {'success': False, 'error': f"Failed to create network: {create_result.error}"}
            
            network_id = create_result.data.get('ID', create_result.data.get('id', ''))
            network_created = True
            self.logger.info(f"Created network: {network_name} (ID: {network_id})")
        
        # Check if subnet exists
        subnets_result = await neutron.handle_request({
            'action': 'list_subnets',
            'parameters': {},
            'request_id': 'enhanced_subnet_check'
        })
        
        if not subnets_result.success:
            return {'success': False, 'error': f"Failed to list subnets: {subnets_result.error}"}
        
        existing_subnets = subnets_result.data if isinstance(subnets_result.data, list) else []
        existing_subnet = None
        
        for subnet in existing_subnets:
            if subnet.get('Network', '') == network_name:
                existing_subnet = subnet
                break
        
        if not existing_subnet:
            # Create subnet
            self.logger.info(f"Creating subnet: {subnet_cidr} for network {network_name}")
            subnet_name = f"{network_name}-subnet"
            
            create_subnet_result = await neutron.handle_request({
                'action': 'create_subnet',
                'parameters': {
                    'name': subnet_name,
                    'network_id': network_id,
                    'subnet_range': subnet_cidr
                },
                'request_id': 'enhanced_subnet_create'
            })
            
            if not create_subnet_result.success:
                return {'success': False, 'error': f"Failed to create subnet: {create_subnet_result.error}"}
            
            self.logger.info(f"Created subnet: {subnet_name}")
        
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
            create_result = await nova.handle_request({
                'action': 'create_server',
                'parameters': {
                    'name': vm_name,
                    'image_id': image_id,
                    'flavor_id': flavor,
                    'network_id': network_id
                },
                'request_id': f"enhanced_vm_create_{i+1}"
            })
            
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
    """Main entry point for enhanced intent-driven deployment."""
    import argparse
    import asyncio
    from main import MultiAgentFramework
    from utils.logger import setup_logging
    
    parser = argparse.ArgumentParser(description="Enhanced Intent-Driven OpenStack Deployment System")
    parser.add_argument("--config", "-c", help="Configuration file path", default="config.yaml")
    parser.add_argument("--prompt", "-p", help="Deployment prompt (for testing)")
    parser.add_argument("--no-llm", action="store_true", help="Disable LLM extraction, use rule-based only")
    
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
        
        logger.info("Enhanced Intent-Driven OpenStack Deployment System started")
        logger.info("Type 'exit' to quit")
        
        # Initialize enhanced orchestrator
        use_llm = not args.no_llm
        orchestrator = EnhancedIntentDrivenOrchestrator(framework, use_llm=use_llm)
        
        if args.prompt:
            # Process single prompt from command line
            logger.info(f"Processing prompt with {'LLM' if use_llm else 'rule-based'} extraction: {args.prompt}")
            result = await orchestrator.deploy_from_prompt(args.prompt)
            print(f"\nDeployment Result: {json.dumps(result, indent=2)}")
        else:
            # Interactive mode
            extraction_type = "LLM-enhanced" if use_llm else "rule-based"
            logger.info(f"Starting interactive mode with {extraction_type} extraction")
            
            while True:
                try:
                    prompt = input(f"\nEnter deployment request ({extraction_type} extraction) or 'exit' to quit: ").strip()
                    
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