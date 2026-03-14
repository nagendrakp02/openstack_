"""
Orchestrator Agent for Multi-Agent Framework

This module provides the Orchestrator agent that coordinates
other specialized agents and manages the overall workflow.
"""

import asyncio
import json
import logging
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from pathlib import Path

from mcp.context_manager import ContextManager
from openstack.cli_wrapper import OpenStackCLIWrapper
from utils.logger import AgentLogger
from utils.config import ConfigManager

logger = logging.getLogger(__name__)


@dataclass
class Task:
    """Represents a task for the orchestrator."""
    id: str
    description: str
    agent_type: str
    parameters: Dict[str, Any]
    priority: int = 1
    dependencies: List[str] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []


@dataclass
class TaskResult:
    """Represents the result of a task."""
    task_id: str
    success: bool
    data: Optional[Dict[str, Any]]
    error: Optional[str]
    agent_name: str
    execution_time: float


class OrchestratorAgent:
    """Orchestrator agent that coordinates specialized agents."""
    
    def __init__(self, 
                 agent_name: str,
                 context_manager: ContextManager,
                 config_manager: ConfigManager,
                 openstack_wrapper: OpenStackCLIWrapper):
        """
        Initialize the orchestrator agent.
        
        Args:
            agent_name: Name of the orchestrator agent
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
        self.tasks: Dict[str, Task] = {}
        self.task_results: Dict[str, TaskResult] = {}
        self.active_agents: Dict[str, str] = {}  # agent_type -> agent_name
        self.is_running = False
        
        # Configuration
        self.max_concurrent_tasks = self.config_manager.get('agents.orchestrator.max_concurrent_tasks', 3)
        self.task_timeout = self.config_manager.get('agents.orchestrator.task_timeout', 300)
        
        self.logger.info(f"Orchestrator agent initialized with name: {agent_name}")
    
    async def start(self):
        """Start the orchestrator agent."""
        if self.is_running:
            self.logger.warning("Orchestrator is already running")
            return
        
        self.is_running = True
        await self.context_manager.update_agent_state(
            self.agent_name, 
            {"status": "running", "tasks_completed": 0, "tasks_failed": 0}
        )
        self.logger.info("Orchestrator agent started")
    
    async def stop(self):
        """Stop the orchestrator agent."""
        self.is_running = False
        await self.context_manager.update_agent_state(
            self.agent_name, 
            {"status": "stopped", "tasks_completed": len([r for r in self.task_results.values() if r.success]),
             "tasks_failed": len([r for r in self.task_results.values() if not r.success])}
        )
        self.logger.info("Orchestrator agent stopped")
    
    async def add_task(self, task: Task):
        """Add a task to the orchestrator."""
        self.tasks[task.id] = task
        await self.context_manager.add_conversation_message(
            self.agent_name, 
            f"Added task {task.id}: {task.description}"
        )
        self.logger.info(f"Added task: {task.id} - {task.description}")
    
    async def execute_workflow(self, tasks: List[Task]) -> Dict[str, TaskResult]:
        """
        Execute a workflow of tasks.
        
        Args:
            tasks: List of tasks to execute
            
        Returns:
            Dictionary of task results
        """
        # Add all tasks to the orchestrator
        for task in tasks:
            await self.add_task(task)
        
        # Execute tasks based on dependencies and priority
        return await self._execute_tasks()
    
    async def _execute_tasks(self) -> Dict[str, TaskResult]:
        """Execute tasks with dependency and priority management."""
        completed_tasks = set()
        failed_tasks = set()
        results = {}
        
        # Get tasks sorted by priority and dependencies
        sorted_tasks = self._sort_tasks_by_dependencies()
        
        while sorted_tasks and self.is_running:
            ready_tasks = self._get_ready_tasks(sorted_tasks, completed_tasks, failed_tasks)
            
            if not ready_tasks:
                self.logger.warning("No tasks are ready to execute - possible dependency cycle")
                break
            
            # Execute ready tasks concurrently (up to max_concurrent_tasks)
            semaphore = asyncio.Semaphore(self.max_concurrent_tasks)
            
            async def execute_task_with_semaphore(task: Task):
                async with semaphore:
                    return await self._execute_single_task(task)
            
            task_coroutines = [execute_task_with_semaphore(task) for task in ready_tasks]
            task_results = await asyncio.gather(*task_coroutines, return_exceptions=True)
            
            # Process results
            for i, task in enumerate(ready_tasks):
                if isinstance(task_results[i], Exception):
                    self.logger.error(f"Task {task.id} failed with exception: {task_results[i]}")
                    result = TaskResult(
                        task_id=task.id,
                        success=False,
                        data=None,
                        error=str(task_results[i]),
                        agent_name="orchestrator",
                        execution_time=0
                    )
                else:
                    result = task_results[i]
                
                results[task.id] = result
                self.task_results[task.id] = result
                
                if result.success:
                    completed_tasks.add(task.id)
                    self.logger.info(f"Task {task.id} completed successfully")
                else:
                    failed_tasks.add(task.id)
                    self.logger.error(f"Task {task.id} failed: {result.error}")
                
                # Update context with task result
                await self.context_manager.update_shared_state(
                    f"task_result_{task.id}", 
                    {"success": result.success, "data": result.data, "error": result.error}
                )
        
        return results
    
    def _sort_tasks_by_dependencies(self) -> List[Task]:
        """Sort tasks based on dependencies and priority."""
        # Simple topological sort with priority consideration
        sorted_tasks = []
        visited = set()
        temp_visited = set()
        
        def visit(task_id: str):
            if task_id in temp_visited:
                raise ValueError(f"Dependency cycle detected involving task {task_id}")
            
            if task_id not in visited:
                temp_visited.add(task_id)
                task = self.tasks[task_id]
                
                for dep_id in task.dependencies:
                    if dep_id in self.tasks:
                        visit(dep_id)
                
                temp_visited.remove(task_id)
                visited.add(task_id)
                sorted_tasks.append(task)
        
        for task_id in self.tasks:
            if task_id not in visited:
                visit(task_id)
        
        # Sort by priority (higher priority first)
        sorted_tasks.sort(key=lambda t: t.priority, reverse=True)
        
        return sorted_tasks
    
    def _get_ready_tasks(self, tasks: List[Task], completed: set, failed: set) -> List[Task]:
        """Get tasks that are ready to execute."""
        ready_tasks = []
        
        for task in tasks:
            if task.id in completed or task.id in failed:
                continue
            
            # Check if all dependencies are completed
            dependencies_met = all(dep_id in completed for dep_id in task.dependencies)
            
            if dependencies_met:
                ready_tasks.append(task)
        
        return ready_tasks
    
    async def _execute_single_task(self, task: Task) -> TaskResult:
        """Execute a single task."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            self.logger.action(f"Executing task {task.id}", {
                "description": task.description,
                "agent_type": task.agent_type,
                "parameters": task.parameters
            })
            
            # Route task to appropriate agent
            result = await self._route_task_to_agent(task)
            
            execution_time = asyncio.get_event_loop().time() - start_time
            
            return TaskResult(
                task_id=task.id,
                success=result["success"],
                data=result.get("data"),
                error=result.get("error"),
                agent_name=result.get("agent_name", "unknown"),
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            self.logger.error(f"Task {task.id} failed with exception: {e}")
            
            return TaskResult(
                task_id=task.id,
                success=False,
                data=None,
                error=str(e),
                agent_name="orchestrator",
                execution_time=execution_time
            )
    
    async def _route_task_to_agent(self, task: Task) -> Dict[str, Any]:
        """Route task to appropriate specialized agent."""
        if task.agent_type == "glance":
            return await self._execute_glance_task(task)
        elif task.agent_type == "neutron":
            return await self._execute_neutron_task(task)
        elif task.agent_type == "nova":
            return await self._execute_nova_task(task)
        elif task.agent_type == "orchestrator":
            return await self._execute_orchestrator_task(task)
        else:
            raise ValueError(f"Unknown agent type: {task.agent_type}")
    
    async def _execute_glance_task(self, task: Task) -> Dict[str, Any]:
        """Execute a Glance (image management) task."""
        action = task.parameters.get("action")
        
        if action == "list_images":
            result = await self.openstack_wrapper.list_images(**task.parameters.get("kwargs", {}))
        elif action == "show_image":
            image_id = task.parameters.get("image_id")
            result = await self.openstack_wrapper.show_image(image_id)
        elif action == "create_image":
            name = task.parameters.get("name")
            file_path = task.parameters.get("file_path")
            result = await self.openstack_wrapper.create_image(name, file_path, **task.parameters.get("kwargs", {}))
        elif action == "delete_image":
            image_id = task.parameters.get("image_id")
            result = await self.openstack_wrapper.delete_image(image_id)
        else:
            raise ValueError(f"Unknown Glance action: {action}")
        
        return {
            "success": result.success,
            "data": self._parse_result_data(result),
            "error": result.stderr if not result.success else None,
            "agent_name": "glance_agent"
        }
    
    async def _execute_neutron_task(self, task: Task) -> Dict[str, Any]:
        """Execute a Neutron (network management) task."""
        action = task.parameters.get("action")
        
        if action == "list_networks":
            result = await self.openstack_wrapper.list_networks(**task.parameters.get("kwargs", {}))
        elif action == "show_network":
            network_id = task.parameters.get("network_id")
            result = await self.openstack_wrapper.show_network(network_id)
        elif action == "create_network":
            name = task.parameters.get("name")
            result = await self.openstack_wrapper.create_network(name, **task.parameters.get("kwargs", {}))
        elif action == "delete_network":
            network_id = task.parameters.get("network_id")
            result = await self.openstack_wrapper.delete_network(network_id)
        elif action == "list_subnets":
            result = await self.openstack_wrapper.list_subnets(**task.parameters.get("kwargs", {}))
        elif action == "create_subnet":
            name = task.parameters.get("name")
            network_id = task.parameters.get("network_id")
            subnet_range = task.parameters.get("subnet_range")
            result = await self.openstack_wrapper.create_subnet(name, network_id, subnet_range, **task.parameters.get("kwargs", {}))
        else:
            raise ValueError(f"Unknown Neutron action: {action}")
        
        return {
            "success": result.success,
            "data": self._parse_result_data(result),
            "error": result.stderr if not result.success else None,
            "agent_name": "neutron_agent"
        }
    
    async def _execute_nova_task(self, task: Task) -> Dict[str, Any]:
        """Execute a Nova (compute management) task."""
        action = task.parameters.get("action")
        
        if action == "list_servers":
            result = await self.openstack_wrapper.list_servers(**task.parameters.get("kwargs", {}))
        elif action == "show_server":
            server_id = task.parameters.get("server_id")
            result = await self.openstack_wrapper.show_server(server_id)
        elif action == "create_server":
            name = task.parameters.get("name")
            image_id = task.parameters.get("image_id")
            flavor_id = task.parameters.get("flavor_id")
            network_id = task.parameters.get("network_id")
            result = await self.openstack_wrapper.create_server(name, image_id, flavor_id, network_id, **task.parameters.get("kwargs", {}))
        elif action == "delete_server":
            server_id = task.parameters.get("server_id")
            result = await self.openstack_wrapper.delete_server(server_id, **task.parameters.get("kwargs", {}))
        elif action == "list_flavors":
            result = await self.openstack_wrapper.list_flavors(**task.parameters.get("kwargs", {}))
        elif action == "show_flavor":
            flavor_id = task.parameters.get("flavor_id")
            result = await self.openstack_wrapper.show_flavor(flavor_id)
        else:
            raise ValueError(f"Unknown Nova action: {action}")
        
        return {
            "success": result.success,
            "data": self._parse_result_data(result),
            "error": result.stderr if not result.success else None,
            "agent_name": "nova_agent"
        }
    
    async def _execute_orchestrator_task(self, task: Task) -> Dict[str, Any]:
        """Execute an orchestrator-specific task."""
        action = task.parameters.get("action")
        
        if action == "get_context_summary":
            summary = await self.context_manager.get_context_summary()
            return {"success": True, "data": summary, "agent_name": self.agent_name}
        elif action == "get_task_results":
            return {"success": True, "data": {k: v.__dict__ for k, v in self.task_results.items()}, "agent_name": self.agent_name}
        elif action == "clear_context":
            await self.context_manager.clear_context()
            return {"success": True, "data": {"message": "Context cleared"}, "agent_name": self.agent_name}
        else:
            raise ValueError(f"Unknown orchestrator action: {action}")
    
    def _parse_result_data(self, result) -> Optional[Dict[str, Any]]:
        """Parse result data from OpenStack CLI wrapper."""
        if result.success and result.stdout:
            try:
                return json.loads(result.stdout)
            except json.JSONDecodeError:
                return {"output": result.stdout}
        return None
    
    async def get_workflow_status(self) -> Dict[str, Any]:
        """Get the current workflow execution status."""
        total_tasks = len(self.tasks)
        completed_tasks = len([r for r in self.task_results.values() if r.success])
        failed_tasks = len([r for r in self.task_results.values() if not r.success])
        pending_tasks = total_tasks - completed_tasks - failed_tasks
        
        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "failed_tasks": failed_tasks,
            "pending_tasks": pending_tasks,
            "success_rate": completed_tasks / total_tasks if total_tasks > 0 else 0,
            "is_running": self.is_running,
            "task_results": {k: v.__dict__ for k, v in self.task_results.items()}
        }
    
    async def create_infrastructure_workflow(self, 
                                           server_name: str,
                                           image_name: str,
                                           flavor_name: str,
                                           network_name: str,
                                           subnet_cidr: str) -> Dict[str, TaskResult]:
        """
        Create a complete infrastructure workflow.
        
        Args:
            server_name: Name of the server to create
            image_name: Name of the image to use
            flavor_name: Name of the flavor to use
            network_name: Name of the network to create
            subnet_cidr: CIDR for the subnet
            
        Returns:
            Dictionary of task results
        """
        # Define tasks for infrastructure creation
        tasks = [
            Task(
                id="1",
                description=f"Create network {network_name}",
                agent_type="neutron",
                parameters={
                    "action": "create_network",
                    "name": network_name
                },
                priority=1
            ),
            Task(
                id="2", 
                description=f"Create subnet {subnet_cidr} in network {network_name}",
                agent_type="neutron",
                parameters={
                    "action": "create_subnet",
                    "name": f"{network_name}-subnet",
                    "network_id": f"$(openstack network show {network_name} -f value -c id)",
                    "subnet_range": subnet_cidr
                },
                priority=1,
                dependencies=["1"]
            ),
            Task(
                id="3",
                description=f"Create server {server_name}",
                agent_type="nova", 
                parameters={
                    "action": "create_server",
                    "name": server_name,
                    "image_id": f"$(openstack image show {image_name} -f value -c id)",
                    "flavor_id": f"$(openstack flavor show {flavor_name} -f value -c id)",
                    "network_id": f"$(openstack network show {network_name} -f value -c id)"
                },
                priority=2,
                dependencies=["2"]
            )
        ]
        
        self.logger.info(f"Starting infrastructure workflow for server: {server_name}")
        return await self.execute_workflow(tasks)