"""
Custom Workflow Examples for MCP-Enabled Multi-Agent Framework

This module demonstrates how to create custom workflows using the orchestrator agent
and specialized agents for complex infrastructure management tasks.
"""

import asyncio
from typing import Dict, Any, List
from dataclasses import dataclass

from agents.orchestrator import OrchestratorAgent, Task, TaskResult
from mcp.context_manager import ContextManager
from utils.config import ConfigManager
from openstack.cli_wrapper import OpenStackCLIWrapper
from utils.logger import setup_logging

# Set up logging
setup_logging(level="INFO")


@dataclass
class CustomWorkflow:
    """Represents a custom workflow with multiple tasks."""
    name: str
    description: str
    tasks: List[Task]
    dependencies: Dict[str, List[str]]


class CustomWorkflowExecutor:
    """Executes custom workflows using the orchestrator agent."""
    
    def __init__(self, orchestrator: OrchestratorAgent):
        """
        Initialize the custom workflow executor.
        
        Args:
            orchestrator: Orchestrator agent instance
        """
        self.orchestrator = orchestrator
    
    async def execute_workflow(self, workflow: CustomWorkflow) -> Dict[str, Any]:
        """
        Execute a custom workflow.
        
        Args:
            workflow: Custom workflow to execute
            
        Returns:
            Execution results
        """
        print(f"Executing workflow: {workflow.name}")
        print(f"Description: {workflow.description}")
        print(f"Number of tasks: {len(workflow.tasks)}")
        
        # Add dependencies to tasks
        for task_id, deps in workflow.dependencies.items():
            task = next((t for t in workflow.tasks if t.id == task_id), None)
            if task:
                task.dependencies = deps
        
        # Execute workflow
        results = await self.orchestrator.execute_workflow(workflow.tasks)
        
        # Analyze results
        successful_tasks = [r for r in results.values() if r.success]
        failed_tasks = [r for r in results.values() if not r.success]
        
        return {
            "workflow_name": workflow.name,
            "total_tasks": len(workflow.tasks),
            "successful_tasks": len(successful_tasks),
            "failed_tasks": len(failed_tasks),
            "success_rate": len(successful_tasks) / len(workflow.tasks) if workflow.tasks else 0,
            "results": {k: v.__dict__ for k, v in results.items()},
            "execution_summary": {
                "tasks_completed": [k for k, v in results.items() if v.success],
                "tasks_failed": [k for k, v in results.items() if not v.success]
            }
        }


