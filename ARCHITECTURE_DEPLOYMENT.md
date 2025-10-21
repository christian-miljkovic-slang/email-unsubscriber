# 🏗️ Deployment Architecture Explained

## The Two-Part Question Answered

### **Part 1: How does the agent access the browser?**

✅ **Answer: Virtual Display (Xvfb) in the Docker container**

```
Docker Container:
├─ Xvfb :99 (Virtual X Server)
│  └─ Creates virtual display at 1920x1080
├─ Chromium Browser
│  └─ Runs on DISPLAY=:99 (the virtual display)
├─ Python Agent
│  └─ Controls DISPLAY=:99 via pyautogui/PIL
└─ x11vnc
   └─ Lets you watch DISPLAY=:99 from outside (localhost:5900)
```

**Code flow:**
```python
# 1. Agent opens URL
webbrowser.open("https://example.com/unsubscribe")
# → Opens in Chromium on DISPLAY=:99

# 2. Agent takes screenshot
from PIL import ImageGrab
screenshot = ImageGrab.grab()  # Captures DISPLAY=:99
# → Gets virtual display screenshot

# 3. Agent clicks
import pyautogui
pyautogui.click(850, 450)  # Clicks on DISPLAY=:99
# → Clicks in virtual browser
```

**Per Anthropic docs:**
> "Set up a virtual display that Claude will interact with. This typically involves setting up Xvfb (X Virtual Framebuffer)."

✅ **We have this!** (Lines 6-7 in Dockerfile)

---

### **Part 2: How does agent connect to MCP for emails?**

**Two deployment options:**

#### **Option A: Single Container** ⭐ CURRENT SETUP

```
┌──────────────────────────────────────────────────────┐
│            Docker Container                          │
│                                                       │
│  ┌─────────────────────────────────────┐           │
│  │  Virtual Display (Xvfb :99)         │           │
│  │  └─ Chromium Browser                │           │
│  └─────────────────────────────────────┘           │
│                  ▲                                   │
│                  │ pyautogui/PIL                    │
│  ┌───────────────┴──────────────────┐              │
│  │  Python Agent Process            │              │
│  │  - LangGraph Workflow            │              │
│  │  - 6 Agents                      │              │
│  │  - Computer-Use Tool             │              │
│  │  - MCP Client (subprocess)       │              │
│  └────────────┬─────────────────────┘              │
│               │ stdio                               │
│               ▼                                      │
│  ┌────────────────────────────────┐                │
│  │  Gmail MCP Server (Node.js)    │                │
│  │  - Child process of agent      │                │
│  │  - 🔐 OAuth credentials        │                │
│  │  - stdio communication         │                │
│  └────────────────────────────────┘                │
│                                                       │
│  Both processes in SAME container                   │
│  ✅ stdio works (parent/child process)              │
└──────────────────────────────────────────────────────┘
```

**Current docker-compose.yml:**
```yaml
services:
  unsubscriber-agent:
    volumes:
      - ./gmail-mcp-server:/app/gmail-mcp-server  # Mount MCP code
    environment:
      - MCP_SERVER_TYPE=stdio
      - MCP_SERVER_COMMAND=node
      - MCP_SERVER_ARGS=/app/gmail-mcp-server/index.js  # Spawns as subprocess
```

**How it works:**
1. Container starts with Python agent
2. Agent runs: `subprocess.Popen(["node", "gmail-mcp-server/index.js"])`
3. MCP server runs as **child process** in same container
4. Communication via **stdin/stdout pipes**
5. Both share same network, same filesystem

**Security:**
- ✅ Both isolated in Docker
- ✅ Virtual display isolation
- ✅ Credentials in container filesystem (not host)
- ⚠️ Less separation between agent and credentials

#### **Option B: Multi-Container (More Isolated)**

```
┌─────────────────────────┐    ┌──────────────────────┐
│  Agent Container        │    │  MCP Container       │
│  ┌───────────────────┐ │    │  ┌────────────────┐ │
│  │ Xvfb :99          │ │    │  │ Gmail MCP      │ │
│  │ └─ Chromium       │ │    │  │ Server (Node)  │ │
│  └───────────────────┘ │    │  │ 🔐 OAuth here  │ │
│  ┌───────────────────┐ │    │  └────────────────┘ │
│  │ Python Agent      │ │    │  HTTP Server:       │
│  │ - Computer-Use    │ │    │  :3000/mcp          │
│  │ - HTTP Client     │ │    └──────────────────────┘
│  └───────────────────┘ │              ▲
│         │               │              │
│         └───────────────┼──────────────┘
│              HTTP request
└─────────────────────────┘
```

**Requires:**
- ❌ HTTP MCP implementation (not stdio)
- ❌ More complex setup
- ✅ Better isolation (credentials in separate container)

---

## 📋 **What We Currently Have**

### **Dockerfile** ✅
- Virtual display (Xvfb)
- Browser (Chromium)
- VNC server (x11vnc)
- Python + Node.js
- Non-root user
- Security hardening

