#!/usr/bin/env python3
"""
Enhanced test script for the MCP-Enabled Multi-Agent Framework
"""

import asyncio
import sys
import os
import json

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import MultiAgentFramework
from utils.logger import setup_logging

# Set up logging
setup_logging(level="INFO")


async def test_framework():
    """Test the basic framework functionality."""
    print("=== Testing MCP-Enabled Multi-Agent Framework ===")
    
    try:
        # Initialize framework
        framework = MultiAgentFramework("config.yaml")
        print("✓ Framework initialized successfully")
        
        # Start the framework
        print("Starting framework...")
        success = await framework.start()
        
        if success:
            print("✓ Framework started successfully")
            
            # Get framework status
            status = await framework.get_framework_status()
            print(f"✓ Framework status retrieved")
            print(f"  - Framework running: {status['framework_running']}")
            print(f"  - Context server: {status['context_server']['running']}")
            print(f"  - OpenStack auth: {status['openstack']['auth_url'] != 'Not set'}")
            
            # Test agent operations
            print("\n=== Testing Agent Operations ===")
            
            # Test Glance agent
            glance = framework.get_agent("glance")
            if glance:
                print("Testing Glance agent...")
                try:
                    from agents.glance_agent import ImageRequest
                    request = ImageRequest(
                        action="list_images",
                        parameters={},
                        request_id="test_images"
                    )
                    result = await glance.handle_request(request)
                    print(f"✓ Glance list_images: success={result.success}")
                    if result.success:
                        print(f"  Found {len(result.data) if result.data else 0} images")
                    else:
                        print(f"  Error: {result.error}")
                except Exception as e:
                    print(f"✗ Glance test failed: {e}")
            
            # Test Neutron agent
            neutron = framework.get_agent("neutron")
            if neutron:
                print("Testing Neutron agent...")
                try:
                    from agents.neutron_agent import NetworkRequest
                    request = NetworkRequest(
                        action="list_networks",
                        parameters={},
                        request_id="test_networks"
                    )
                    result = await neutron.handle_request(request)
                    print(f"✓ Neutron list_networks: success={result.success}")
                    if result.success:
                        print(f"  Found {len(result.data) if result.data else 0} networks")
                    else:
                        print(f"  Error: {result.error}")
                except Exception as e:
                    print(f"✗ Neutron test failed: {e}")
            
            # Test Nova agent
            nova = framework.get_agent("nova")
            if nova:
                print("Testing Nova agent...")
                try:
                    from agents.nova_agent import ComputeRequest
                    request = ComputeRequest(
                        action="list_flavors",
                        parameters={},
                        request_id="test_flavors"
                    )
                    result = await nova.handle_request(request)
                    print(f"✓ Nova list_flavors: success={result.success}")
                    if result.success:
                        print(f"  Found {len(result.data) if result.data else 0} flavors")
                    else:
                        print(f"  Error: {result.error}")
                except Exception as e:
                    print(f"✗ Nova test failed: {e}")
            
            # Test agent status reporting
            print("\n=== Testing Agent Status Reporting ===")
            for agent_name in ["glance", "neutron", "nova", "orchestrator"]:
                agent = framework.get_agent(agent_name)
                if agent and hasattr(agent, 'get_agent_status'):
                    try:
                        agent_status = await agent.get_agent_status()
                        print(f"✓ {agent_name} agent status: running={agent_status['is_running']}")
                    except Exception as e:
                        print(f"✗ {agent_name} status test failed: {e}")
            
            print("\n✓ Framework test completed successfully")
        else:
            print("✗ Failed to start framework")
            return False
            
    except Exception as e:
        print(f"✗ Error during framework test: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # Stop the framework
        await framework.stop()
        print("✓ Framework stopped cleanly")
    
    return True


async def test_configuration():
    """Test configuration loading and validation."""
    print("\n=== Testing Configuration ===")
    
    try:
        framework = MultiAgentFramework("config.yaml")
        
        # Test configuration validation
        if framework.config_manager.validate_config():
            print("✓ Configuration validation passed")
        else:
            print("✗ Configuration validation failed")
            return False
        
        # Test configuration summary
        config_summary = framework.config_manager.get_config_summary()
        print("✓ Configuration summary:")
        print(f"  - OpenStack auth URL: {config_summary['openstack']['auth_url']}")
        print(f"  - MCP host: {config_summary['mcp']['host']}")
        print(f"  - MCP port: {config_summary['mcp']['port']}")
        
        return True
        
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False


async def test_mcp_server():
    """Test MCP server functionality."""
    print("\n=== Testing MCP Server ===")
    
    try:
        framework = MultiAgentFramework("config.yaml")
        await framework.start()
        
        # Test context server
        if framework.context_server and framework.context_server._running:
            print("✓ MCP context server is running")
            print(f"  - Host: {framework.config_manager.get('mcp.host')}")
            print(f"  - Port: {framework.config_manager.get('mcp.port')}")
        else:
            print("✗ MCP context server is not running")
            return False
        
        # Test context operations
        await framework.context_server.context_manager.set_session_id("test-session")
        session_status = await framework.context_server.context_manager.get_agent_state("test-agent")
        print("✓ Context operations working")
        
        await framework.stop()
        return True
        
    except Exception as e:
        print(f"✗ MCP server test failed: {e}")
        return False


async def main():
    """Run all tests."""
    print("MCP-Enabled Multi-Agent Framework - Basic Validation")
    print("=" * 60)
    
    # Run tests
    config_passed = await test_configuration()
    framework_passed = await test_framework()
    mcp_passed = await test_mcp_server()
    
    print("\n" + "=" * 60)
    print("VALIDATION RESULTS:")
    print(f"✓ Configuration: {'PASSED' if config_passed else 'FAILED'}")
    print(f"✓ Framework: {'PASSED' if framework_passed else 'FAILED'}")
    print(f"✓ MCP Server: {'PASSED' if mcp_passed else 'FAILED'}")
    
    if config_passed and framework_passed and mcp_passed:
        print("\n🎉 ALL BASIC TESTS PASSED!")
        print("The framework is ready for advanced testing.")
    else:
        print("\n⚠ Some tests failed - Review output above for details")
    
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
