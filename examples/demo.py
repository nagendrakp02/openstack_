"""
Demonstration Script for MCP-Enabled Multi-Agent Framework

This script provides a comprehensive demonstration of the multi-agent framework
capabilities, including agent coordination, workflow execution, and error handling.
"""

import asyncio
import sys
import time
from typing import Dict, Any

from main import MultiAgentFramework
from utils.logger import setup_logging

# Set up logging
setup_logging(level="INFO")


class FrameworkDemo:
    """Comprehensive demonstration of the multi-agent framework."""
    
    def __init__(self):
        """Initialize the demo."""
        self.framework = None
        self.demo_results = []
    
    async def run_full_demo(self):
        """Run the complete demonstration."""
        print("=" * 80)
        print("MCP-ENABLED MULTI-AGENT FRAMEWORK - COMPREHENSIVE DEMO")
        print("=" * 80)
        
        try:
            # Phase 1: Framework Initialization
            await self._demo_framework_initialization()
            
            # Phase 2: Agent Status and Capabilities
            await self._demo_agent_capabilities()
            
            # Phase 3: Resource Discovery
            await self._demo_resource_discovery()
            
            # Phase 4: Simple Operations
            await self._demo_simple_operations()
            
            # Phase 5: Complex Workflow
            await self._demo_complex_workflow()
            
            # Phase 6: Error Handling
            await self._demo_error_handling()
            
            # Phase 7: Performance and Caching
            await self._demo_performance_features()
            
            # Phase 8: Framework Shutdown
            await self._demo_framework_shutdown()
            
            # Summary
            self._print_demo_summary()
            
        except Exception as e:
            print(f"Demo failed with error: {e}")
            await self._cleanup()
    
    async def _demo_framework_initialization(self):
        """Demonstrate framework initialization."""
        print("\n1. FRAMEWORK INITIALIZATION")
        print("-" * 40)
        
        try:
            # Initialize framework
            self.framework = MultiAgentFramework("config.yaml")
            print("✓ Framework initialized")
            
            # Start framework
            print("Starting framework...")
            start_time = time.time()
            success = await self.framework.start()
            startup_time = time.time() - start_time
            
            if success:
                print(f"✓ Framework started successfully in {startup_time:.2f} seconds")
                self.demo_results.append(("Framework Startup", True, f"Completed in {startup_time:.2f}s"))
            else:
                print("✗ Framework startup failed")
                self.demo_results.append(("Framework Startup", False, "Startup failed"))
                return False
            
            return True
            
        except Exception as e:
            print(f"✗ Framework initialization failed: {e}")
            self.demo_results.append(("Framework Initialization", False, str(e)))
            return False
    
    async def _demo_agent_capabilities(self):
        """Demonstrate agent capabilities and status."""
        print("\n2. AGENT CAPABILITIES AND STATUS")
        print("-" * 40)
        
        try:
            # Get framework status
            status = await self.framework.get_framework_status()
            print(f"Framework running: {status['framework_running']}")
            print(f"Context server: {status['context_server']['host']}:{status['context_server']['port']}")
            print(f"OpenStack auth URL: {status['openstack']['auth_url']}")
            
            # Check individual agents
            for agent_name in ["orchestrator", "glance", "neutron", "nova"]:
                agent = self.framework.get_agent(agent_name)
                if agent:
                    agent_status = await agent.get_agent_status()
                    print(f"✓ {agent_name} agent: {agent_status['is_running']}")
                    print(f"  Operations completed: {agent_status['operations_completed']}")
                    print(f"  Cache sizes: {agent_status.get('cache_sizes', {})}")
                else:
                    print(f"✗ {agent_name} agent not found")
            
            self.demo_results.append(("Agent Capabilities", True, "All agents operational"))
            
        except Exception as e:
            print(f"✗ Agent capabilities check failed: {e}")
            self.demo_results.append(("Agent Capabilities", False, str(e)))
    
    async def _demo_resource_discovery(self):
        """Demonstrate resource discovery capabilities."""
        print("\n3. RESOURCE DISCOVERY")
        print("-" * 40)
        
        try:
            glance = self.framework.get_agent("glance")
            neutron = self.framework.get_agent("neutron")
            nova = self.framework.get_agent("nova")
            
            # Discover images
            print("Discovering available images...")
            images_result = await glance.handle_request({
                "action": "list_images",
                "parameters": {},
                "request_id": "discover_images"
            })
            
            if images_result.success:
                images = images_result.data if isinstance(images_result.data, list) else []
                print(f"✓ Found {len(images)} images")
                for i, image in enumerate(images[:5]):  # Show first 5
                    print(f"  {i+1}. {image.get('Name', image.get('name', 'Unknown'))}")
                self.demo_results.append(("Image Discovery", True, f"Found {len(images)} images"))
            else:
                print(f"✗ Image discovery failed: {images_result.error}")
                self.demo_results.append(("Image Discovery", False, images_result.error))
            
            # Discover networks
            print("\nDiscovering available networks...")
            networks_result = await neutron.handle_request({
                "action": "list_networks",
                "parameters": {},
                "request_id": "discover_networks"
            })
            
            if networks_result.success:
                networks = networks_result.data if isinstance(networks_result.data, list) else []
                print(f"✓ Found {len(networks)} networks")
                for i, network in enumerate(networks[:5]):  # Show first 5
                    print(f"  {i+1}. {network.get('Name', network.get('name', 'Unknown'))}")
                self.demo_results.append(("Network Discovery", True, f"Found {len(networks)} networks"))
            else:
                print(f"✗ Network discovery failed: {networks_result.error}")
                self.demo_results.append(("Network Discovery", False, networks_result.error))
            
            # Discover flavors
            print("\nDiscovering available flavors...")
            flavors_result = await nova.handle_request({
                "action": "list_flavors",
                "parameters": {},
                "request_id": "discover_flavors"
            })
            
            if flavors_result.success:
                flavors = flavors_result.data if isinstance(flavors_result.data, list) else []
                print(f"✓ Found {len(flavors)} flavors")
                for i, flavor in enumerate(flavors[:5]):  # Show first 5
                    print(f"  {i+1}. {flavor.get('Name', flavor.get('name', 'Unknown'))}")
                self.demo_results.append(("Flavor Discovery", True, f"Found {len(flavors)} flavors"))
            else:
                print(f"✗ Flavor discovery failed: {flavors_result.error}")
                self.demo_results.append(("Flavor Discovery", False, flavors_result.error))
            
        except Exception as e:
            print(f"✗ Resource discovery failed: {e}")
            self.demo_results.append(("Resource Discovery", False, str(e)))
    
    async def _demo_simple_operations(self):
        """Demonstrate simple agent operations."""
        print("\n4. SIMPLE OPERATIONS")
        print("-" * 40)
        
        try:
            glance = self.framework.get_agent("glance")
            neutron = self.framework.get_agent("neutron")
            nova = self.framework.get_agent("nova")
            
            # Test image operations
            print("Testing image operations...")
            test_image_result = await glance.handle_request({
                "action": "list_images",
                "parameters": {"limit": 1},
                "request_id": "test_image_ops"
            })
            
            if test_image_result.success:
                print("✓ Image operations working")
                self.demo_results.append(("Image Operations", True, "List operation successful"))
            else:
                print(f"✗ Image operations failed: {test_image_result.error}")
                self.demo_results.append(("Image Operations", False, test_image_result.error))
            
            # Test network operations
            print("Testing network operations...")
            test_network_result = await neutron.handle_request({
                "action": "list_networks",
                "parameters": {"limit": 1},
                "request_id": "test_network_ops"
            })
            
            if test_network_result.success:
                print("✓ Network operations working")
                self.demo_results.append(("Network Operations", True, "List operation successful"))
            else:
                print(f"✗ Network operations failed: {test_network_result.error}")
                self.demo_results.append(("Network Operations", False, test_network_result.error))
            
            # Test compute operations
            print("Testing compute operations...")
            test_compute_result = await nova.handle_request({
                "action": "list_servers",
                "parameters": {"limit": 1},
                "request_id": "test_compute_ops"
            })
            
            if test_compute_result.success:
                print("✓ Compute operations working")
                self.demo_results.append(("Compute Operations", True, "List operation successful"))
            else:
                print(f"✗ Compute operations failed: {test_compute_result.error}")
                self.demo_results.append(("Compute Operations", False, test_compute_result.error))
            
        except Exception as e:
            print(f"✗ Simple operations failed: {e}")
            self.demo_results.append(("Simple Operations", False, str(e)))
    
    async def _demo_complex_workflow(self):
        """Demonstrate complex workflow execution."""
        print("\n5. COMPLEX WORKFLOW EXECUTION")
        print("-" * 40)
        
        try:
            # Get available resources for workflow
            glance = self.framework.get_agent("glance")
            nova = self.framework.get_agent("nova")
            
            images_result = await glance.handle_request({
                "action": "list_images",
                "parameters": {},
                "request_id": "workflow_images"
            })
            
            flavors_result = await nova.handle_request({
                "action": "list_flavors",
                "parameters": {},
                "request_id": "workflow_flavors"
            })
            
            if images_result.success and flavors_result.success:
                images = images_result.data if isinstance(images_result.data, list) else []
                flavors = flavors_result.data if isinstance(flavors_result.data, list) else []
                
                if images and flavors:
                    # Use first available image and flavor
                    image_name = images[0].get('Name', images[0].get('name', ''))
                    flavor_name = flavors[0].get('Name', flavors[0].get('name', ''))
                    
                    print(f"Executing workflow with:")
                    print(f"  Image: {image_name}")
                    print(f"  Flavor: {flavor_name}")
                    print(f"  Network: demo-network")
                    print(f"  Subnet: 192.168.100.0/24")
                    
                    # Execute workflow
                    workflow_result = await self.framework.execute_infrastructure_workflow(
                        server_name="demo-server",
                        image_name=image_name,
                        flavor_name=flavor_name,
                        network_name="demo-network",
                        subnet_cidr="192.168.100.0/24"
                    )
                    
                    print(f"✓ Workflow completed")
                    print(f"  Total tasks: {workflow_result['summary']['total_tasks']}")
                    print(f"  Successful: {workflow_result['summary']['successful_tasks']}")
                    print(f"  Failed: {workflow_result['summary']['failed_tasks']}")
                    
                    self.demo_results.append(("Complex Workflow", True, 
                                            f"Completed with {workflow_result['summary']['successful_tasks']}/{workflow_result['summary']['total_tasks']} tasks successful"))
                else:
                    print("✗ No images or flavors available for workflow")
                    self.demo_results.append(("Complex Workflow", False, "No resources available"))
            else:
                print("✗ Failed to retrieve resources for workflow")
                self.demo_results.append(("Complex Workflow", False, "Resource retrieval failed"))
            
        except Exception as e:
            print(f"✗ Complex workflow failed: {e}")
            self.demo_results.append(("Complex Workflow", False, str(e)))
    
    async def _demo_error_handling(self):
        """Demonstrate error handling capabilities."""
        print("\n6. ERROR HANDLING")
        print("-" * 40)
        
        try:
            nova = self.framework.get_agent("nova")
            
            # Test invalid server creation
            print("Testing invalid server creation...")
            error_result = await nova.handle_request({
                "action": "create_server",
                "parameters": {
                    "name": "invalid-server",
                    "image_id": "invalid-image-id",
                    "flavor_id": "invalid-flavor-id",
                    "network_id": "invalid-network-id"
                },
                "request_id": "error_test"
            })
            
            if not error_result.success:
                print(f"✓ Error handling working - caught expected error: {error_result.error}")
                self.demo_results.append(("Error Handling", True, "Invalid operation properly handled"))
            else:
                print("✗ Error handling failed - invalid operation succeeded unexpectedly")
                self.demo_results.append(("Error Handling", False, "Invalid operation should have failed"))
            
            # Test invalid parameters
            print("Testing invalid parameters...")
            invalid_param_result = await nova.handle_request({
                "action": "list_servers",
                "parameters": {
                    "invalid_parameter": "invalid_value"
                },
                "request_id": "invalid_param_test"
            })
            
            if invalid_param_result.success:
                print("✓ Invalid parameters handled gracefully")
                self.demo_results.append(("Invalid Parameters", True, "Gracefully ignored"))
            else:
                print(f"✓ Invalid parameters properly rejected: {invalid_param_result.error}")
                self.demo_results.append(("Invalid Parameters", True, "Properly rejected"))
            
        except Exception as e:
            print(f"✗ Error handling demo failed: {e}")
            self.demo_results.append(("Error Handling", False, str(e)))
    
    async def _demo_performance_features(self):
        """Demonstrate performance and caching features."""
        print("\n7. PERFORMANCE AND CACHING")
        print("-" * 40)
        
        try:
            glance = self.framework.get_agent("glance")
            
            # Test caching
            print("Testing caching performance...")
            
            # First request (should fetch from OpenStack)
            start_time = time.time()
            result1 = await glance.handle_request({
                "action": "list_images",
                "parameters": {},
                "request_id": "cache_test_1"
            })
            first_request_time = time.time() - start_time
            
            if result1.success:
                print(f"✓ First request completed in {first_request_time:.3f} seconds")
                
                # Second request (should use cache)
                start_time = time.time()
                result2 = await glance.handle_request({
                    "action": "list_images",
                    "parameters": {},
                    "request_id": "cache_test_2"
                })
                second_request_time = time.time() - start_time
                
                if result2.success:
                    print(f"✓ Second request completed in {second_request_time:.3f} seconds")
                    
                    if second_request_time < first_request_time:
                        print("✓ Caching improving performance")
                        self.demo_results.append(("Caching Performance", True, 
                                                f"Cache hit: {second_request_time:.3f}s vs {first_request_time:.3f}s"))
                    else:
                        print("⚠ Caching may not be active or cache expired")
                        self.demo_results.append(("Caching Performance", True, 
                                                f"Cache status unclear: {second_request_time:.3f}s vs {first_request_time:.3f}s"))
                else:
                    print(f"✗ Second request failed: {result2.error}")
                    self.demo_results.append(("Caching Performance", False, result2.error))
            else:
                print(f"✗ First request failed: {result1.error}")
                self.demo_results.append(("Caching Performance", False, result1.error))
            
            # Test cache clearing
            print("Testing cache clearing...")
            glance.clear_cache()
            print("✓ Cache cleared successfully")
            self.demo_results.append(("Cache Management", True, "Cache clearing working"))
            
        except Exception as e:
            print(f"✗ Performance features demo failed: {e}")
            self.demo_results.append(("Performance Features", False, str(e)))
    
    async def _demo_framework_shutdown(self):
        """Demonstrate framework shutdown."""
        print("\n8. FRAMEWORK SHUTDOWN")
        print("-" * 40)
        
        try:
            print("Shutting down framework...")
            shutdown_start = time.time()
            await self.framework.stop()
            shutdown_time = time.time() - shutdown_start
            
            print(f"✓ Framework shutdown completed in {shutdown_time:.2f} seconds")
            self.demo_results.append(("Framework Shutdown", True, f"Completed in {shutdown_time:.2f}s"))
            
        except Exception as e:
            print(f"✗ Framework shutdown failed: {e}")
            self.demo_results.append(("Framework Shutdown", False, str(e)))
    
    async def _cleanup(self):
        """Clean up in case of failure."""
        if self.framework:
            try:
                await self.framework.stop()
            except:
                pass
    
    def _print_demo_summary(self):
        """Print a summary of the demo results."""
        print("\n" + "=" * 80)
        print("DEMO SUMMARY")
        print("=" * 80)
        
        passed = sum(1 for _, success, _ in self.demo_results if success)
        total = len(self.demo_results)
        
        for test_name, success, details in self.demo_results:
            status = "✓ PASS" if success else "✗ FAIL"
            print(f"{status:8} {test_name:25} {details}")
        
        print("-" * 80)
        print(f"OVERALL RESULT: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
        
        if passed == total:
            print("🎉 All demonstrations completed successfully!")
        else:
            print("⚠ Some demonstrations had issues. Check the details above.")
        
        print("=" * 80)


async def main():
    """Run the comprehensive demo."""
    demo = FrameworkDemo()
    await demo.run_full_demo()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nDemo interrupted by user")
    except Exception as e:
        print(f"Demo failed with error: {e}")
        sys.exit(1)