"""
Main Orchestration Entry Point for MCP-Enabled Multi-Agent Framework

This module provides the main entry point for the multi-agent framework,
coordinating the MCP context server, configuration management, and
agent orchestration.
"""

import asyncio
import logging
import sys
import signal
import argparse
from pathlib import Path
from typing import Dict, Any, Optional

from mcp.context_server import ContextServer
from utils.logger import setup_logging, get_logger
from utils.config import ConfigManager, create_default_config
from agents.orchestrator import OrchestratorAgent
from agents.glance_agent import GlanceAgent
from agents.neutron_agent import NeutronAgent
from agents.nova_agent import NovaAgent
from openstack.cli_wrapper import OpenStackCLIWrapper

logger = get_logger(__name__)


class MultiAgentFramework:
    """Main multi-agent framework orchestrator."""
    
    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize the multi-agent framework.
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file
        self.config_manager = ConfigManager(config_file)
        self.context_server = None
        self.openstack_wrapper = None
        self.agents = {}
        self.is_running = False
        
        # Set up logging
        log_level = self.config_manager.get('logging.level', 'INFO')
        log_file = self.config_manager.get('logging.file')
        setup_logging(log_level, log_file)
        
        logger.info("Multi-Agent Framework initialized")
    
    async def start(self):
        """Start the multi-agent framework."""
        if self.is_running:
            logger.warning("Framework is already running")
            return
        
        try:
            # Validate configuration
            if not self.config_manager.validate_config():
                logger.error("Configuration validation failed")
                return False
            
            logger.info("Starting Multi-Agent Framework...")
            
            # Start MCP context server
            await self._start_context_server()
            
            # Initialize OpenStack CLI wrapper
            await self._init_openstack_wrapper()
            
            # Initialize agents
            await self._init_agents()
            
            # Start all agents
            await self._start_agents()
            
            self.is_running = True
            logger.info("Multi-Agent Framework started successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start framework: {e}")
            await self.stop()
            return False
    
    async def stop(self):
        """Stop the multi-agent framework."""
        if not self.is_running:
            logger.warning("Framework is not running")
            return
        
        logger.info("Stopping Multi-Agent Framework...")
        
        try:
            # Stop all agents
            await self._stop_agents()
            
            # Stop context server
            if self.context_server:
                await self.context_server.stop()
            
            self.is_running = False
            logger.info("Multi-Agent Framework stopped successfully")
            
        except Exception as e:
            logger.error(f"Error stopping framework: {e}")
    
    async def _start_context_server(self):
        """Start the MCP context server."""
        mcp_config = self.config_manager.get_mcp_config()
        host = mcp_config.get('host', 'localhost')
        port = mcp_config.get('port', 8765)
        context_file = mcp_config.get('context_file')
        
        self.context_server = ContextServer(host, port, context_file)
        self.context_server.start_background()
        logger.info(f"MCP Context Server started on {host}:{port}")
    
    async def _init_openstack_wrapper(self):
        """Initialize OpenStack CLI wrapper."""
        openstack_config = self.config_manager.get_openstack_config()
        
        self.openstack_wrapper = OpenStackCLIWrapper(
            auth_url=openstack_config.get('auth_url'),
            username=openstack_config.get('username'),
            password=openstack_config.get('password'),
            project_name=openstack_config.get('project_name'),
            user_domain_name=openstack_config.get('user_domain_name'),
            project_domain_name=openstack_config.get('project_domain_name'),
            region_name=openstack_config.get('region_name')
        )
        
        # Test authentication
        auth_result = await self.openstack_wrapper.check_authentication()
        if not auth_result.success:
            logger.error(f"OpenStack authentication failed: {auth_result.stderr}")
            raise Exception("OpenStack authentication failed")
        
        logger.info("OpenStack CLI wrapper initialized successfully")
    
    async def _init_agents(self):
        """Initialize all agents."""
        # Initialize Orchestrator Agent
        orchestrator = OrchestratorAgent(
            agent_name="orchestrator",
            context_manager=self.context_server.context_manager,
            config_manager=self.config_manager,
            openstack_wrapper=self.openstack_wrapper
        )
        self.agents["orchestrator"] = orchestrator
        
        # Initialize Glance Agent
        glance = GlanceAgent(
            agent_name="glance",
            context_manager=self.context_server.context_manager,
            config_manager=self.config_manager,
            openstack_wrapper=self.openstack_wrapper
        )
        self.agents["glance"] = glance
        
        # Initialize Neutron Agent
        neutron = NeutronAgent(
            agent_name="neutron",
            context_manager=self.context_server.context_manager,
            config_manager=self.config_manager,
            openstack_wrapper=self.openstack_wrapper
        )
        self.agents["neutron"] = neutron
        
        # Initialize Nova Agent
        nova = NovaAgent(
            agent_name="nova",
            context_manager=self.context_server.context_manager,
            config_manager=self.config_manager,
            openstack_wrapper=self.openstack_wrapper
        )
        self.agents["nova"] = nova
        
        logger.info("All agents initialized successfully")
    
    async def _start_agents(self):
        """Start all agents."""
        for agent_name, agent in self.agents.items():
            await agent.start()
            logger.info(f"Agent {agent_name} started")
    
    async def _stop_agents(self):
        """Stop all agents."""
        for agent_name, agent in self.agents.items():
            await agent.stop()
            logger.info(f"Agent {agent_name} stopped")
    
    def get_agent(self, agent_name: str):
        """Get an agent by name."""
        return self.agents.get(agent_name)
    
    async def get_framework_status(self) -> Dict[str, Any]:
        """Get the current status of the framework."""
        status = {
            "framework_running": self.is_running,
            "context_server": {
                "host": self.config_manager.get('mcp.host', 'localhost'),
                "port": self.config_manager.get('mcp.port', 8765),
                "running": self.context_server._running if self.context_server else False
            },
            "openstack": {
                "auth_url": self.config_manager.get('openstack.auth_url', 'Not set'),
                "username": self.config_manager.get('openstack.username', 'Not set'),
                "project_name": self.config_manager.get('openstack.project_name', 'Not set')
            },
            "agents": {}
        }
        
        for agent_name, agent in self.agents.items():
            if hasattr(agent, 'get_agent_status'):
                status["agents"][agent_name] = await agent.get_agent_status()
        
        return status
    
    async def execute_infrastructure_workflow(self, 
                                            server_name: str,
                                            image_name: str,
                                            flavor_name: str,
                                            network_name: str,
                                            subnet_cidr: str) -> Dict[str, Any]:
        """
        Execute a complete infrastructure workflow.
        
        Args:
            server_name: Name of the server to create
            image_name: Name of the image to use
            flavor_name: Name of the flavor to use
            network_name: Name of the network to create
            subnet_cidr: CIDR for the subnet
            
        Returns:
            Workflow execution results
        """
        orchestrator = self.get_agent("orchestrator")
        if not orchestrator:
            raise Exception("Orchestrator agent not found")
        
        results = await orchestrator.create_infrastructure_workflow(
            server_name, image_name, flavor_name, network_name, subnet_cidr
        )
        
        return {
            "workflow_completed": all(r.success for r in results.values()),
            "results": {k: v.__dict__ for k, v in results.items()},
            "summary": {
                "total_tasks": len(results),
                "successful_tasks": len([r for r in results.values() if r.success]),
                "failed_tasks": len([r for r in results.values() if not r.success])
            }
        }


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="MCP-Enabled Multi-Agent Framework for OpenStack")
    parser.add_argument("--config", "-c", help="Configuration file path", default="config.yaml")
    parser.add_argument("--create-config", action="store_true", help="Create default configuration file")
    parser.add_argument("--demo", action="store_true", help="Run a demonstration workflow")
    parser.add_argument("--server-name", help="Server name for demo workflow", default="demo-server")
    parser.add_argument("--network-name", help="Network name for demo workflow", default="demo-network")
    parser.add_argument("--subnet-cidr", help="Subnet CIDR for demo workflow", default="192.168.100.0/24")
    
    args = parser.parse_args()
    
    # Create default config if requested
    if args.create_config:
        create_default_config(args.config)
        print(f"Default configuration created at {args.config}")
        print("Please update the configuration with your OpenStack credentials and settings.")
        return
    
    # Initialize framework
    framework = MultiAgentFramework(args.config)
    
    # Set up signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        asyncio.create_task(framework.stop())
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Start framework
        success = await framework.start()
        if not success:
            logger.error("Failed to start framework")
            sys.exit(1)
        
        logger.info("Framework is running. Press Ctrl+C to stop.")
        
        # Run demo workflow if requested
        if args.demo:
            logger.info("Running demonstration workflow...")
            
            try:
                # First check if we have the required resources
                glance_agent = framework.get_agent("glance")
                neutron_agent = framework.get_agent("neutron")
                nova_agent = framework.get_agent("nova")
                
                # List available images and flavors
                from agents.glance_agent import ImageRequest
                from agents.nova_agent import ComputeRequest
                
                images_result = await glance_agent.handle_request(ImageRequest(
                    action="list_images",
                    parameters={},
                    request_id="demo_images"
                ))
                
                flavors_result = await nova_agent.handle_request(ComputeRequest(
                    action="list_flavors",
                    parameters={},
                    request_id="demo_flavors"
                ))
                
                if images_result.success and flavors_result.success:
                    images = images_result.data if isinstance(images_result.data, list) else []
                    flavors = flavors_result.data if isinstance(flavors_result.data, list) else []
                    
                    if images and flavors:
                        # Use first available image and flavor
                        image_name = images[0].get('Name', images[0].get('name', ''))
                        flavor_name = flavors[0].get('Name', flavors[0].get('name', ''))
                        
                        logger.info(f"Using image: {image_name}")
                        logger.info(f"Using flavor: {flavor_name}")
                        
                        # Execute workflow
                        workflow_result = await framework.execute_infrastructure_workflow(
                            args.server_name,
                            image_name,
                            flavor_name,
                            args.network_name,
                            args.subnet_cidr
                        )
                        
                        logger.info(f"Workflow completed: {workflow_result}")
                    else:
                        logger.warning("No images or flavors available for demo")
                else:
                    logger.error("Failed to retrieve images or flavors for demo")
                    
            except Exception as e:
                logger.error(f"Demo workflow failed: {e}")
        
        # Keep running until interrupted
        while framework.is_running:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Framework error: {e}")
    finally:
        await framework.stop()
        logger.info("Framework shutdown complete")


if __name__ == "__main__":
    asyncio.run(main())