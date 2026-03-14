# MCP-Enabled Multi-Agent Framework for Enhanced Service Orchestration in OpenStack Cloud Platform

A comprehensive multi-agent framework that leverages Model Context Protocol (MCP) for enhanced service orchestration in OpenStack cloud environments.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Agents](#agents)
- [Examples](#examples)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

## Overview

This framework provides a sophisticated multi-agent system for managing OpenStack cloud resources through natural language processing and intelligent orchestration. The system uses specialized agents coordinated through a Model Context Protocol (MCP) server to handle different aspects of cloud infrastructure management.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface                           │
│                (Natural Language Input)                     │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                    Orchestrator Agent                       │
│              (Coordinates all operations)                   │
└─────────────────────┬───────────────────────────────────────┘
                      │
        ┌─────────────┼─────────────┐
        │             │             │
┌───────▼──────┐ ┌────▼────┐ ┌──────▼──────┐
│   Glance     │ │  Neutron │ │    Nova     │
│   Agent      │ │  Agent   │ │   Agent     │
│(Image Mgmt)  │ │(Network) │ │(Compute)    │
└──────────────┘ └──────────┘ └─────────────┘
        │             │             │
        └─────────────┼─────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                 MCP Context Server                          │
│              (Shared State Management)                      │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│              OpenStack CLI Wrapper                          │
│              (OpenStack API Integration)                    │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                   OpenStack Cloud                           │
│              (Nova, Neutron, Glance, etc.)                  │
└─────────────────────────────────────────────────────────────┘
```

## Features

### Core Features

- **Multi-Agent Architecture**: Specialized agents for different OpenStack services
- **Model Context Protocol (MCP)**: Shared context management for agent coordination
- **Natural Language Processing**: Convert natural language to infrastructure commands
- **Intelligent Orchestration**: Automated workflow execution with dependency management
- **Real-time Monitoring**: Live status tracking and error handling
- **Caching System**: Optimized performance through intelligent caching
- **Configuration Management**: Flexible configuration with environment variable support

### Agent Capabilities

#### Orchestrator Agent
- Workflow coordination and task management
- Dependency resolution and priority handling
- Cross-agent communication and state synchronization
- Infrastructure workflow execution

#### Glance Agent (Image Management)
- List, create, delete, and manage OpenStack images
- Image property management and metadata handling
- Image caching for improved performance
- Image validation and format support

#### Neutron Agent (Network Management)
- Network, subnet, and port management
- Security group configuration
- Floating IP management
- Network topology visualization

#### Nova Agent (Compute Management)
- Server lifecycle management (create, start, stop, delete)
- Flavor and keypair management
- Server state monitoring and health checks
- Resource allocation and optimization

## Prerequisites

- Python 3.8 or higher
- OpenStack environment with CLI access
- OpenStack credentials and authentication
- Network access to OpenStack API endpoints

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd multi-agent-framework
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Create Configuration

```bash
python main.py --create-config
```

This creates a `config.yaml` file with default settings.

## Configuration

### Basic Configuration

Edit the `config.yaml` file to configure your OpenStack credentials:

```yaml
openstack:
  auth_url: "https://your-openstack-auth-url:5000/v3"
  username: "your-username"
  password: "your-password"
  project_name: "your-project-name"
  project_domain_name: "default"
  user_domain_name: "default"
  region_name: "RegionOne"
  timeout: 300

mcp:
  host: "localhost"
  port: 8765
  context_file: "context.json"

logging:
  level: "INFO"
  file: "multi_agent_framework.log"

agents:
  orchestrator:
    max_concurrent_tasks: 3
    task_timeout: 300
    prompt_template: "You are an orchestrator agent..."
  
  glance:
    cache_timeout: 300
    max_concurrent_operations: 5
  
  neutron:
    cache_timeout: 300
    max_concurrent_operations: 5
  
  nova:
    cache_timeout: 300
    max_concurrent_operations: 5
    server_action_timeout: 600
```

### Environment Variables

You can also configure using environment variables:

```bash
export OS_AUTH_URL="https://your-openstack-auth-url:5000/v3"
export OS_USERNAME="your-username"
export OS_PASSWORD="your-password"
export OS_PROJECT_NAME="your-project-name"
export OS_PROJECT_DOMAIN_NAME="default"
export OS_USER_DOMAIN_NAME="default"
export OS_REGION_NAME="RegionOne"
export MCP_HOST="localhost"
export MCP_PORT="8765"
export LOG_LEVEL="INFO"
```

## Usage

### Basic Usage

Start the framework:

```bash
python main.py
```

Start with a custom configuration:

```bash
python main.py --config /path/to/config.yaml
```

### Demo Mode

Run a demonstration workflow:

```bash
python main.py --demo --server-name "test-server" --network-name "test-network"
```

### Command Line Options

```bash
python main.py --help

usage: main.py [-h] [--config CONFIG] [--create-config] [--demo]
               [--server-name SERVER_NAME] [--network-name NETWORK_NAME]
               [--subnet-cidr SUBNET_CIDR]

MCP-Enabled Multi-Agent Framework for OpenStack

optional arguments:
  -h, --help            show this help message and exit
  --config CONFIG, -c CONFIG
                        Configuration file path
  --create-config       Create default configuration file
  --demo                Run a demonstration workflow
  --server-name SERVER_NAME
                        Server name for demo workflow
  --network-name NETWORK_NAME
                        Network name for demo workflow
  --subnet-cidr SUBNET_CIDR
                        Subnet CIDR for demo workflow
```

## Agents

### Orchestrator Agent

The orchestrator agent coordinates all operations and manages workflows.

```python
from agents.orchestrator import OrchestratorAgent

# Create orchestrator
orchestrator = OrchestratorAgent(
    agent_name="orchestrator",
    context_manager=context_manager,
    config_manager=config_manager,
    openstack_wrapper=openstack_wrapper
)

# Start agent
await orchestrator.start()

# Execute infrastructure workflow
results = await orchestrator.create_infrastructure_workflow(
    server_name="web-server",
    image_name="ubuntu-20.04",
    flavor_name="m1.small",
    network_name="private",
    subnet_cidr="192.168.1.0/24"
)
```

### Glance Agent

The Glance agent handles image management operations.

```python
from agents.glance_agent import GlanceAgent

# Create Glance agent
glance = GlanceAgent(
    agent_name="glance",
    context_manager=context_manager,
    config_manager=config_manager,
    openstack_wrapper=openstack_wrapper
)

# List images
result = await glance.handle_request({
    "action": "list_images",
    "parameters": {},
    "request_id": "list_images_001"
})

# Create image
result = await glance.handle_request({
    "action": "create_image",
    "parameters": {
        "name": "my-image",
        "file_path": "/path/to/image.qcow2"
    },
    "request_id": "create_image_001"
})
```

### Neutron Agent

The Neutron agent manages network resources.

```python
from agents.neutron_agent import NeutronAgent

# Create Neutron agent
neutron = NeutronAgent(
    agent_name="neutron",
    context_manager=context_manager,
    config_manager=config_manager,
    openstack_wrapper=openstack_wrapper
)

# Create network
result = await neutron.handle_request({
    "action": "create_network",
    "parameters": {
        "name": "private-network"
    },
    "request_id": "create_network_001"
})

# Create subnet
result = await neutron.handle_request({
    "action": "create_subnet",
    "parameters": {
        "name": "private-subnet",
        "network_id": "network-id",
        "subnet_range": "192.168.1.0/24"
    },
    "request_id": "create_subnet_001"
})
```

### Nova Agent

The Nova agent manages compute resources.

```python
from agents.nova_agent import NovaAgent

# Create Nova agent
nova = NovaAgent(
    agent_name="nova",
    context_manager=context_manager,
    config_manager=config_manager,
    openstack_wrapper=openstack_wrapper
)

# Create server
result = await nova.handle_request({
    "action": "create_server",
    "parameters": {
        "name": "web-server",
        "image_id": "image-id",
        "flavor_id": "flavor-id",
        "network_id": "network-id"
    },
    "request_id": "create_server_001"
})

# Start server
result = await nova.handle_request({
    "action": "start_server",
    "parameters": {
        "server_id": "server-id"
    },
    "request_id": "start_server_001"
})
```

## Examples

### Complete Infrastructure Deployment

```python
import asyncio
from main import MultiAgentFramework

async def deploy_infrastructure():
    # Initialize framework
    framework = MultiAgentFramework("config.yaml")
    
    # Start framework
    await framework.start()
    
    try:
        # Execute complete workflow
        result = await framework.execute_infrastructure_workflow(
            server_name="web-server",
            image_name="ubuntu-20.04",
            flavor_name="m1.small",
            network_name="private-network",
            subnet_cidr="192.168.100.0/24"
        )
        
        print(f"Deployment completed: {result}")
        
    finally:
        # Stop framework
        await framework.stop()

# Run deployment
asyncio.run(deploy_infrastructure())
```

### Custom Agent Workflow

```python
import asyncio
from agents.orchestrator import Task, OrchestratorAgent

async def custom_workflow():
    # Create orchestrator
    orchestrator = OrchestratorAgent(...)
    await orchestrator.start()
    
    try:
        # Define custom tasks
        tasks = [
            Task(
                id="1",
                description="Create network",
                agent_type="neutron",
                parameters={
                    "action": "create_network",
                    "name": "custom-network"
                },
                priority=1
            ),
            Task(
                id="2",
                description="Create subnet",
                agent_type="neutron",
                parameters={
                    "action": "create_subnet",
                    "name": "custom-subnet",
                    "network_id": "network-id",
                    "subnet_range": "10.0.0.0/24"
                },
                priority=1,
                dependencies=["1"]
            ),
            Task(
                id="3",
                description="Create server",
                agent_type="nova",
                parameters={
                    "action": "create_server",
                    "name": "custom-server",
                    "image_id": "image-id",
                    "flavor_id": "flavor-id",
                    "network_id": "network-id"
                },
                priority=2,
                dependencies=["2"]
            )
        ]
        
        # Execute workflow
        results = await orchestrator.execute_workflow(tasks)
        
        # Check results
        for task_id, result in results.items():
            print(f"Task {task_id}: {'SUCCESS' if result.success else 'FAILED'}")
            
    finally:
        await orchestrator.stop()

# Run custom workflow
asyncio.run(custom_workflow())
```

## Development

### Project Structure

```
multi-agent-framework/
├── main.py                    # Main entry point
├── requirements.txt           # Python dependencies
├── config.yaml               # Default configuration
├── README.md                 # This file
├── agents/                   # Agent implementations
│   ├── __init__.py
│   ├── orchestrator.py       # Orchestrator agent
│   ├── glance_agent.py       # Glance (image) agent
│   ├── neutron_agent.py      # Neutron (network) agent
│   └── nova_agent.py         # Nova (compute) agent
├── mcp/                      # Model Context Protocol
│   ├── __init__.py
│   ├── context_manager.py    # Context management
│   └── context_server.py     # MCP server implementation
├── openstack/                # OpenStack integration
│   ├── __init__.py
│   ├── cli_wrapper.py        # OpenStack CLI wrapper
│   └── commands.py           # OpenStack command definitions
├── utils/                    # Utility modules
│   ├── __init__.py
│   ├── logger.py             # Logging configuration
│   └── config.py             # Configuration management
└── examples/                 # Example usage and test cases
    ├── __init__.py
    ├── basic_usage.py        # Basic usage examples
    ├── custom_workflow.py    # Custom workflow examples
    └── demo.py              # Demonstration script
```

### Adding New Agents

1. Create a new agent file in the `agents/` directory
2. Implement the agent class following the existing pattern
3. Add the agent to the `MultiAgentFramework._init_agents()` method
4. Update the configuration schema if needed

### Testing

```bash
# Run basic tests
python -m pytest tests/

# Run with coverage
python -m pytest tests/ --cov=agents --cov=mcp --cov=openstack --cov=utils
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For support and questions:

- Create an issue on GitHub
- Join our community discussions
- Check the documentation in the `docs/` directory

## Contributing Organizations

This framework was developed as part of research into enhanced service orchestration in OpenStack cloud platforms using multi-agent systems and Model Context Protocol.