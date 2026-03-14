# Quick Start Guide - Intent-Driven OpenStack Deployment System

## 🚀 **Complete Command Reference**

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

# Check if your OpenStack credentials are correct
# Expected output should show:
# openstack:
#   auth_url: "http://10.0.2.15/identity"
#   username: "admin"
#   password: "stack"
#   project_name: "demo"
```

### **3. Test Framework Functionality**

```bash
# Test basic framework operations
python3 test_framework.py

# Run comprehensive validation
python3 test_full_functionality.py
```

### **4. Run Intent-Driven System**

#### **Option A: Test with Specific Prompts**

```bash
# Test basic Ubuntu deployment
python3 intent_driven_deployment.py --prompt "Deploy an Ubuntu VM with flavor m1.small connected to a private network."

# Test named VM creation
python3 intent_driven_deployment.py --prompt "Create a virtual machine named test-vm using Ubuntu 22.04 and attach it to a private network."

# Test multiple VM deployment
python3 intent_driven_deployment.py --prompt "Deploy two Ubuntu servers with flavor m1.small connected to a network named research-net."

# Test network creation
python3 intent_driven_deployment.py --prompt "Create a new network called research-net and deploy an Ubuntu VM connected to it."

# Test floating IP assignment
python3 intent_driven_deployment.py --prompt "Deploy an Ubuntu VM with flavor m1.small and assign a floating IP."

# Test CentOS deployment
python3 intent_driven_deployment.py --prompt "Create three CentOS servers with m1.medium flavor on the management network."
```

#### **Option B: Interactive Mode**

```bash
# Start interactive session
python3 intent_driven_deployment.py

# Then enter prompts when prompted:
# Enter deployment request: Deploy an Ubuntu VM with flavor m1.small connected to a private network.
# Enter deployment request: Create three CentOS servers with m1.medium flavor on the management network.
# Enter deployment request: exit
```

### **5. Run Enhanced LLM System**

```bash
# Test with LLM-enhanced extraction (requires Ollama running)
python3 llm_intent_extractor.py --prompt "Deploy an Ubuntu VM with flavor m1.small connected to a private network."

# Test with rule-based fallback
python3 llm_intent_extractor.py --no-llm --prompt "Deploy an Ubuntu VM with flavor m1.small connected to a private network."

# Interactive mode with LLM
python3 llm_intent_extractor.py
```

### **6. Run Complete Demonstration**

```bash
# Run the complete working demonstration (no OpenStack required)
python3 DEMO_INTENT_SYSTEM.py
```

### **7. Production Deployment**

```bash
# Deploy to production (requires root/sudo)
sudo ./deploy.sh
```

## 📋 **Complete Command Reference**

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

# View final improvements summary
cat FINAL_IMPROVEMENTS_SUMMARY.md

# View execution guide
cat EXECUTION_GUIDE.md
```

### **Framework Testing**

```bash
# Test framework initialization
python3 -c "from main import MultiAgentFramework; f = MultiAgentFramework('config.yaml'); print('Framework loaded successfully')"

# Test MCP context server
python3 -c "from mcp.context_server import ContextServer; print('MCP server ready')"

# Test OpenStack CLI integration
python3 -c "from openstack.cli_wrapper import OpenStackCLI; cli = OpenStackCLI(); print('OpenStack CLI ready')"
```

### **Agent Testing**

```bash
# Test individual agents
python3 -c "
from main import MultiAgentFramework
f = MultiAgentFramework('config.yaml')
print('Glance agent:', f.get_agent('glance'))
print('Neutron agent:', f.get_agent('neutron'))
print('Nova agent:', f.get_agent('nova'))
print('Orchestrator agent:', f.get_agent('orchestrator'))
"

# Test agent functionality
python3 -c "
from agents.glance_agent import ImageRequest
from agents.neutron_agent import NetworkRequest
from agents.nova_agent import ComputeRequest
print('Agent request classes loaded successfully')
"
```

### **Intent System Testing**

