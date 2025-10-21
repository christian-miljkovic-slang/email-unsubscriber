# 🐳 Docker Deployment Guide

## Why Docker?

Per [Anthropic's computer-use security guidelines](https://docs.claude.com/en/docs/agents-and-tools/tool-use/computer-use-tool#security-considerations):

> "Use a dedicated virtual machine or container with minimal privileges to prevent direct system attacks or accidents."

Docker provides **security isolation** for computer-use automation.

---

## 🚀 Quick Start

### **1. Prerequisites**
```bash
# Install Docker Desktop (Mac/Windows)
# Or Docker Engine + Docker Compose (Linux)

# Verify installation:
docker --version
docker-compose --version
```

### **2. Configure**
```bash
cp env.example .env
nano .env  # Add your API keys
```

### **3. Build and Run**
```bash
docker-compose up --build
```

### **4. Watch Agent (Optional)**
```bash
# Install VNC Viewer (https://www.realvnc.com/en/connect/download/viewer/)
# Connect to: localhost:5900
# Watch the agent navigate browsers in real-time!
```

---

## 🛡️ Security Features

### **Container Isolation**

```yaml
# What the container CAN'T access:
❌ Your home directory
❌ Your desktop/screen
❌ System files
❌ Other containers (by default)
❌ Host network directly
❌ USB devices
❌ Clipboard

# What the container CAN access:
✅ Internet (for unsubscribe pages)
✅ Virtual display (Xvfb :99)
✅ Mounted volumes (./data, ./logs)
✅ Gmail MCP via Docker network
```

### **Privilege Restrictions**

```yaml
# docker-compose.yml security settings:
security_opt:
  - no-new-privileges:true  # Can't escalate
cap_drop:
  - ALL                     # Drop all capabilities
cap_add:
  - CHOWN                   # Only file ownership
  - SETUID                  # Only user switching
  - SETGID                  # Only group switching
read_only: false            # Need write for data
tmpfs:
  - /tmp                    # Temporary files in memory
```

### **User Isolation**

```dockerfile
# Runs as non-root user
RUN useradd -m -s /bin/bash agentuser
USER agentuser

# ❌ Not root
# ✅ Minimal permissions
```

---

## 📊 Container Architecture

```
┌─────────────────────────────────────────────────────┐
│               Docker Host (Your Computer)            │
│                                                      │
│  ┌────────────────────────────────────────────┐   │
│  │     unsubscriber-agent container            │   │
│  │  ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈ │   │
│  │  Virtual Display: Xvfb :99                  │   │
│  │  User: agentuser (non-root)                │   │
│  │                                              │   │
│  │  Python Process:                            │   │
│  │  ├─ LangGraph Workflow                      │   │
│  │  ├─ 6 Agents                                │   │
│  │  └─ Computer-Use (screen control)           │   │
│  │         ↓                                    │   │
│  │  Chromium Browser                            │   │
│  │  └─ Navigates unsubscribe pages             │   │
│  │                                              │   │
│  │  Mounted Volumes:                            │   │
│  │  ├─ ./data → /app/data (ChromaDB)          │   │
│  │  └─ ./logs → /app/logs (Logs)              │   │
│  └────────────────┬──────────────────────────┘   │
│                   │                               │
│                   │ Docker Network                │
│                   ▼                               │
│  ┌────────────────────────────────────────────┐   │
│  │     gmail-mcp-server container              │   │
│  │  ┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈┈ │   │
│  │  🔐 OAuth Credentials Here                  │   │
│  │  Node.js MCP Server                         │   │
│  │  └─ Gmail API Access                        │   │
│  └────────────────────────────────────────────┘   │
│                                                      │
└─────────────────────────────────────────────────────┘
```

---

## 🎮 Usage

### **Basic Run**
```bash
# Start containers
docker-compose up

# In another terminal, execute workflow:
docker-compose exec unsubscriber-agent python src/main.py run --max-emails 10 --dry-run
```

### **Interactive Shell**
```bash
# Get shell in container
docker-compose exec unsubscriber-agent bash

# Run commands
python src/main.py status
pytest tests/phase1/ -v
```

### **View Logs**
```bash
# Real-time logs
docker-compose logs -f unsubscriber-agent

# Structured logs written to:
./logs/application.log
```

### **Stop Containers**
```bash
docker-compose down
```

### **Clean Up**
```bash
# Remove containers and volumes
docker-compose down -v

# Remove images
docker-compose down --rmi all
```

---

## 🔧 Configuration

### **Environment Variables**

All configuration via `.env` file (see `env.example`):

```bash
# API Keys
OPENROUTER_API_KEY=sk-or-...
ANTHROPIC_API_KEY=sk-ant-...
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_pt_...

# Models (can be changed per agent)
CLASSIFIER_MODEL=openrouter/meta-llama/llama-3.1-8b-instruct
DECISION_MODEL=openrouter/anthropic/claude-3.5-sonnet
UNSUBSCRIBE_MODEL=anthropic/claude-sonnet-4-5

# Safety
DRY_RUN=false
```

### **Docker Compose Variables**

```yaml
# In docker-compose.yml, you can override:
environment:
  - DRY_RUN=true            # Safe mode
  - LANGSMITH_TRACING=true  # Observability
```

---

## 🎥 VNC Access (Watch Agent Work)

### **Setup VNC Client**

**Mac:** Install RealVNC Viewer  
**Windows:** Install TightVNC or RealVNC  
**Linux:** `vncviewer localhost:5900`

### **Connect**
```bash
# 1. Start containers
docker-compose up

# 2. Open VNC client
# 3. Connect to: localhost:5900
# 4. You'll see the virtual desktop
# 5. Watch browser open and agent navigate!
```

### **What You'll See**
- Fluxbox window manager
- Chromium browser
- Agent clicking and typing
- Unsubscribe pages loading
- Real-time automation

---

## 🏗️ Container Details

### **Base Image**
```dockerfile
FROM python:3.11-slim
# Minimal Debian-based Python image
```

### **Installed Components**
- **Xvfb**: Virtual framebuffer (headless display)
- **x11vnc**: VNC server (remote viewing)
- **Fluxbox**: Lightweight window manager
- **Chromium**: Browser for unsubscribe pages
- **Python 3.11**: Application runtime
- **Node.js**: For Gmail MCP server

### **Network**
```yaml
networks:
  unsubscriber-network:
    driver: bridge
# Isolated network for containers
```

### **Volumes**
```yaml
volumes:
  - ./data:/app/data          # ChromaDB, sender profiles
  - ./logs:/app/logs          # Application logs
  - gmail-credentials:/app/credentials  # MCP OAuth tokens
```

---

## 🐛 Troubleshooting

### **Container Won't Start**
```bash
# Check logs
docker-compose logs unsubscriber-agent

# Rebuild
docker-compose build --no-cache
docker-compose up
```

### **Can't Connect VNC**
```bash
# Check if port is exposed
docker-compose ps

# Should see:
# 0.0.0.0:5900->5900/tcp

# Test connection
nc -zv localhost 5900
```

### **Agent Can't Access Internet**
```bash
# Check network
docker network ls
docker network inspect unsubscriber-network

# Restart with fresh network
docker-compose down
docker-compose up
```

### **Permission Errors**
```bash
# Fix volume permissions
sudo chown -R $(whoami):$(whoami) ./data ./logs

# Or run container as root (not recommended)
docker-compose exec --user root unsubscriber-agent bash
```

---

## 📊 Performance

### **Container Resource Usage**

**Typical per run:**
- **CPU**: 0.5-1.0 cores (during computer-use)
- **Memory**: 500MB-1GB (ChromaDB + browser)
- **Disk**: 100MB (logs + screenshots)
- **Network**: Minimal (only API calls + unsubscribe pages)

### **Resource Limits** (Optional)

```yaml
# In docker-compose.yml, add:
services:
  unsubscriber-agent:
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 2G
        reservations:
          cpus: '0.5'
          memory: 512M
```

---

## 🔒 Security Best Practices

### **For Production**

1. **Use Docker** (not local)
2. **Separate Gmail account** for agent
3. **Network isolation** (Docker network)
4. **Read-only where possible**
5. **Monitor via LangSmith**
6. **Enable CAPTCHA detection**
7. **Human review for first-time senders**
8. **Regular security updates** (`docker-compose pull`)

### **Additional Hardening**

```bash
# Run with AppArmor/SELinux
docker-compose --profile production up

# Or add to docker-compose.yml:
security_opt:
  - apparmor:docker-default
  - seccomp:unconfined  # Only if needed
```

---

## 🎯 Summary

**Docker Setup:**
- ✅ Created `Dockerfile` with security hardening
- ✅ Created `docker-compose.yml` with isolated network
- ✅ Added `.dockerignore` for smaller images
- ✅ Included VNC server for watching agent
- ✅ Non-root user with minimal privileges
- ✅ Follows Anthropic's security recommendations

**Security:**
- ✅ Gmail credentials isolated in MCP container
- ✅ Agent runs in separate container
- ✅ No access to host system
- ✅ Virtual display only
- ✅ All actions logged and auditable

**Run with:**
```bash
docker-compose up
```

See `SECURITY.md` for detailed security architecture! 🔐