### **docker-compose.yml** ✅ (Just Updated!)
- **Single container** approach
- Mounts Gmail MCP code into container
- Agent spawns MCP as subprocess
- stdio communication works

### **Architecture** ✅
```
Docker Container:
  ├─ Xvfb :99 (virtual display) ← Agent controls this
  ├─ Chromium (on :99) ← Opens unsubscribe pages here
  ├─ Python Agent ← Sees :99, controls browser
  └─ Node MCP Server ← Subprocess, provides emails
```

---

## 🎯 **How It All Connects**

### **1. Agent → Browser (Computer-Use)**

```python
# src/tools/computer_use.py
from PIL import ImageGrab  # PIL uses DISPLAY env var

def _take_screenshot(self):
    screenshot = ImageGrab.grab()  
    # ⬆️ Captures whatever is on $DISPLAY
    # ⬆️ In Docker: $DISPLAY=:99 (virtual display)
    # ⬆️ So it captures the virtual Chromium browser!
```

**Flow:**
```
webbrowser.open(url) 
  → Opens Chromium on DISPLAY=:99
    → Page loads in virtual browser
      → ImageGrab.grab() captures :99
        → Claude sees the page!
          → Claude says: "Click (850, 450)"
            → pyautogui.click(850, 450) on DISPLAY=:99
              → Chromium receives click
                → Page navigates
                  → Loop continues...
```

### **2. Agent → MCP → Gmail**

```python
# src/tools/mcp_client.py
def start_server(self):
    # Inside Docker container:
    cmd = ["node", "/app/gmail-mcp-server/index.js"]
    self.process = subprocess.Popen(cmd, ...)
    # ⬆️ Spawns MCP as child process
    # ⬆️ Both in same container
    # ⬆️ stdio pipes work!

def send_request(self, method, params):
    # Write to MCP stdin
    self.process.stdin.write(json.dumps(request))
    
    # Read from MCP stdout
    response = self.process.stdout.readline()
    return json.loads(response)
```

**Flow:**
```
Agent: send_request("gmail/messages/list")
  → Writes JSON to MCP process stdin
    → MCP reads from stdin
      → MCP uses OAuth token (from /app/gmail-mcp-server/token.json)
        → MCP calls Gmail API
          → Gmail returns emails
            → MCP writes JSON to stdout
              → Agent reads from MCP stdout
                → Agent has email data!
```

---

## 🔐 **Security Model**

### **Credentials Location**

```
Docker Container Filesystem:
├─ /app/
│  ├─ src/ (Python agent code)
│  ├─ gmail-mcp-server/
│  │  ├─ index.js
│  │  ├─ token.json 🔐 (OAuth tokens HERE)
│  │  └─ credentials.json 🔐 (OAuth config HERE)
│  └─ data/ (ChromaDB, logs)

Agent process CAN read /app/gmail-mcp-server/token.json
BUT: Agent DOESN'T - only MCP process reads it!
```

**Why it's secure:**
1. **Process isolation**: MCP runs as separate process
2. **Code separation**: Agent code never reads token.json
3. **API abstraction**: Agent only calls `send_request()`, not Gmail API
4. **Container isolation**: Both isolated from host
5. **Least privilege**: Agent code has no Gmail API client

---

## 📊 **Visual Architecture**

```
┌────────────────────────────────────────────────────────┐
│               Your Host Machine                         │
│                                                          │
│  You connect VNC viewer → localhost:5900               │
│                              ↓                          │
│  ┌────────────────────────────────────────────────┐   │
│  │         Docker Container                        │   │
│  │  ┌──────────────────────────────────────────┐ │   │
│  │  │  Virtual Display :99 (1920x1080)         │ │   │
│  │  │  ┌────────────────────────────────────┐  │ │   │
│  │  │  │  Chromium Browser                  │  │ │   │
│  │  │  │  └─ Unsubscribe pages load here   │  │ │   │
│  │  │  └────────────────────────────────────┘  │ │   │
│  │  └─────────────┬────────────────────────────┘ │   │
│  │                │ pyautogui/PIL controls        │   │
│  │  ┌─────────────▼────────────────────────────┐ │   │
│  │  │  Python Agent Process (PID 1234)         │ │   │
│  │  │  ├─ LangGraph Workflow                   │ │   │
│  │  │  ├─ 6 Agents                             │ │   │
│  │  │  ├─ Computer-Use Tool                    │ │   │
│  │  │  │  └─ Screenshots :99                   │ │   │
│  │  │  │  └─ Clicks on :99                     │ │   │
│  │  │  └─ MCP Client                           │ │   │
│  │  └──────────┬───────────────────────────────┘ │   │
│  │             │ subprocess.Popen()              │   │
│  │             │ stdin/stdout pipes              │   │
│  │  ┌──────────▼───────────────────────────────┐ │   │
│  │  │  Node.js MCP Server (PID 1567)          │ │   │
│  │  │  - Child of agent process                │ │   │
│  │  │  - Reads: /app/gmail-mcp-server/token.json│ │   │
│  │  │  - Calls Gmail API with OAuth            │ │   │
│  │  │  - Returns email data via stdout         │ │   │
│  │  └──────────────────────────────────────────┘ │   │
│  │                                                 │   │
│  │  Filesystem:                                    │   │
│  │  /app/gmail-mcp-server/token.json 🔐          │   │
│  │  /app/data/ (ChromaDB)                         │   │
│  │  /home/agentuser/ (agent home)                 │   │
│  └─────────────────────────────────────────────────┘   │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

---

## ✅ **Summary**

### **Your Questions:**

**1. "Did we add a 'computer' per Anthropic docs in the virtual machine?"**

✅ **YES!**
- Xvfb :99 = Virtual display (the "computer")
- Chromium = Browser on that display
- Agent controls it via computer-use tools
- You can watch via VNC on localhost:5900

**2. "How does agent access browser?"**

✅ **Via virtual display:**
- `DISPLAY=:99` environment variable
- pyautogui/PIL interact with :99
- webbrowser opens Chromium on :99
- All happens in isolated virtual display

**3. "How does agent connect to remote MCP?"**

✅ **Not remote - same container:**
- MCP mounted into container at `/app/gmail-mcp-server`
- Agent spawns MCP as subprocess
- Communication via stdio (parent/child)
- OAuth credentials in container filesystem

---

## 🚀 **How to Use**

### **Setup (One Time)**

```bash
# 1. Clone Gmail MCP locally
cd ..
git clone https://github.com/GongRzhe/Gmail-MCP-Server gmail-mcp-server
cd gmail-mcp-server
npm install