```bash
# Test intent extraction only
python3 -c "
from intent_driven_deployment import IntentExtractor
extractor = IntentExtractor()
params = extractor.extract_parameters('Deploy an Ubuntu VM with flavor m1.small')
print('Extracted parameters:', params)
"

# Test LLM intent extraction
python3 -c "
from llm_intent_extractor import LLMIntentExtractor
extractor = LLMIntentExtractor()
params = extractor.extract_parameters('Deploy an Ubuntu VM with flavor m1.small')
print('LLM extracted parameters:', params)
"

# Test intent-driven orchestration (simulation)
python3 -c "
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
python3 main.py --config config.yaml

# Start with demo workflow
python3 main.py --demo --config config.yaml

# Start intent-driven system
python3 intent_driven_deployment.py --config config.yaml

# Start enhanced LLM system
python3 llm_intent_extractor.py --config config.yaml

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
which python3
echo $VIRTUAL_ENV

# Check installed packages
pip list

# Test OpenStack connectivity (if available)
openstack token issue

# Check network connectivity
ping 10.0.2.15

# Check if ports are available
netstat -tlnp | grep 8765

# Check if Ollama is running (for LLM features)
curl http://localhost:11434/api/generate

# Test LLM connection
python3 -c "
from llm_intent_extractor import LLMIntentExtractor
extractor = LLMIntentExtractor()
print('LLM connection test:', extractor._test_connection())
"
```

## 🎯 **Example Interactive Sessions**

### **Basic Intent-Driven System**

```bash
$ python3 intent_driven_deployment.py

Intent-Driven OpenStack Deployment System started
Type 'exit' to quit

Enter deployment request (or 'exit' to quit): Deploy an Ubuntu VM with flavor m1.small connected to a private network.

============================================================
DEPLOYMENT RESULTS
============================================================
Success: True
VMs Requested: 1
VMs Deployed: 1
Network Created: False
Floating IP: False

Deployed VMs:
  - ubuntu-vm: created
============================================================

Enter deployment request (or 'exit' to quit): exit
```

### **Enhanced LLM System**

```bash
$ python3 llm_intent_extractor.py

Enhanced Intent-Driven OpenStack Deployment System started
Type 'exit' to quit

Starting interactive mode with LLM-enhanced extraction

Enter deployment request (LLM-enhanced extraction) or 'exit' to quit: Deploy an Ubuntu VM with flavor m1.small connected to a private network.

============================================================
DEPLOYMENT RESULTS
============================================================
Success: True
VMs Requested: 1
VMs Deployed: 1
Network Created: False
Floating IP: False

Deployed VMs:
  - ubuntu-vm: created
============================================================

Enter deployment request (LLM-enhanced extraction) or 'exit' to quit: exit
```

## 🚨 **Important Notes**

1. **OpenStack Access**: Ensure your OpenStack environment is accessible at `http://10.0.2.15/identity`
2. **Credentials**: Verify admin credentials in `config.yaml` are correct
3. **Network**: Ensure network connectivity to OpenStack endpoints
4. **Permissions**: Some operations may require appropriate OpenStack permissions
5. **Virtual Environment**: Always activate the virtual environment before running commands
6. **LLM Features**: For LLM-enhanced extraction, ensure Ollama is running on localhost:11434

## 🎉 **Success Indicators**

- ✅ Framework starts without errors
- ✅ MCP context server runs on localhost:8765
- ✅ All agents initialize successfully
- ✅ Intent extraction works with sample prompts
- ✅ Demo runs without errors
- ✅ Logs show successful operations

## 📚 **Documentation Files**

- **README.md** - Framework overview and quick start
- **DEPLOYMENT_GUIDE.md** - Production deployment instructions  
- **VALIDATION_REPORT.md** - Test results and validation
- **INTENT_SYSTEM_SUMMARY.md** - Complete system summary
- **FINAL_IMPROVEMENTS_SUMMARY.md** - All improvements and fixes
- **EXECUTION_GUIDE.md** - Complete command reference
- **QUICK_START_GUIDE.md** - This file with quick commands

You're now ready to use the complete Intent-Driven OpenStack Deployment System! 🚀