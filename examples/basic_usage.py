"""
Basic Usage Examples for MCP-Enabled Multi-Agent Framework

This module demonstrates basic usage patterns for the multi-agent framework.
"""

import asyncio
import logging
from pathlib import Path

from ..main import MultiAgentFramework
from utils.logger import setup_logging

# Set up logging
setup_logging(level="INFO")


async def basic_framework_usage():
    """Demonstrate basic framework usage."""
    print("=== Basic Framework Usage ===")
    
    # Initialize framework with default config
    framework = MultiAgentFramework("config.yaml")
    
    try:
        # Start the framework
        print("Starting framework...")
        success = await framework.start()
        
        if not success:
            print("Failed to start framework")
            return
        
        print("Framework started successfully")
        
        # Get framework status
        status = await framework.get_framework_status()
        print(f"Framework status: {status}")
        
        # Get individual agent status
        for agent_name in ["orchestrator", "glance", "neutron", "nova"]:
            agent = framework.get_agent(agent_name)
            if agent:
                agent_status = await agent.get_agent_status()
                print(f"{agent_name} agent status: {agent_status}")
        
        print("Basic usage completed successfully")
        
    except Exception as e:
        print(f"Error in basic usage: {e}")
    finally:
        # Stop the framework
        await framework.stop()
        print("Framework stopped")


async def agent_direct_usage():
    """Demonstrate direct agent usage."""
    print("\n=== Direct Agent Usage ===")
    
    from mcp.context_manager import ContextManager
    from utils.config import ConfigManager
    from openstack.cli_wrapper import OpenStackCLIWrapper
    from agents.glance_agent import GlanceAgent
    from agents.neutron_agent import NeutronAgent
    from agents.nova_agent import NovaAgent
    
    # Initialize components
    config_manager = ConfigManager("config.yaml")
    context_manager = ContextManager("context.json")
    openstack_wrapper = OpenStackCLIWrapper(**config_manager.get_openstack_config())
    
    # Initialize agents
    glance = GlanceAgent("glance", context_manager, config_manager, openstack_wrapper)
    neutron = NeutronAgent("neutron", context_manager, config_manager, openstack_wrapper)
    nova = NovaAgent("nova", context_manager, config_manager, openstack_wrapper)
    
    try:
        # Start agents
        await glance.start()
        await neutron.start()
        await nova.start()
        
        print("Agents started successfully")
        
        # Example: List images
        print("\nListing images...")
        result = await glance.handle_request({
            "action": "list_images",
            "parameters": {},
            "request_id": "list_images_example"
        })
        
        if result.success:
            print(f"Found {len(result.data)} images")
            if result.data:
                for image in result.data[:3]:  # Show first 3 images
                    print(f"  - {image.get('Name', image.get('name', 'Unknown'))}")
        else:
            print(f"Failed to list images: {result.error}")
        
        # Example: List networks
        print("\nListing networks...")
        result = await neutron.handle_request({
            "action": "list_networks",
            "parameters": {},
            "request_id": "list_networks_example"
        })
        
        if result.success:
            print(f"Found {len(result.data)} networks")
            if result.data:
                for network in result.data[:3]:  # Show first 3 networks
                    print(f"  - {network.get('Name', network.get('name', 'Unknown'))}")
        else:
            print(f"Failed to list networks: {result.error}")
        
        # Example: List flavors
        print("\nListing flavors...")
        result = await nova.handle_request({
            "action": "list_flavors",
            "parameters": {},
            "request_id": "list_flavors_example"
        })
        
        if result.success:
            print(f"Found {len(result.data)} flavors")
            if result.data:
                for flavor in result.data[:3]:  # Show first 3 flavors
                    print(f"  - {flavor.get('Name', flavor.get('name', 'Unknown'))}")
        else:
            print(f"Failed to list flavors: {result.error}")
        
        print("Direct agent usage completed successfully")
        
    except Exception as e:
        print(f"Error in direct agent usage: {e}")
    finally:
        # Stop agents
        await glance.stop()
        await neutron.stop()
        await nova.stop()
        print("Agents stopped")