async def create_web_application_stack():
    """
    Create a complete web application stack workflow.
    
    This workflow creates:
    1. A private network and subnet
    2. A database server
    3. A web server
    4. Security groups and rules
    5. Floating IPs for external access
    """
    print("\n" + "="*60)
    print("CUSTOM WORKFLOW: Web Application Stack")
    print("="*60)
    
    # Initialize components
    config_manager = ConfigManager("config.yaml")
    context_manager = ContextManager("context.json")
    openstack_wrapper = OpenStackCLIWrapper(**config_manager.get_openstack_config())
    
    orchestrator = OrchestratorAgent(
        agent_name="orchestrator",
        context_manager=context_manager,
        config_manager=config_manager,
        openstack_wrapper=openstack_wrapper
    )
    
    executor = CustomWorkflowExecutor(orchestrator)
    
    try:
        await orchestrator.start()
        
        # Define the web application stack workflow
        web_stack_workflow = CustomWorkflow(
            name="web_application_stack",
            description="Complete web application infrastructure stack",
            tasks=[
                # Phase 1: Network Setup
                Task(
                    id="1",
                    description="Create private network for application",
                    agent_type="neutron",
                    parameters={
                        "action": "create_network",
                        "name": "app-network",
                        "shared": False,
                        "external": False
                    },
                    priority=1
                ),
                Task(
                    id="2",
                    description="Create subnet for application network",
                    agent_type="neutron",
                    parameters={
                        "action": "create_subnet",
                        "name": "app-subnet",
                        "network_id": "app-network-id",  # Will be resolved
                        "subnet_range": "10.0.1.0/24",
                        "dns_nameservers": ["8.8.8.8", "8.8.4.4"]
                    },
                    priority=1,
                    dependencies=["1"]
                ),
                
                # Phase 2: Security Groups
                Task(
                    id="3",
                    description="Create security group for web servers",
                    agent_type="neutron",
                    parameters={
                        "action": "create_security_group",
                        "name": "web-sg",
                        "description": "Security group for web servers"
                    },
                    priority=2,
                    dependencies=["2"]
                ),
                Task(
                    id="4",
                    description="Add HTTP rule to web security group",
                    agent_type="neutron",
                    parameters={
                        "action": "add_security_group_rule",
                        "security_group_id": "web-sg-id",
                        "protocol": "tcp",
                        "port_range": "80",
                        "remote_ip": "0.0.0.0/0"
                    },
                    priority=2,
                    dependencies=["3"]
                ),
                Task(
                    id="5",
                    description="Add HTTPS rule to web security group",
                    agent_type="neutron",
                    parameters={
                        "action": "add_security_group_rule",
                        "security_group_id": "web-sg-id",
                        "protocol": "tcp",
                        "port_range": "443",
                        "remote_ip": "0.0.0.0/0"
                    },
                    priority=2,
                    dependencies=["3"]
                ),
                Task(
                    id="6",
                    description="Add SSH rule to web security group",
                    agent_type="neutron",
                    parameters={
                        "action": "add_security_group_rule",
                        "security_group_id": "web-sg-id",
                        "protocol": "tcp",
                        "port_range": "22",
                        "remote_ip": "0.0.0.0/0"
                    },
                    priority=2,
                    dependencies=["3"]
                ),
                
                # Phase 3: Database Server
                Task(
                    id="7",
                    description="Create database server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "db-server",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.medium",
                        "network_id": "app-network-id",
                        "security_groups": ["db-sg-id"]
                    },
                    priority=3,
                    dependencies=["2", "6"]
                ),
                
                # Phase 4: Web Server
                Task(
                    id="8",
                    description="Create web server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "web-server",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.small",
                        "network_id": "app-network-id",
                        "security_groups": ["web-sg-id"]
                    },
                    priority=3,
                    dependencies=["2", "4", "5", "6"]
                ),
                
                # Phase 5: Floating IPs
                Task(
                    id="9",
                    description="Create floating IP for web server",
                    agent_type="neutron",
                    parameters={
                        "action": "create_floating_ip"
                    },
                    priority=4,
                    dependencies=["8"]
                ),
                Task(
                    id="10",
                    description="Associate floating IP with web server",
                    agent_type="neutron",
                    parameters={
                        "action": "associate_floating_ip",
                        "server_id": "web-server-id",
                        "floating_ip": "floating-ip-address"
                    },
                    priority=4,
                    dependencies=["8", "9"]
                )
            ],
            dependencies={
                "2": ["1"],
                "3": ["2"],
                "4": ["3"],
                "5": ["3"],
                "6": ["3"],
                "7": ["2", "6"],
                "8": ["2", "4", "5", "6"],
                "9": ["8"],
                "10": ["8", "9"]
            }
        )
        
        # Execute the workflow
        result = await executor.execute_workflow(web_stack_workflow)
        
        print(f"\nWorkflow Execution Results:")
        print(f"Total Tasks: {result['total_tasks']}")
        print(f"Successful: {result['successful_tasks']}")
        print(f"Failed: {result['failed_tasks']}")
        print(f"Success Rate: {result['success_rate']:.2%}")
        
        if result['successful_tasks'] == result['total_tasks']:
            print("✅ Web application stack created successfully!")
        else:
            print("⚠️  Some tasks failed. Check the detailed results.")
            for task_id in result['execution_summary']['tasks_failed']:
                task_result = result['results'][task_id]
                print(f"  Failed task {task_id}: {task_result['error']}")
        
        return result
        
    except Exception as e:
        print(f"Error executing web application stack workflow: {e}")
        return None
    finally:
        await orchestrator.stop()