# 2. Run OAuth setup (on host, not in Docker)
node setup-oauth.js
# → Opens browser for Gmail auth
# → Creates token.json

# 3. Back to project
cd ../unsubscriber-agent

# 4. Configure
cp env.example .env
# Add API keys

# 5. Set Gmail MCP path
export GMAIL_MCP_PATH=../gmail-mcp-server
```

### **Run**

```bash
# Build and start
docker-compose up --build

# Watch agent work (optional)
# Open VNC client → localhost:5900
# See browser navigation in real-time!
```

### **What Happens:**

```
1. Docker starts container
2. Xvfb creates virtual display :99
3. x11vnc starts (you can connect to watch)
4. Python agent starts
5. Agent spawns: node gmail-mcp-server/index.js
6. Agent requests emails from MCP (stdio)
7. MCP reads token.json, calls Gmail API
8. MCP returns emails to agent (stdio)
9. Agent processes emails
10. When unsubscribe needed:
    - Opens browser (on :99)
    - Claude takes screenshot (of :99)
    - Claude clicks/types (on :99)
    - Repeats until success
```

---

## 🎥 **Watch It Work**

```bash
# Terminal 1: Start system
docker-compose up

# Terminal 2: Connect VNC
# Use any VNC client
# Address: localhost:5900
# Password: (none set)

# You'll see:
# - Fluxbox desktop
# - Chromium browser opening
# - Mouse cursor moving (controlled by Claude!)
# - Pages loading
# - Forms being filled
# - Clicks happening
# - All automated! 🤖
```

---

## 🔒 **Security Review**

### **Agent has access to:**
- ✅ Virtual display :99 (isolated)
- ✅ Container filesystem (isolated)
- ✅ MCP process (same container)
- ✅ Internet (for unsubscribe pages)

### **Agent does NOT have access to:**
- ❌ Your host display
- ❌ Your host filesystem
- ❌ Your host network
- ❌ Gmail OAuth directly (goes through MCP)

### **Credentials isolation:**
```
token.json location: /app/gmail-mcp-server/token.json

Read by:
  ✅ MCP Server (Node.js process)
  ❌ Agent (doesn't read this file)

Agent only knows:
  Email(from="sender@example.com", subject="...", ...)
  ⬆️ Just data, not credentials!
```

---

## 💡 **Why This Architecture?**

Following **Anthropic's reference implementation** pattern:
1. ✅ Virtual display for isolation
2. ✅ Computer-use runs in container
3. ✅ Minimal privileges
4. ✅ Credentials separated (MCP process)
5. ✅ VNC for monitoring

**Best of both worlds:**
- Simple deployment (single container)
- Process isolation (subprocess)
- Credential protection (MCP abstraction)
- Visual monitoring (VNC)

---

## 🎯 **Final Architecture Diagram**

```
Host Machine
  ↓ docker-compose up
  ↓
Docker Container (Isolated)
  ├─ Virtual Display :99 ← YOU can watch via VNC (:5900)
  │  └─ Chromium ← Claude controls this
  ├─ Python Agent ← Your code
  │  └─ subprocess → MCP ← Node.js with OAuth
  └─ Network ← Internet for unsubscribe pages

Secure because:
  ✅ Container can't access your files
  ✅ Virtual display can't see your screen  
  ✅ OAuth tokens in MCP process
  ✅ Agent only gets email DATA
  ✅ All actions logged
```

---

Does this clarify the architecture? The agent has a **virtual computer** (Xvfb display) to control, and connects to MCP via **subprocess in the same container**! 🎯

Want me to add the HTTP MCP option for even more isolation?
