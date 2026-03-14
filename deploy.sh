#!/bin/bash

# MCP-Enabled Multi-Agent Framework Deployment Script
# This script deploys the framework in production mode

set -e

echo "🚀 MCP-Enabled Multi-Agent Framework Deployment"
echo "================================================"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
FRAMEWORK_DIR="/opt/multi-agent-framework"
SERVICE_NAME="multi-agent-framework"
USER="multiagent"
PYTHON_ENV="$FRAMEWORK_DIR/venv"

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   echo -e "${YELLOW}⚠️  Warning: Running as root. Consider using a dedicated user.${NC}"
   read -p "Continue with root deployment? (y/N): " -n 1 -r
   echo
   if [[ ! $REPLY =~ ^[Yy]$ ]]; then
      echo "Deployment cancelled."
      exit 1
   fi
   DEPLOY_USER="root"
else
   DEPLOY_USER=$(whoami)
   echo -e "${GREEN}✓${NC} Deploying as user: $DEPLOY_USER"
fi

# Function to print status
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Check prerequisites
echo "📋 Checking Prerequisites..."
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is required but not installed"
    exit 1
fi
print_status "Python 3 found"

if ! command -v pip3 &> /dev/null; then
    print_error "pip3 is required but not installed"
    exit 1
fi
print_status "pip3 found"

# Check if OpenStack CLI is available
if ! command -v openstack &> /dev/null; then
    print_warning "OpenStack CLI not found. Please install OpenStack client tools."
    read -p "Continue without OpenStack CLI? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Please install OpenStack CLI and try again."
        exit 1
    fi
else
    print_status "OpenStack CLI found"
fi

# Create deployment directory
echo "📁 Setting up deployment directory..."
if [ "$DEPLOY_USER" = "root" ]; then
    FRAMEWORK_DIR="/opt/multi-agent-framework"
    mkdir -p "$FRAMEWORK_DIR"
    chown -R $USER:$USER "$FRAMEWORK_DIR" 2>/dev/null || true
else
    FRAMEWORK_DIR="$HOME/multi-agent-framework"
    mkdir -p "$FRAMEWORK_DIR"
fi

print_status "Deployment directory: $FRAMEWORK_DIR"

# Copy framework files
echo "📦 Copying framework files..."
cp -r ./* "$FRAMEWORK_DIR/" 2>/dev/null || true
cd "$FRAMEWORK_DIR"

# Set up virtual environment
echo "🐍 Setting up Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

print_status "Virtual environment ready"

# Create systemd service (if running as root)
if [ "$DEPLOY_USER" = "root" ]; then
    echo "⚙️  Creating systemd service..."
    
    # Create service user if it doesn't exist
    if ! id "$USER" &>/dev/null; then
        useradd -r -s /bin/false "$USER"
        print_status "Created service user: $USER"
    fi
    
    # Create systemd service file
    cat > /etc/systemd/system/${SERVICE_NAME}.service << EOF
[Unit]
Description=MCP-Enabled Multi-Agent Framework
After=network.target

[Service]
Type=simple
User=$USER
Group=$USER
WorkingDirectory=$FRAMEWORK_DIR
Environment=PATH=$PYTHON_ENV/bin
ExecStart=$PYTHON_ENV/bin/python main.py --config config.yaml
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

    # Set permissions
    chown -R $USER:$USER "$FRAMEWORK_DIR"
    chmod +x "$FRAMEWORK_DIR/main.py"
    
    # Reload systemd and enable service
    systemctl daemon-reload
    systemctl enable ${SERVICE_NAME}
    
    print_status "Systemd service created and enabled"
fi

# Validate configuration
echo "🔧 Validating configuration..."
if [ ! -f "config.yaml" ]; then
    print_warning "config.yaml not found. Creating default configuration..."
    python main.py --create-config
fi

# Test framework startup
echo "🧪 Testing framework startup..."
if python test_framework.py; then
    print_status "Framework startup test passed"
else
    print_error "Framework startup test failed"
    print_warning "Please check your OpenStack configuration"
fi

# Create deployment summary
echo "📋 Creating deployment summary..."
cat > DEPLOYMENT_SUMMARY.md << EOF
# MCP-Enabled Multi-Agent Framework Deployment Summary

## Deployment Information
- **Installation Directory**: $FRAMEWORK_DIR
- **Service Name**: $SERVICE_NAME
- **Service User**: $USER
- **Python Environment**: $PYTHON_ENV
- **Configuration File**: $FRAMEWORK_DIR/config.yaml

## Service Management Commands

### Start the service:
systemctl start $SERVICE_NAME

### Stop the service:
systemctl stop $SERVICE_NAME

### Check service status:
systemctl status $SERVICE_NAME

### View service logs:
journalctl -u $SERVICE_NAME -f

### Enable auto-start on boot:
systemctl enable $SERVICE_NAME

## Framework Management

### Manual startup (development):
cd $FRAMEWORK_DIR
source venv/bin/activate
python main.py --config config.yaml

### Run tests:
python test_framework.py

### Run comprehensive validation:
python test_full_functionality.py

## Configuration

Edit the configuration file: $FRAMEWORK_DIR/config.yaml

Key settings to review:
- OpenStack credentials and endpoints
- MCP server settings
- Agent timeouts and retry settings
- Logging configuration

## Health Checks

### Check framework status:
curl http://localhost:8765/health

### Check agent status:
curl http://localhost:8765/agents/status

## Support

For troubleshooting and support, refer to:
- DEPLOYMENT_GUIDE.md
- VALIDATION_REPORT.md
- README.md

Deployment completed on: $(date)
EOF

print_status "Deployment summary created: $FRAMEWORK_DIR/DEPLOYMENT_SUMMARY.md"

# Final instructions
echo ""
echo "🎉 Deployment Complete!"
echo "========================"
echo ""
echo "📋 Next Steps:"
echo "1. Review and update the configuration in: $FRAMEWORK_DIR/config.yaml"
echo "2. Test the framework: cd $FRAMEWORK_DIR && python test_framework.py"
echo "3. Start the service: systemctl start $SERVICE_NAME"
echo "4. Check status: systemctl status $SERVICE_NAME"
echo ""
echo "📚 Documentation:"
echo "- Deployment Guide: $FRAMEWORK_DIR/DEPLOYMENT_GUIDE.md"
echo "- Validation Report: $FRAMEWORK_DIR/VALIDATION_REPORT.md"
echo "- Framework Overview: $FRAMEWORK_DIR/README.md"
echo ""
echo "⚠️  Important:"
echo "- Update OpenStack credentials in config.yaml before starting"
echo "- Review security settings for production deployment"
echo "- Set up monitoring and log rotation"
echo ""
echo "🚀 The MCP-Enabled Multi-Agent Framework is ready for production use!"

# Offer to start the service
if [ "$DEPLOY_USER" = "root" ]; then
    echo ""
    read -p "Start the service now? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        systemctl start $SERVICE_NAME
        sleep 2
        if systemctl is-active --quiet $SERVICE_NAME; then
            print_status "Service started successfully"
            echo "Service status:"
            systemctl status $SERVICE_NAME --no-pager -l
        else
            print_error "Failed to start service"
            echo "Check logs with: journalctl -u $SERVICE_NAME -f"
        fi
    fi
fi