async def create_development_environment():
    """
    Create a development environment workflow.
    
    This workflow creates a complete development environment with:
    1. Isolated network
    2. Development server with development tools
    3. Database server for development
    4. Load balancer (if available)
    """
    print("\n" + "="*60)
    print("CUSTOM WORKFLOW: Development Environment")
    print("="*60)
    
    # Initialize components
    config_manager = ConfigManager("config.yaml")
    context_manager = ContextManager("context.json")
    openstack_wrapper = OpenStackCLIWrapper(**config_manager.get_openstack_config())
    
    orchestrator = OrchestratorAgent(
        agent_name="orchestrator",
        context_manager=context_manager,
        config_manager=config_manager,
        openstack_wrapper=openstack_wrapper
    )
    
    executor = CustomWorkflowExecutor(orchestrator)
    
    try:
        await orchestrator.start()
        
        # Define the development environment workflow
        dev_env_workflow = CustomWorkflow(
            name="development_environment",
            description="Complete development environment infrastructure",
            tasks=[
                # Network Setup
                Task(
                    id="1",
                    description="Create development network",
                    agent_type="neutron",
                    parameters={
                        "action": "create_network",
                        "name": "dev-network"
                    },
                    priority=1
                ),
                Task(
                    id="2",
                    description="Create development subnet",
                    agent_type="neutron",
                    parameters={
                        "action": "create_subnet",
                        "name": "dev-subnet",
                        "network_id": "dev-network-id",
                        "subnet_range": "192.168.50.0/24"
                    },
                    priority=1,
                    dependencies=["1"]
                ),
                
                # Security Groups
                Task(
                    id="3",
                    description="Create development security group",
                    agent_type="neutron",
                    parameters={
                        "action": "create_security_group",
                        "name": "dev-sg",
                        "description": "Security group for development environment"
                    },
                    priority=2,
                    dependencies=["2"]
                ),
                Task(
                    id="4",
                    description="Add development ports to security group",
                    agent_type="neutron",
                    parameters={
                        "action": "add_security_group_rule",
                        "security_group_id": "dev-sg-id",
                        "protocol": "tcp",
                        "port_range": "22,80,443,3000,8080,9000",
                        "remote_ip": "0.0.0.0/0"
                    },
                    priority=2,
                    dependencies=["3"]
                ),
                
                # Development Server
                Task(
                    id="5",
                    description="Create development server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "dev-server",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.large",  # More resources for development
                        "network_id": "dev-network-id",
                        "security_groups": ["dev-sg-id"]
                    },
                    priority=3,
                    dependencies=["2", "4"]
                ),
                
                # Database Server
                Task(
                    id="6",
                    description="Create database server for development",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "dev-db-server",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.medium",
                        "network_id": "dev-network-id",
                        "security_groups": ["dev-sg-id"]
                    },
                    priority=3,
                    dependencies=["2", "4"]
                ),
                
                # Floating IP
                Task(
                    id="7",
                    description="Create floating IP for development server",
                    agent_type="neutron",
                    parameters={
                        "action": "create_floating_ip"
                    },
                    priority=4,
                    dependencies=["5"]
                ),
                Task(
                    id="8",
                    description="Associate floating IP with development server",
                    agent_type="neutron",
                    parameters={
                        "action": "associate_floating_ip",
                        "server_id": "dev-server-id",
                        "floating_ip": "dev-floating-ip"
                    },
                    priority=4,
                    dependencies=["5", "7"]
                )
            ],
            dependencies={
                "2": ["1"],
                "3": ["2"],
                "4": ["3"],
                "5": ["2", "4"],
                "6": ["2", "4"],
                "7": ["5"],
                "8": ["5", "7"]
            }
        )
        
        # Execute the workflow
        result = await executor.execute_workflow(dev_env_workflow)
        
        print(f"\nDevelopment Environment Results:")
        print(f"Total Tasks: {result['total_tasks']}")
        print(f"Successful: {result['successful_tasks']}")
        print(f"Failed: {result['failed_tasks']}")
        print(f"Success Rate: {result['success_rate']:.2%}")
        
        if result['successful_tasks'] == result['total_tasks']:
            print("✅ Development environment created successfully!")
            print("Access your development server at the assigned floating IP")
        else:
            print("⚠️  Some tasks failed. Check the detailed results.")
        
        return result
        
    except Exception as e:
        print(f"Error executing development environment workflow: {e}")
        return None
    finally:
        await orchestrator.stop()


