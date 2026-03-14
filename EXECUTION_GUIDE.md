# Intent-Driven OpenStack Deployment System - Execution Guide

## 🚀 Quick Start Commands

### **1. Environment Setup**

```bash
# Navigate to project directory
cd /home/nagendra/Desktop/Updated

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### **2. Configuration Check**

```bash
# Verify OpenStack configuration
cat config.yaml
```

Ensure your OpenStack credentials are correct:
```yaml
openstack:
  auth_url: "http://10.0.2.15/identity"
  username: "admin"
  password: "stack"
  project_name: "demo"
  user_domain_name: "default"
  project_domain_name: "default"
  region_name: "RegionOne"
```

### **3. Test Framework Functionality**

```bash
# Test basic framework operations
python test_framework.py

# Run comprehensive validation
python test_full_functionality.py
```

### **4. Run Intent-Driven System**

#### **Option A: Test with Specific Prompts**
```bash
# Test with example prompts
python intent_driven_deployment.py --prompt "Deploy an Ubuntu VM with flavor m1.small connected to a private network."

python intent_driven_deployment.py --prompt "Create a virtual machine named test-vm using Ubuntu 22.04 and attach it to a private network."

python intent_driven_deployment.py --prompt "Deploy two Ubuntu servers with flavor m1.small connected to a network named research-net."
```

#### **Option B: Interactive Mode**
```bash
# Start interactive session
python intent_driven_deployment.py

# Then enter prompts when prompted:
# Enter deployment request: Deploy an Ubuntu VM with flavor m1.small connected to a private network.
# Enter deployment request: Create three CentOS servers with m1.medium flavor on the management network.
# Enter deployment request: exit
```

### **5. Run Complete Demonstration**

```bash
# Run the complete working demonstration (no OpenStack required)
python DEMO_INTENT_SYSTEM.py
```

### **6. Production Deployment**

```bash
# Deploy to production (requires root/sudo)
sudo ./deploy.sh
```

## 📋 Complete Command Reference

### **Basic Operations**

```bash
# Check project structure
ls -la

# View README
cat README.md

# View deployment guide
cat DEPLOYMENT_GUIDE.md

# View validation report
cat VALIDATION_REPORT.md

# View intent system summary
cat INTENT_SYSTEM_SUMMARY.md
```

### **Framework Testing**

```bash
# Test framework initialization
python -c "from main import MultiAgentFramework; f = MultiAgentFramework('config.yaml'); print('Framework loaded successfully')"

# Test MCP context server
python -c "from mcp.context_server import ContextServer; print('MCP server ready')"

# Test OpenStack CLI integration
python -c "from openstack.cli_wrapper import OpenStackCLI; cli = OpenStackCLI(); print('OpenStack CLI ready')"
```

### **Agent Testing**

```bash
# Test individual agents
python -c "
from main import MultiAgentFramework
f = MultiAgentFramework('config.yaml')
print('Glance agent:', f.get_agent('glance'))
print('Neutron agent:', f.get_agent('neutron'))
print('Nova agent:', f.get_agent('nova'))
print('Orchestrator agent:', f.get_agent('orchestrator'))
"

# Test agent functionality
python -c "
from agents.glance_agent import ImageRequest
from agents.neutron_agent import NetworkRequest
from agents.nova_agent import ComputeRequest
print('Agent request classes loaded successfully')
"
```

### **Intent System Testing**

```bash
# Test intent extraction only
python -c "
from intent_driven_deployment import IntentExtractor
extractor = IntentExtractor()
params = extractor.extract_parameters('Deploy an Ubuntu VM with flavor m1.small')
print('Extracted parameters:', params)
"

# Test intent-driven orchestration (simulation)
python -c "
from DEMO_INTENT_SYSTEM import IntentDrivenOrchestrator
import asyncio
async def test():
    orchestrator = IntentDrivenOrchestrator()
    result = await orchestrator.deploy_from_prompt('Deploy an Ubuntu VM')
    print('Deployment result:', result)
asyncio.run(test())
"
```

### **Production Commands**

```bash
# Start framework in production mode
python main.py --config config.yaml

# Start with demo workflow
python main.py --demo --config config.yaml

# Start intent-driven system
python intent_driven_deployment.py --config config.yaml

# Check logs
tail -f multi_agent_framework.log

# View MCP context
cat context.json
```

### **Troubleshooting Commands**

```bash
# Check Python version
python3 --version

# Check virtual environment
which python
echo $VIRTUAL_ENV

# Check installed packages
pip list

# Test OpenStack connectivity (if available)
openstack token issue

# Check network connectivity
ping 10.0.2.15

# Check if ports are available
netstat -tlnp | grep 8765
```

## 🎯 Example Interactive Session

```bash
# Start the intent-driven system
python intent_driven_deployment.py

# Interactive session:
Enter deployment request (or 'exit' to quit): Deploy an Ubuntu VM with flavor m1.small connected to a private network.

============================================================
DEPLOYMENT RESULTS
============================================================
Success: True
VMs Requested: 2
VMs Deployed: 2
Network Created: False
Floating IP: False

Deployed VMs:
  - ubuntu-1: created
  - ubuntu-2: created
============================================================

Enter deployment request (or 'exit' to quit): Create three CentOS servers with m1.medium flavor on the management network.

============================================================
DEPLOYMENT RESULTS
============================================================
Success: True
VMs Requested: 2
VMs Deployed: 2
Network Created: True
Floating IP: False

Deployed VMs:
  - centos-1: created
  - centos-2: created
============================================================

Enter deployment request (or 'exit' to quit): exit
```

## 📚 Documentation Files

- **README.md** - Framework overview and quick start
- **DEPLOYMENT_GUIDE.md** - Production deployment instructions  
- **VALIDATION_REPORT.md** - Test results and validation
- **INTENT_SYSTEM_SUMMARY.md** - Complete system summary
- **EXECUTION_GUIDE.md** - This file with all commands

## 🔧 Configuration Files

- **config.yaml** - Main configuration with OpenStack settings
- **requirements.txt** - Python dependencies
- **context.json** - MCP shared context storage
- **deploy.sh** - Production deployment script

## 🚨 Important Notes

1. **OpenStack Access**: Ensure your OpenStack environment is accessible at `http://10.0.2.15/identity`
2. **Credentials**: Verify admin credentials in `config.yaml` are correct
3. **Network**: Ensure network connectivity to OpenStack endpoints
4. **Permissions**: Some operations may require appropriate OpenStack permissions
5. **Virtual Environment**: Always activate the virtual environment before running commands

## 🎉 Success Indicators

- ✅ Framework starts without errors
- ✅ MCP context server runs on localhost:8765
- ✅ All agents initialize successfully
- ✅ Intent extraction works with sample prompts
- ✅ Demo runs without errors
- ✅ Logs show successful operations

You're now ready to use the Intent-Driven OpenStack Deployment System! 🚀