async def simple_workflow_example():
    """Demonstrate a simple workflow using the orchestrator."""
    print("\n=== Simple Workflow Example ===")
    
    framework = MultiAgentFramework("config.yaml")
    
    try:
        await framework.start()
        
        # Get available resources first
        glance = framework.get_agent("glance")
        neutron = framework.get_agent("neutron")
        nova = framework.get_agent("nova")
        
        # Check for available images
        images_result = await glance.handle_request({
            "action": "list_images",
            "parameters": {},
            "request_id": "check_images"
        })
        
        # Check for available flavors
        flavors_result = await nova.handle_request({
            "action": "list_flavors",
            "parameters": {},
            "request_id": "check_flavors"
        })
        
        if images_result.success and flavors_result.success:
            images = images_result.data if isinstance(images_result.data, list) else []
            flavors = flavors_result.data if isinstance(flavors_result.data, list) else []
            
            if images and flavors:
                # Use first available image and flavor
                image_name = images[0].get('Name', images[0].get('name', ''))
                flavor_name = flavors[0].get('Name', flavors[0].get('name', ''))
                
                print(f"Using image: {image_name}")
                print(f"Using flavor: {flavor_name}")
                
                # Execute a simple workflow
                workflow_result = await framework.execute_infrastructure_workflow(
                    server_name="example-server",
                    image_name=image_name,
                    flavor_name=flavor_name,
                    network_name="example-network",
                    subnet_cidr="192.168.200.0/24"
                )
                
                print(f"Workflow result: {workflow_result}")
            else:
                print("No images or flavors available for workflow")
        else:
            print("Failed to retrieve required resources for workflow")
        
    except Exception as e:
        print(f"Error in workflow example: {e}")
    finally:
        await framework.stop()
        print("Workflow example completed")


async def error_handling_example():
    """Demonstrate error handling patterns."""
    print("\n=== Error Handling Example ===")
    
    framework = MultiAgentFramework("config.yaml")
    
    try:
        await framework.start()
        
        # Example: Try to create a server with invalid parameters
        nova = framework.get_agent("nova")
        
        print("Attempting to create server with invalid parameters...")
        result = await nova.handle_request({
            "action": "create_server",
            "parameters": {
                "name": "invalid-server",
                "image_id": "invalid-image-id",
                "flavor_id": "invalid-flavor-id",
                "network_id": "invalid-network-id"
            },
            "request_id": "error_test"
        })
        
        if not result.success:
            print(f"Expected error occurred: {result.error}")
            print("Error handling working correctly")
        else:
            print("Unexpected success - this should have failed")
        
        # Example: Try to list resources with invalid parameters
        print("\nAttempting to list resources with invalid parameters...")
        result = await nova.handle_request({
            "action": "list_servers",
            "parameters": {
                "invalid_param": "invalid_value"
            },
            "request_id": "invalid_param_test"
        })
        
        if result.success:
            print(f"Listed {len(result.data)} servers (invalid params ignored)")
        else:
            print(f"Error with invalid parameters: {result.error}")
        
    except Exception as e:
        print(f"Error in error handling example: {e}")
    finally:
        await framework.stop()
        print("Error handling example completed")


async def caching_example():
    """Demonstrate caching functionality."""
    print("\n=== Caching Example ===")
    
    framework = MultiAgentFramework("config.yaml")
    
    try:
        await framework.start()
        
        glance = framework.get_agent("glance")
        
        print("First request - should fetch from OpenStack...")
        result1 = await glance.handle_request({
            "action": "list_images",
            "parameters": {},
            "request_id": "cache_test_1"
        })
        
        if result1.success:
            print(f"First request successful, found {len(result1.data)} images")
        
        print("Second request - should use cache...")
        result2 = await glance.handle_request({
            "action": "list_images",
            "parameters": {},
            "request_id": "cache_test_2"
        })
        
        if result2.success:
            print(f"Second request successful, found {len(result2.data)} images")
            
            # Check if results are the same (indicating cache usage)
            if result1.data == result2.data:
                print("Cache working correctly - same results returned")
            else:
                print("Cache may have expired or results differ")
        
        # Clear cache and test again
        print("\nClearing cache and testing...")
        glance.clear_cache()
        
        result3 = await glance.handle_request({
            "action": "list_images",
            "parameters": {},
            "request_id": "cache_test_3"
        })
        
        if result3.success:
            print(f"Third request after cache clear successful, found {len(result3.data)} images")
        
    except Exception as e:
        print(f"Error in caching example: {e}")
    finally:
        await framework.stop()
        print("Caching example completed")


async def main():
    """Run all examples."""
    print("MCP-Enabled Multi-Agent Framework - Basic Usage Examples")
    print("=" * 60)
    
    # Run examples
    await basic_framework_usage()
    await agent_direct_usage()
    await simple_workflow_example()
    await error_handling_example()
    await caching_example()
    
    print("\n" + "=" * 60)
    print("All examples completed!")


if __name__ == "__main__":
    asyncio.run(main())