async def create_microservices_architecture():
    """
    Create a microservices architecture workflow.
    
    This workflow demonstrates creating multiple interconnected services:
    1. API Gateway
    2. User Service
    3. Product Service
    4. Order Service
    5. Database services
    """
    print("\n" + "="*60)
    print("CUSTOM WORKFLOW: Microservices Architecture")
    print("="*60)
    
    # Initialize components
    config_manager = ConfigManager("config.yaml")
    context_manager = ContextManager("context.json")
    openstack_wrapper = OpenStackCLIWrapper(**config_manager.get_openstack_config())
    
    orchestrator = OrchestratorAgent(
        agent_name="orchestrator",
        context_manager=context_manager,
        config_manager=config_manager,
        openstack_wrapper=openstack_wrapper
    )
    
    executor = CustomWorkflowExecutor(orchestrator)
    
    try:
        await orchestrator.start()
        
        # Define the microservices architecture workflow
        microservices_workflow = CustomWorkflow(
            name="microservices_architecture",
            description="Microservices-based application architecture",
            tasks=[
                # Network Infrastructure
                Task(
                    id="1",
                    description="Create microservices network",
                    agent_type="neutron",
                    parameters={
                        "action": "create_network",
                        "name": "microservices-network"
                    },
                    priority=1
                ),
                Task(
                    id="2",
                    description="Create microservices subnet",
                    agent_type="neutron",
                    parameters={
                        "action": "create_subnet",
                        "name": "microservices-subnet",
                        "network_id": "microservices-network-id",
                        "subnet_range": "10.1.0.0/16"
                    },
                    priority=1,
                    dependencies=["1"]
                ),
                
                # API Gateway
                Task(
                    id="3",
                    description="Create API Gateway server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "api-gateway",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.medium",
                        "network_id": "microservices-network-id"
                    },
                    priority=2,
                    dependencies=["2"]
                ),
                
                # User Service
                Task(
                    id="4",
                    description="Create User Service server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "user-service",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.small",
                        "network_id": "microservices-network-id"
                    },
                    priority=2,
                    dependencies=["2"]
                ),
                
                # Product Service
                Task(
                    id="5",
                    description="Create Product Service server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "product-service",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.small",
                        "network_id": "microservices-network-id"
                    },
                    priority=2,
                    dependencies=["2"]
                ),
                
                # Order Service
                Task(
                    id="6",
                    description="Create Order Service server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "order-service",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.small",
                        "network_id": "microservices-network-id"
                    },
                    priority=2,
                    dependencies=["2"]
                ),
                
                # Database Services
                Task(
                    id="7",
                    description="Create User Database server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "user-db",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.medium",
                        "network_id": "microservices-network-id"
                    },
                    priority=3,
                    dependencies=["2"]
                ),
                Task(
                    id="8",
                    description="Create Product Database server",
                    agent_type="nova",
                    parameters={
                        "action": "create_server",
                        "name": "product-db",
                        "image_id": "ubuntu-20.04-id",
                        "flavor_id": "m1.medium",
                        "network_id": "microservices-network-id"
                    },
                    priority=3,
                    dependencies=["2"]
                ),
                
                # Load Balancer (if available)
                Task(
                    id="9",
                    description="Create load balancer for API Gateway",
                    agent_type="neutron",
                    parameters={
                        "action": "create_load_balancer",
                        "name": "api-lb",
                        "vip_subnet_id": "microservices-subnet-id"
                    },
                    priority=4,
                    dependencies=["2", "3"]
                )
            ],
            dependencies={
                "2": ["1"],
                "3": ["2"],
                "4": ["2"],
                "5": ["2"],
                "6": ["2"],
                "7": ["2"],
                "8": ["2"],
                "9": ["2", "3"]
            }
        )
        
        # Execute the workflow
        result = await executor.execute_workflow(microservices_workflow)
        
        print(f"\nMicroservices Architecture Results:")
        print(f"Total Tasks: {result['total_tasks']}")
        print(f"Successful: {result['successful_tasks']}")
        print(f"Failed: {result['failed_tasks']}")
        print(f"Success Rate: {result['success_rate']:.2%}")
        
        if result['successful_tasks'] == result['total_tasks']:
            print("✅ Microservices architecture created successfully!")
            print("Services created:")
            print("  - API Gateway")
            print("  - User Service")
            print("  - Product Service") 
            print("  - Order Service")
            print("  - User Database")
            print("  - Product Database")
        else:
            print("⚠️  Some services failed to create. Check the detailed results.")
        
        return result
        
    except Exception as e:
        print(f"Error executing microservices architecture workflow: {e}")
        return None
    finally:
        await orchestrator.stop()


async def main():
    """Run all custom workflow examples."""
    print("MCP-Enabled Multi-Agent Framework - Custom Workflow Examples")
    print("=" * 70)
    
    try:
        # Run different workflow examples
        await create_web_application_stack()
        await create_development_environment()
        await create_microservices_architecture()
        
        print("\n" + "=" * 70)
        print("All custom workflow examples completed!")
        print("These examples demonstrate the flexibility and power of the")
        print("multi-agent framework for complex infrastructure management.")
        
    except Exception as e:
        print(f"Error running custom workflow examples: {e}")


if __name__ == "__main__":
    asyncio.run(main())