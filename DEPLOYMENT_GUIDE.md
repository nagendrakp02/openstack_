# MCP-Enabled Multi-Agent Framework - Deployment Guide

This guide provides comprehensive instructions for deploying the MCP-Enabled Multi-Agent Framework in production environments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Setup](#environment-setup)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Service Deployment](#service-deployment)
6. [Security Considerations](#security-considerations)
7. [Monitoring and Maintenance](#monitoring-and-maintenance)
8. [Troubleshooting](#troubleshooting)
9. [Scaling and High Availability](#scaling-and-high-availability)

## Prerequisites

### System Requirements

- **Operating System**: Linux (Ubuntu 20.04+, CentOS 8+, RHEL 8+)
- **Python**: 3.8 or higher
- **Memory**: Minimum 4GB RAM, Recommended 8GB+
- **Storage**: 10GB available space
- **Network**: Access to OpenStack API endpoints

### OpenStack Requirements

- OpenStack environment with CLI access
- Valid OpenStack credentials with appropriate permissions
- Network access to OpenStack authentication and service endpoints
- Required OpenStack services: Nova, Neutron, Glance

### Dependencies

```bash
# System dependencies
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git

# Or for CentOS/RHEL
sudo yum install -y python3 python3-pip git
```

## Environment Setup

### 1. Create System User

```bash
# Create dedicated user for the framework
sudo useradd -r -s /bin/false multiagent

# Create directories
sudo mkdir -p /opt/multi-agent-framework
sudo chown multiagent:multiagent /opt/multi-agent-framework
```

### 2. Install OpenStack CLI

```bash
# Install OpenStack client
pip3 install python-openstackclient

# Verify installation
openstack --version
```

### 3. Set Up Virtual Environment

```bash
# Switch to framework user
sudo -u multiagent -s

# Navigate to framework directory
cd /opt/multi-agent-framework

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip
```

## Installation

### 1. Clone or Copy Framework

```bash
# If using git
git clone <repository-url> /opt/multi-agent-framework

# Or copy files manually
cp -r /path/to/framework/* /opt/multi-agent-framework/
```

### 2. Install Python Dependencies

```bash
# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Create Configuration

```bash
# Create default configuration
python main.py --create-config

# Edit configuration
sudo nano config.yaml
```

## Configuration

### Basic Configuration

Edit `/opt/multi-agent-framework/config.yaml`:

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
  host: "0.0.0.0"  # Listen on all interfaces
  port: 8765
  context_file: "/opt/multi-agent-framework/context.json"

logging:
  level: "INFO"
  file: "/var/log/multi-agent-framework.log"

agents:
  orchestrator:
    max_concurrent_tasks: 3
    task_timeout: 300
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

Create `/etc/default/multi-agent-framework`:

```bash
# OpenStack credentials
export OS_AUTH_URL="https://your-openstack-auth-url:5000/v3"
export OS_USERNAME="your-username"
export OS_PASSWORD="your-password"
export OS_PROJECT_NAME="your-project-name"
export OS_PROJECT_DOMAIN_NAME="default"
export OS_USER_DOMAIN_NAME="default"
export OS_REGION_NAME="RegionOne"

# Framework settings
export MCP_HOST="0.0.0.0"
export MCP_PORT="8765"
export LOG_LEVEL="INFO"
```

## Service Deployment

### 1. Create Systemd Service

Create `/etc/systemd/system/multi-agent-framework.service`:

```ini
[Unit]
Description=MCP-Enabled Multi-Agent Framework
After=network.target
Wants=network.target

[Service]
Type=simple
User=multiagent
Group=multiagent
WorkingDirectory=/opt/multi-agent-framework
EnvironmentFile=/etc/default/multi-agent-framework
Environment=PATH=/opt/multi-agent-framework/venv/bin
ExecStart=/opt/multi-agent-framework/venv/bin/python main.py --config config.yaml
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=multi-agent-framework

# Security settings
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=/opt/multi-agent-framework /var/log

[Install]
WantedBy=multi-user.target
```

### 2. Set Permissions

```bash
# Set proper permissions
sudo chown -R multiagent:multiagent /opt/multi-agent-framework
sudo chmod +x /opt/multi-agent-framework/main.py

# Create log directory
sudo mkdir -p /var/log
sudo touch /var/log/multi-agent-framework.log
sudo chown multiagent:multiagent /var/log/multi-agent-framework.log
```

### 3. Enable and Start Service

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service
sudo systemctl enable multi-agent-framework

# Start service
sudo systemctl start multi-agent-framework

# Check status
sudo systemctl status multi-agent-framework
```

## Security Considerations

### 1. Credential Management

**Option A: Environment Variables (Recommended)**
```bash
# Store credentials in environment file with restricted permissions
sudo chmod 600 /etc/default/multi-agent-framework
sudo chown root:root /etc/default/multi-agent-framework
```

**Option B: External Secret Management**
```yaml
# Use external secret management
openstack:
  auth_url: "${SECRET_AUTH_URL}"
  username: "${SECRET_USERNAME}"
  password: "${SECRET_PASSWORD}"
```

### 2. Network Security

```bash
# Configure firewall
sudo ufw allow 8765/tcp  # MCP server port
sudo ufw deny 8765/udp

# Or with firewalld
sudo firewall-cmd --permanent --add-port=8765/tcp
sudo firewall-cmd --reload
```

### 3. File System Security

```bash
# Set proper file permissions
sudo find /opt/multi-agent-framework -type f -exec chmod 644 {} \;
sudo find /opt/multi-agent-framework -type d -exec chmod 755 {} \;
sudo chmod 755 /opt/multi-agent-framework/main.py
```

### 4. TLS/SSL Configuration

For production environments, consider adding TLS:

```yaml
mcp:
  host: "0.0.0.0"
  port: 8765
  ssl:
    enabled: true
    cert_file: "/path/to/cert.pem"
    key_file: "/path/to/key.pem"
```

## Monitoring and Maintenance

### 1. Service Monitoring

```bash
# Check service status
sudo systemctl status multi-agent-framework

# View logs
sudo journalctl -u multi-agent-framework -f

# Check framework logs
tail -f /var/log/multi-agent-framework.log
```

### 2. Health Checks

Create monitoring script `/opt/multi-agent-framework/health_check.py`:

```python
#!/usr/bin/env python3
import asyncio
import sys
import os

sys.path.insert(0, '/opt/multi-agent-framework')
os.chdir('/opt/multi-agent-framework')

from main import MultiAgentFramework

async def health_check():
    try:
        framework = MultiAgentFramework('config.yaml')
        status = await framework.get_framework_status()
        
        if status['framework_running']:
            print("OK: Framework is running")
            return 0
        else:
            print("ERROR: Framework is not running")
            return 1
    except Exception as e:
        print(f"ERROR: Health check failed: {e}")
        return 1

if __name__ == "__main__":
    exit(asyncio.run(health_check()))
```

### 3. Log Rotation

Create `/etc/logrotate.d/multi-agent-framework`:

```conf
/var/log/multi-agent-framework.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 multiagent multiagent
    postrotate
        systemctl reload multi-agent-framework
    endscript
}
```

### 4. Performance Monitoring

Monitor key metrics:

- **CPU Usage**: `top -p $(pgrep -f multi-agent-framework)`
- **Memory Usage**: `ps aux | grep multi-agent-framework`
- **Network Connections**: `netstat -tulpn | grep 8765`
- **OpenStack API Response Time**: Monitor through logs

## Troubleshooting

### Common Issues

#### 1. Service Won't Start

```bash
# Check service status
sudo systemctl status multi-agent-framework

# Check logs
sudo journalctl -u multi-agent-framework -n 50

# Common fixes:
# - Check configuration syntax
# - Verify OpenStack credentials
# - Check file permissions
```

#### 2. OpenStack Authentication Failures

```bash
# Test OpenStack CLI manually
source /etc/default/multi-agent-framework
openstack token issue

# Check credentials in config.yaml
# Verify network connectivity to OpenStack
```

#### 3. MCP Server Not Responding

```bash
# Check if port is listening
netstat -tulpn | grep 8765

# Test connection
telnet localhost 8765

# Check firewall rules
sudo ufw status
```

#### 4. Agent Failures

```bash
# Check agent status
curl http://localhost:8765/agents/status

# Check specific agent logs
grep "agent_name" /var/log/multi-agent-framework.log
```

### Debug Mode

Start framework in debug mode:

```bash
# Edit config.yaml
logging:
  level: "DEBUG"

# Restart service
sudo systemctl restart multi-agent-framework
```

### Recovery Procedures

#### 1. Service Recovery

```bash
# Restart service
sudo systemctl restart multi-agent-framework

# If service fails, check and fix issues, then start again
sudo systemctl start multi-agent-framework
```

#### 2. Configuration Recovery

```bash
# Backup configuration
cp config.yaml config.yaml.backup

# Restore from backup if needed
cp config.yaml.backup config.yaml
```

#### 3. Context Recovery

```bash
# Clear corrupted context
sudo rm /opt/multi-agent-framework/context.json

# Restart service to recreate context
sudo systemctl restart multi-agent-framework
```

## Scaling and High Availability

### 1. Horizontal Scaling

For high availability, deploy multiple instances:

```bash
# Instance 1: Primary
# Instance 2: Secondary
# Use load balancer for MCP server access
```

### 2. Load Balancing

Configure load balancer for MCP server:

```nginx
# Nginx configuration
upstream mcp_servers {
    server 192.168.1.100:8765;
    server 192.168.1.101:8765;
}

server {
    listen 8765;
    location / {
        proxy_pass http://mcp_servers;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 3. Database Backend

For production, consider using a database for context storage:

```yaml
mcp:
  context_backend: "postgresql"
  context_connection: "postgresql://user:pass@host:5432/dbname"
```

### 4. Monitoring Integration

Integrate with monitoring systems:

```bash
# Prometheus metrics endpoint
# Grafana dashboards
# AlertManager for notifications
```

## Production Checklist

- [ ] Framework installed and configured
- [ ] OpenStack credentials verified
- [ ] Service running and monitored
- [ ] Firewall rules configured
- [ ] Log rotation configured
- [ ] Backup procedures established
- [ ] Monitoring and alerting set up
- [ ] Security hardening applied
- [ ] Documentation updated
- [ ] Team trained on operations

## Support

For additional support:

- Check the [README.md](README.md) for basic usage
- Review [VALIDATION_REPORT.md](VALIDATION_REPORT.md) for testing procedures
- Check [examples/](examples/) for usage examples
- Create issues on the project repository for bugs or feature requests